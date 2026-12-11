"""Run one predeclared CAL01 validation or revised-scope TEST condition.

The counting engine and Results adapter are unchanged from the T4 CAL01 pilot.
Fresh process, tracker and counter state are required for every condition.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import time
import traceback

import cv2
import numpy as np
import torch
import ultralytics
from ultralytics import YOLO
from live_gate_adapter import LiveGateAdapter, NAMES, draw_mask_sample


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def gpu_snapshot():
    result = subprocess.run(["nvidia-smi", "--query-gpu=uuid,name,driver_version,temperature.gpu,memory.total,memory.used,utilization.gpu", "--format=csv,noheader,nounits"], text=True, capture_output=True, check=True)
    rows = result.stdout.strip().splitlines()
    assert len(rows) == 1, "One visible GPU is required."
    values = [v.strip() for v in rows[0].split(",")]
    assert len(values) == 7
    return dict(zip(("uuid", "name", "driver", "temperature_c", "memory_total_mib", "memory_used_mib", "utilization_percent"), values))


def run(root, output, run_id, validation=False, cpu_compatibility=False):
    root, output = Path(root).resolve(), Path(output).resolve()
    protocol_path = root / "bidirectional_protocol.json"
    protocol = json.loads(protocol_path.read_text())
    runs = protocol["calibration_run_order"] if validation else protocol["test_run_order"]
    matches = [r for r in runs if r["run_id"] == run_id]
    assert len(matches) == 1, "Run ID must belong to the frozen manifest."
    spec = matches[0]
    clip, task, tracker = spec["clip_id"], spec["model_task"], spec["tracker"]
    assert validation == (clip == "CAL01")
    assert not cpu_compatibility or validation, "CPU execution is restricted to CAL01 diagnostics."
    assert not (task == "segment" and tracker != "bytetrack")
    assert ultralytics.__version__ == "8.4.227"
    for relative, expected in protocol["code_sha256"].items():
        assert digest(root / relative) == expected, relative
    package_root = Path(ultralytics.__file__).parent
    for relative, expected in protocol["installed_source_sha256"].items():
        assert digest(package_root / relative) == expected, relative
    source = root / f"inputs/{clip}.mp4"
    weights = root / "models" / protocol["models"][task]["name"]
    geometry = protocol["CAL01_geometry"] if validation else json.loads((root / "bidirectional_region_configs_v2.json").read_text())["clips"][clip]
    assert digest(source) == protocol["clips"][clip]["sha256"]
    assert digest(weights) == protocol["models"][task]["sha256"]
    assert digest(root / "bidirectional_region_configs_v2.json") == protocol["geometry_sha256"]
    assert digest(root / f"configs/{tracker}.yaml") == protocol["tracker_yaml_sha256"][tracker]
    expected_frames = protocol["clips"][clip]["frames"]
    width, height, fps = geometry["width"], geometry["height"], geometry["fps"]
    torch.set_num_threads(2); torch.set_num_interop_threads(1); cv2.setNumThreads(2)
    random.seed(0); np.random.seed(0); torch.manual_seed(0)
    torch.backends.cudnn.benchmark = False
    torch.backends.cuda.matmul.allow_tf32 = False; torch.backends.cudnn.allow_tf32 = False
    device = "cpu" if cpu_compatibility else "0"
    gpu = None
    if not cpu_compatibility:
        assert sys.prefix != sys.base_prefix and torch.cuda.is_available()
        assert torch.__version__ == "2.14.1+cu130"
        lock = subprocess.run([sys.executable, "-m", "pip", "freeze"], text=True, capture_output=True, check=True).stdout
        assert set(lock.splitlines()) == set((root / "requirements_linux_cuda.lock.txt").read_text().splitlines())
        gpu = gpu_snapshot(); assert gpu["name"] == "Tesla T4"
        torch.cuda.manual_seed_all(0)
    output.mkdir(parents=True, exist_ok=False)
    summary = {"status": "started", "run_id": run_id, "clip_id": clip, "model_task": task, "tracker": tracker,
        "repetition": spec["repetition"], "validation_run": validation, "cpu_compatibility_only": cpu_compatibility,
        "started_at_utc": datetime.now(timezone.utc).isoformat(), "pid": os.getpid(),
        "protocol_sha256": digest(protocol_path), "input_sha256": digest(source), "weights_sha256": digest(weights),
        "geometry_sha256": protocol["geometry_sha256"], "reference_manifest_sha256": protocol["reference_manifest_sha256"],
        "tracker_yaml_sha256": digest(root / f"configs/{tracker}.yaml"), "gpu_before": gpu,
        "versions": {"python": sys.version, "torch": torch.__version__, "torchvision": metadata.version("torchvision"), "ultralytics": ultralytics.__version__, "opencv": cv2.__version__},
        "hardware": {"platform": platform.platform(), "cpu_count": os.cpu_count(), "torch_threads": torch.get_num_threads(), "opencv_threads": cv2.getNumThreads(), "cuda_build": torch.version.cuda},
        "retina_masks": False, "nms": True, "timing_definitions": protocol["timing_definitions"],
        "gpu_performance_claim_allowed": not validation and not cpu_compatibility}
    save(output / "summary.json", summary)
    capture = writer = mask_handle = None
    try:
        tick = time.perf_counter(); model = YOLO(str(weights)); adapter = LiveGateAdapter(geometry)
        summary["model_construction_s"] = time.perf_counter() - tick
        assert model.task == task and {i: model.names[i] for i in NAMES} == NAMES
        capture = cv2.VideoCapture(str(source)); ok, first = capture.read(); capture.release(); capture = None
        assert ok and first.shape[:2] == (height, width)
        first_hash = hashlib.sha256(first.tobytes()).hexdigest()
        cfg = dict(protocol["prediction"], device=device, verbose=False, save=False)
        tick = time.perf_counter()
        for _ in range(5): model.predict(first.copy(), **cfg)
        if not cpu_compatibility: torch.cuda.synchronize()
        summary["warmup_s"] = time.perf_counter() - tick
        warmup = {"trackers": len(getattr(model.predictor, "trackers", [])), "frames": adapter.frames,
            "counter_events": len(adapter.counter.events), "counter_history": len(adapter.counter.history)}
        assert all(v == 0 for v in warmup.values()), warmup
        predictor = model.predictor
        assert not predictor.model.end2end and not predictor.model.fp16
        summary.update(warmup_state=warmup, warmup_detector_calls=5, warmup_input_tensor_shape=list(predictor.preprocess([first]).shape),
            inference_device=str(predictor.device), active_backend_end2end=bool(predictor.model.end2end), active_backend_fp16=bool(predictor.model.fp16))
        sync_times = []
        if not cpu_compatibility:
            for _ in range(100):
                torch.cuda.synchronize(); tick = time.perf_counter_ns(); torch.cuda.synchronize()
                sync_times.append((time.perf_counter_ns() - tick) / 1e9)
            summary["empty_post_sync_timer_median_s"] = statistics.median(sync_times)
        capture = cv2.VideoCapture(str(source)); assert capture.isOpened()
        assert int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) == expected_frames
        assert capture.get(cv2.CAP_PROP_FPS) == fps
        intermediate = output / "basic_intermediate.mp4"
        writer = cv2.VideoWriter(str(intermediate), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)); assert writer.isOpened()
        mask_handle = gzip.open(output / "mask_geometry.jsonl.gz", "wt", encoding="utf-8") if task == "segment" else None
        pipeline_times = []; mask_export_s = 0.; mask_objects = 0; track_calls = 0
        if not cpu_compatibility: torch.cuda.reset_peak_memory_stats()
        loop_start = time.perf_counter()
        with (output / "tracked_boxes.jsonl").open("w", encoding="utf-8") as track_log, (output / "frame_observations.csv").open("w", newline="", encoding="utf-8") as frame_log:
            log = csv.writer(frame_log)
            log.writerow(["frame_index_0based", "source_time_s", "pipeline_s", "tracked_rows", "in_count", "out_count"])
            for frame_index in range(expected_frames):
                ok, frame = capture.read(); assert ok, frame_index
                if frame_index == 0: assert hashlib.sha256(frame.tobytes()).hexdigest() == first_hash
                if not cpu_compatibility: torch.cuda.synchronize()
                tick = time.perf_counter_ns()
                result = model.track(frame, persist=True, tracker=str(root / f"configs/{tracker}.yaml"), **cfg)[0]
                # Track mode can replace the predict-only warmup predictor.
                predictor = model.predictor
                track_calls += 1
                row = adapter.consume(result, frame_index)
                basic = adapter.draw_basic(frame, row)
                assert len(predictor.trackers) == 1 and predictor.trackers[0].frame_id == frame_index + 1
                if not cpu_compatibility: torch.cuda.synchronize()
                elapsed = (time.perf_counter_ns() - tick) / 1e9
                pipeline_times.append(elapsed)
                if frame_index == 0:
                    assert not predictor.model.end2end and not predictor.model.fp16
                    summary["actual_input_tensor_shape"] = list(predictor.preprocess([first]).shape)
                    summary["tracked_backend_end2end"] = bool(predictor.model.end2end)
                    summary["tracked_backend_fp16"] = bool(predictor.model.fp16)
                if task == "segment":
                    tick = time.perf_counter()
                    mask_row = adapter.export_masks(result, row)
                    mask_handle.write(json.dumps(mask_row) + "\n")
                    mask_export_s += time.perf_counter() - tick
                    mask_objects += len(mask_row["objects"])
                    if frame_index in {0, expected_frames // 2, expected_frames - 1}:
                        cv2.imwrite(str(output / f"mask_sample_{frame_index:04d}.jpg"), draw_mask_sample(basic, mask_row))
                writer.write(basic)
                track_log.write(json.dumps(row) + "\n")
                log.writerow([frame_index, frame_index / fps, elapsed, sum(i is not None for i in row["ids"]), adapter.counter.counts["IN"], adapter.counter.counts["OUT"]])
                if frame_index % 150 == 0: print(f"{run_id}: {frame_index + 1}/{expected_frames}", flush=True)
            assert not capture.read()[0], "Extra source frames."
        if mask_handle is not None: mask_handle.close(); mask_handle = None
        capture.release(); writer.release(); capture = writer = None
        loop_s = time.perf_counter() - loop_start
        if not cpu_compatibility:
            summary["loop_peak_GPU_memory_allocated_bytes"] = torch.cuda.max_memory_allocated()
            summary["loop_peak_GPU_memory_reserved_bytes"] = torch.cuda.max_memory_reserved()
        ffmpeg = shutil.which("ffmpeg") or str(root / "tools/ffmpeg.exe"); assert Path(ffmpeg).is_file()
        encoding_start = time.perf_counter()
        command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(intermediate), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-threads", "2", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output / "output.mp4")]
        encoded = subprocess.run(command, text=True, capture_output=True, timeout=600)
        (output / "encoding.log").write_text(encoded.stdout + encoded.stderr)
        assert encoded.returncode == 0
        encoding_s = time.perf_counter() - encoding_start
        delivered_s = time.perf_counter() - loop_start
        validation_start = time.perf_counter()
        decoded = cv2.VideoCapture(str(output / "output.mp4")); n = 0
        assert decoded.get(cv2.CAP_PROP_FPS) == fps
        while True:
            ok, frame = decoded.read()
            if not ok: break
            assert frame.shape[:2] == (height, width)
            if n in {0, expected_frames // 2, expected_frames - 1}: cv2.imwrite(str(output / f"sample_{n:04d}.jpg"), frame)
            n += 1
        decoded.release(); assert n == expected_frames
        decode_s = time.perf_counter() - validation_start
        intermediate.unlink()
        if tracker == "botsort": assert predictor.trackers[0].encoder is None
        gpu_after = None if cpu_compatibility else gpu_snapshot()
        if gpu is not None: assert gpu_after["uuid"] == gpu["uuid"]
        counts = adapter.counter.summary()
        assert counts["events"] == sum(counts["counts"].values())
        if validation: assert counts["counts"] == {"IN": 10, "OUT": 7}, "CAL01 integration gate failed."
        save(output / "gate_events.json", {"events": adapter.counter.events, "rejected_candidates": adapter.counter.rejections})
        save(output / "predicted_events.json", adapter.counter.events)
        pipeline_s = sum(pipeline_times)
        assert 0 < pipeline_s <= loop_s <= delivered_s
        summary.update(status="completed", completed_at_utc=datetime.now(timezone.utc).isoformat(),
            frames_processed=adapter.frames, decoded_output_frames=n, model_track_calls=track_calls, tracker_updates=predictor.trackers[0].frame_id,
            **counts, mask_rows_exported=mask_objects, mask_export_serialization_s=mask_export_s,
            pipeline_s=pipeline_s, pipeline_fps=expected_frames / pipeline_s, loop_wall_s=loop_s, loop_fps=expected_frames / loop_s,
            h264_conversion_s=encoding_s, delivered_output_wall_s=delivered_s, delivered_output_fps=expected_frames / delivered_s,
            output_decode_validation_s=decode_s, median_frame_pipeline_s=statistics.median(pipeline_times), p95_frame_pipeline_s=float(np.percentile(pipeline_times, 95)),
            first_frame_pipeline_s=pipeline_times[0], gpu_after=gpu_after, output_video_sha256=digest(output / "output.mp4"),
            active_predict_args={key: getattr(predictor.args, key, None) for key in protocol["prediction"]})
        save(output / "summary.json", summary)
        save(output / "checksums.json", {p.name: digest(p) for p in sorted(output.iterdir()) if p.is_file()})
        save(output / "COMPLETED.json", {"status": "completed", "checksums_sha256": digest(output / "checksums.json"), "frames": n, "protocol_sha256": digest(protocol_path)})
        print(json.dumps({"run_id": run_id, "frames": n, "counts": counts["counts"], "pipeline_fps": summary["pipeline_fps"]}), flush=True)
    except Exception:
        summary.update(status="failed", traceback=traceback.format_exc()); save(output / "summary.json", summary)
        raise
    finally:
        if capture is not None: capture.release()
        if writer is not None: writer.release()
        if mask_handle is not None: mask_handle.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True); parser.add_argument("--output", required=True)
    parser.add_argument("--run-id", required=True); parser.add_argument("--validation", action="store_true")
    parser.add_argument("--cpu-compatibility", action="store_true")
    args = parser.parse_args()
    run(args.root, args.output, args.run_id, args.validation, args.cpu_compatibility)
