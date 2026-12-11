"""Verify archived tracking observations against the frozen counting results."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

from .counter import BidirectionalCounter, Observation
from .paths import contained_file, read_json, sha256


class ReplayBundle:
    def __init__(self, root=None):
        self.root = Path(root).expanduser().resolve() if root else Path(__file__).parent / "resources"
        self.index = read_json(self.root / "replay_index.json")
        self.geometry = read_json(contained_file(self.root, self.index["geometry"]))["clips"]
        self.runs = self.index["runs"]

    def verify(self):
        for relative, expected in self.index["input_sha256"].items():
            if sha256(contained_file(self.root, relative)) != expected:
                raise ValueError(f"Bundle checksum mismatch: {relative}")
        if sha256(Path(__file__).with_name("counter.py")) != self.index["counter_sha256"]:
            raise ValueError("The box-center counting source differs from this bundle's frozen counter.")
        return {"verified_files": len(self.index["input_sha256"]), "counter_source_verified": True}

    def select(self, clip="TEST01", task="detect", tracker="bytetrack", all_runs=False, run_id=None):
        if all_runs:
            return list(self.runs)
        matches = [r for r in self.runs if r["run_id"] == run_id] if run_id else [
            r for r in self.runs if (r["clip_id"], r["model_task"], r["tracker"]) == (clip, task, tracker)]
        if len(matches) != 1:
            raise ValueError("This condition is absent. TEST02 segmentation and segmentation with BoT-SORT were not executed.")
        return matches

    def rows(self, spec):
        with gzip.open(contained_file(self.root, spec["tracks"]), "rt", encoding="utf-8") as handle:
            for expected_frame, line in enumerate(handle):
                row = json.loads(line)
                if row["frame"] != expected_frame:
                    raise ValueError("Track rows must contain consecutive zero-based source frame indices.")
                lengths = {len(row[key]) for key in ["ids", "boxes_xyxy", "classes", "confidences"]}
                if len(lengths) != 1:
                    raise ValueError("Track observation columns lost alignment.")
                yield row

    def summary(self, spec):
        return read_json(contained_file(self.root, spec["summary"]))

    def events(self, spec):
        return read_json(contained_file(self.root, spec["events"]))["events"]


def replay_condition(bundle, spec):
    counter = BidirectionalCounter(bundle.geometry[spec["clip_id"]])
    frame_count = 0
    for row in bundle.rows(spec):
        observations = [Observation.from_box(track_id, box, class_id, score)
            for track_id, box, class_id, score in zip(row["ids"], row["boxes_xyxy"], row["classes"], row["confidences"])
            if track_id is not None]
        counter.update(row["frame"], observations)
        frame_count += 1
    expected = bundle.summary(spec)
    if frame_count != spec["expected_frames"]:
        raise ValueError("Replay frame count differs from the archived condition.")
    if counter.events != bundle.events(spec):
        raise ValueError("Replayed event details differ from the archived events.")
    summary = counter.summary()
    for key in ["counts", "classwise", "per_gate"]:
        if summary[key] != expected[key]:
            raise ValueError(f"Replayed {key} differs from the archived result.")
    return {"run_id": spec["run_id"], "frames": frame_count, "counts": summary["counts"],
        "classwise": summary["classwise"], "events": summary["events"],
        "replayed_events_match_exactly": True, "new_inference": False}


def replay(bundle, specs):
    bundle.verify()
    return [replay_condition(bundle, spec) for spec in specs]
