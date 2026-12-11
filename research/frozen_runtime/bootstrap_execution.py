"""Validate three CAL01 conditions, then execute the frozen 24-run manifest.

All measured processing uses local runtime disk. A run is published in Drive
only after copying and hashing its complete evidence. Partial attempts remain
separate. Resume is restricted to the same VM boot, GPU and frozen protocol.
"""
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
import venv
import zipfile

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path = Path(path); temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def read(path):
    return json.loads(Path(path).read_text())


def verify_completed(folder, protocol_sha):
    completed = read(folder / "COMPLETED.json")
    assert completed["protocol_sha256"] == protocol_sha
    assert completed["checksums_sha256"] == digest(folder / "checksums.json")
    for name, expected in read(folder / "checksums.json").items():
        assert digest(folder / name) == expected, (folder.name, name)
    summary = read(folder / "summary.json")
    assert summary["status"] == "completed" and not summary["cpu_compatibility_only"]
    expected = 300 if summary["validation_run"] else 900
    assert summary["frames_processed"] == summary["decoded_output_frames"] == summary["model_track_calls"] == summary["tracker_updates"] == expected
    return summary


def main(persist, reuse_python=None, resume=False):
    persist = Path(persist).resolve()
    persist.mkdir(parents=True, exist_ok=resume)
    (ROOT / "logs").mkdir(exist_ok=True)
    records = []

    def progress(phase, detail, active_run=None):
        value = {"phase": phase, "detail": detail, "active_run": active_run,
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            "validation_runs_completed": sum(r["validation_run"] for r in records),
            "test_runs_completed": sum(not r["validation_run"] for r in records), "test_runs_planned": 24}
        for parent in (ROOT, persist): save(parent / "progress.json", value)
        (persist / "progress.txt").write_text(f"{phase}\n{detail}\nTEST runs: {value['test_runs_completed']}/24\n")
        print(json.dumps(value), flush=True)

    def command(args, name, timeout=1200):
        log = ROOT / "logs" / name
        with log.open("w") as h:
            result = subprocess.run(args, stdout=h, stderr=subprocess.STDOUT, timeout=timeout, cwd=ROOT)
        shutil.copy2(log, persist / name)
        if result.returncode: raise RuntimeError(f"{name} failed: {log.read_text(errors='replace')[-5000:]}")
        return log

    try:
        assert sys.platform.startswith("linux") and shutil.which("ffmpeg")
        bundle = read(ROOT / "bundle_manifest.json")
        for relative, expected in bundle.items(): assert digest(ROOT / relative) == expected, relative
        protocol = read(ROOT / "bidirectional_protocol.json"); protocol_sha = digest(ROOT / "bidirectional_protocol.json")
        assert protocol["version"] == "BIDIR_TEST_PROTOCOL_V1"
        assert len(protocol["test_run_order"]) == 24
        assert shutil.disk_usage(ROOT).free >= 8 * 1024**3, "Less than 8 GiB local disk space available."
        drive_free = shutil.disk_usage(persist).free
        assert drive_free >= 2 * 1024**3, "Less than 2 GiB reported persistent storage available."
        lock = set((ROOT / "requirements_linux_cuda.lock.txt").read_text().splitlines())
        python = Path(reuse_python) if reuse_python else ROOT / ".venv/bin/python"
        reuse_ok = False
        if python.is_file():
            probe = subprocess.run([str(python), "-m", "pip", "freeze"], text=True, capture_output=True)
            reuse_ok = probe.returncode == 0 and set(probe.stdout.splitlines()) == lock
        if not reuse_ok:
            progress("restoring_environment", "Restoring the exact archived Linux/CUDA lock in a new isolated interpreter.")
            environment = ROOT / ".venv"
            venv.EnvBuilder(with_pip=False, system_site_packages=False).create(environment)
            python = environment / "bin/python"
            command([sys.executable, "-m", "pip", "--python", str(python), "install", "pip==26.2.2"], "bootstrap_pip.log")
            command([str(python), "-m", "pip", "install", "-r", str(ROOT / "requirements_linux_cuda.lock.txt"), "--extra-index-url", "https://download.pytorch.org/whl/cu130"], "environment_install.log", 1800)
        progress("checking_environment", "Checking package lock, GPU, frozen code and input hashes before CAL01.")
        command([str(python), "-m", "pip", "check"], "pip_check.log")
        command([str(python), "-m", "pip", "freeze"], "actual_environment.lock.txt")
        assert set((ROOT / "logs/actual_environment.lock.txt").read_text().splitlines()) == lock
        command([str(python), "-c", "import json,torch; from run_controlled import gpu_snapshot; print(json.dumps({'gpu':gpu_snapshot(),'torch':torch.__version__,'CUDA_available':torch.cuda.is_available()}))"], "gpu_preflight.json")
        preflight = json.loads((ROOT / "logs/gpu_preflight.json").read_text().strip().splitlines()[-1])
        assert preflight["CUDA_available"] and preflight["torch"] == "2.14.1+cu130" and preflight["gpu"]["name"] == "Tesla T4"
        session = {"gpu_uuid": preflight["gpu"]["uuid"], "VM_boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(), "protocol_sha256": protocol_sha}
        if resume:
            previous = read(persist / "execution_session.json")
            assert all(previous[k] == v for k, v in session.items()), "Different VM, GPU or protocol: start a separately labeled execution."
            previous.setdefault("resumptions_at_utc", []).append(datetime.now(timezone.utc).isoformat())
            save(persist / "execution_session.json", previous)
        else:
            session.update(started_at_utc=datetime.now(timezone.utc).isoformat(), isolated_python=str(python), reused_verified_environment=reuse_ok,
                local_disk_free_bytes=shutil.disk_usage(ROOT).free, persistent_disk_reported_free_bytes=drive_free, resumptions_at_utc=[])
            save(persist / "execution_session.json", session)
        for name in ("bidirectional_protocol.json", "bundle_manifest.json", "bidirectional_region_configs_v2.json", "requirements_linux_cuda.lock.txt", "reference_readiness.json"):
            shutil.copy2(ROOT / name, persist / name)
        for path in ROOT.glob("*.py"): shutil.copy2(path, persist / path.name)

        def execute(spec, validation):
            name = spec["run_id"]; destination = persist / "results" / name
            if resume and (destination / "COMPLETED.json").exists():
                summary = verify_completed(destination, protocol_sha)
            else:
                output = ROOT / "results" / name
                for old, parent in ((output, ROOT), (destination, persist)):
                    if old.exists():
                        archive = parent / "invalid_attempts" / f"{name}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')}"
                        archive.parent.mkdir(exist_ok=True)
                        assert old.resolve().is_relative_to(parent.resolve()) and archive.resolve().is_relative_to(parent.resolve())
                        old.rename(archive)
                args = [str(python), str(ROOT / "run_controlled.py"), "--root", str(ROOT), "--output", str(output), "--run-id", name]
                if validation: args.append("--validation")
                progress("validation" if validation else "running_TEST", f"Running {name} on local disk; no frame skipping.", name)
                try:
                    log = command(args, name + ".log")
                except Exception:
                    if output.exists():
                        failed = persist / "invalid_attempts" / f"{name}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
                        shutil.copytree(output, failed)
                    raise
                summary = verify_completed(output, protocol_sha)
                shutil.copy2(log, output / "run.log")
                hashes = read(output / "checksums.json"); hashes["run.log"] = digest(output / "run.log")
                save(output / "checksums.json", hashes)
                completed = read(output / "COMPLETED.json"); completed["checksums_sha256"] = digest(output / "checksums.json")
                save(output / "COMPLETED.json", completed)
                assert summary["gpu_before"]["uuid"] == summary["gpu_after"]["uuid"] == session["gpu_uuid"]
                progress("saving_validated_run", f"Copying and hashing {name}; the completion marker is copied last.", name)
                destination.mkdir(parents=True, exist_ok=False)
                for path in sorted(output.iterdir()):
                    if path.is_file() and path.name != "COMPLETED.json":
                        shutil.copy2(path, destination / path.name)
                        assert digest(destination / path.name) == digest(path), path.name
                shutil.copy2(output / "COMPLETED.json", destination / "COMPLETED.json")
                verify_completed(destination, protocol_sha)
            assert summary["validation_run"] == validation and summary["run_id"] == name
            assert summary["gpu_before"]["uuid"] == session["gpu_uuid"]
            record = {"run_id": name, "clip_id": spec["clip_id"], "model_task": spec["model_task"], "tracker": spec["tracker"],
                "repetition": spec["repetition"], "validation_run": validation, "counts": summary["counts"],
                "frames": summary["frames_processed"], "pipeline_fps": summary["pipeline_fps"], "loop_fps": summary["loop_fps"],
                "delivered_output_fps": summary["delivered_output_fps"], "mask_rows_exported": summary["mask_rows_exported"],
                "summary_sha256": digest(destination / "summary.json"), "gpu_uuid": session["gpu_uuid"]}
            records.append(record)
            save(persist / "completed_runs.json", records)
            save(ROOT / "completed_runs.json", records)

        for spec in protocol["calibration_run_order"]: execute(spec, True)
        assert len(records) == 3 and all(r["counts"] == {"IN": 10, "OUT": 7} for r in records)
        gate = {"status": "passed", "completed_at_utc": datetime.now(timezone.utc).isoformat(), "protocol_sha256": protocol_sha,
            "validation_runs": [r["run_id"] for r in records], "gpu_uuid": session["gpu_uuid"]}
        save(persist / "calibration_gate.json", gate)
        if not (persist / "test_inference_boundary.json").exists():
            save(persist / "test_inference_boundary.json", {"first_TEST_authorized_after_CAL01_utc": gate["completed_at_utc"], "protocol_sha256": protocol_sha,
                "reference_manifest_sha256": protocol["reference_manifest_sha256"], "parameter_changes_after_gate": False})
        for spec in protocol["test_run_order"]: execute(spec, False)
        tests = [r for r in records if not r["validation_run"]]
        assert len(tests) == 24 and sum(r["frames"] for r in tests) == 21600
        summary = {"status": "execution_completed_pending_COV05_independent_readback_audit", "completed_at_utc": datetime.now(timezone.utc).isoformat(),
            "protocol_sha256": protocol_sha, "calibration_runs": 3, "TEST_runs": 24, "TEST_frames": 21600,
            "gpu_uuid": session["gpu_uuid"], "actual_run_order": [r["run_id"] for r in records], "runs": tests,
            "timing_resume_events": read(persist / "execution_session.json")["resumptions_at_utc"],
            "interpretation": "Three repetitions reuse three source scenes. Counting accuracy and model superiority have not yet been evaluated against the new uncertain reference."}
        save(persist / "execution_summary.json", summary)
        progress("packaging_core", "Saving a compact audit ZIP; full MP4, track logs and mask geometry remain in validated run folders.")
        archive = persist.parent / (persist.name + "_COV04_audit_core.zip")
        if archive.exists():
            archive = persist.parent / (persist.name + "_COV04_audit_core_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f") + ".zip")
        core_hashes = {}
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(persist.rglob("*")):
                rel = path.relative_to(persist)
                if path.is_file() and not {"invalid_attempts"}.intersection(rel.parts) and path.suffix not in (".mp4", ".gz") and path.name not in ("tracked_boxes.jsonl",):
                    z.write(path, rel.as_posix()); core_hashes[rel.as_posix()] = digest(path)
            z.writestr("audit_core_manifest.json", json.dumps(core_hashes, indent=2))
        with zipfile.ZipFile(archive) as z: assert z.testzip() is None
        save(persist / "Audit_Core_Receipt.json", {"file": archive.name, "bytes": archive.stat().st_size, "sha256": digest(archive),
            "large_evidence": "results/<run_id>/output.mp4, tracked_boxes.jsonl and mask_geometry.jsonl.gz remain in the persistent run folders."})
        progress("completed_pending_audit", "All three CAL01 validations and 24 TEST runs completed and saved. COV.05 readback and analysis remain.")
    except Exception:
        failure = traceback.format_exc(); (persist / "failure.txt").write_text(failure)
        progress("failed", failure[-5000:]); raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("persist"); parser.add_argument("--reuse-python"); parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    main(args.persist, args.reuse_python, args.resume)
