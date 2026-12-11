"""Project counting adapter for recorded or live tracker observations.

This is an added project component, not the upstream Ultralytics ObjectCounter.
It uses source-frame box centers, strict side changes, explicit gate directions,
and an optional one-stream-per-track rule for the short clips in this study.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from typing import Any


EPSILON = 1e-9


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def subtract(a, b):
    return a[0] - b[0], a[1] - b[1]


def point_in_polygon(point, polygon):
    """Include polygon edges; coordinates are original source-frame pixels."""
    x, y = point
    inside = False
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        ab, ap = subtract(b, a), subtract(point, a)
        if abs(cross(ab, ap)) <= EPSILON and min(a[0], b[0])-EPSILON <= x <= max(a[0], b[0])+EPSILON and min(a[1], b[1])-EPSILON <= y <= max(a[1], b[1])+EPSILON:
            return True
        if (a[1] > y) != (b[1] > y):
            cut = a[0] + (y-a[1]) * (b[0]-a[0]) / (b[1]-a[1])
            if x < cut:
                inside = not inside
    return inside


@dataclass(frozen=True)
class Observation:
    track_id: int
    center: tuple[float, float]
    class_id: int = 2
    confidence: float = 1.0

    @classmethod
    def from_box(cls, track_id, box, class_id, confidence=1.0):
        if len(box) != 4 or not all(math.isfinite(float(v)) for v in box):
            raise ValueError("A finite xyxy box is required.")
        x1, y1, x2, y2 = map(float, box)
        if x2 < x1 or y2 < y1:
            raise ValueError("Box coordinates are reversed.")
        return cls(int(track_id), ((x1+x2)/2, (y1+y2)/2), int(class_id), float(confidence))


class BidirectionalCounter:
    """Count a track once per finite gate, using the configured semantic flow."""

    def __init__(self, clip_config: dict[str, Any], class_names=None):
        self.config = clip_config
        self.gates = clip_config["gates"]
        self.class_names = class_names or {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
        self.allowed_classes = set(self.class_names)
        self.lock_stream = clip_config.get("one_stream_per_track", True)
        self.last_frame = -1
        self.history = {}
        self.streams = {}
        self.counted = set()
        self.counts = Counter({"IN": 0, "OUT": 0})
        self.classwise = {}
        self.per_gate = {gate["gate_id"]: Counter({"IN": 0, "OUT": 0}) for gate in self.gates}
        self.events = []
        self.rejections = []
        if len(self.per_gate) != len(self.gates):
            raise ValueError("Gate IDs must be unique.")
        width, height = clip_config["width"], clip_config["height"]
        for gate in self.gates:
            a, b = gate["line_points"]
            if math.dist(a, b) < EPSILON:
                raise ValueError("A counting gate must have nonzero length.")
            for x, y in [a, b]:
                if not (0 <= x < width and 0 <= y < height):
                    raise ValueError("Gate endpoint lies outside the source image.")
            if not set(gate["direction_map"]).issubset({"negative_to_positive", "positive_to_negative"}):
                raise ValueError("Unknown signed crossing direction.")
            if not set(gate["direction_map"].values()).issubset({"IN", "OUT"}):
                raise ValueError("Unknown semantic direction.")
            for direction in set(gate["direction_map"].values()):
                polygons = gate["eligibility_polygons"].get(direction, [])
                if not polygons or any(len(poly) < 3 for poly in polygons):
                    raise ValueError("Each accepted flow needs a valid eligibility polygon.")

    @staticmethod
    def _side(point, a, b):
        value = cross(subtract(b, a), subtract(point, a)) / math.dist(a, b)
        return 1 if value > EPSILON else -1 if value < -EPSILON else 0

    @staticmethod
    def _intersection(previous, current, a, b):
        trajectory, gate = subtract(current, previous), subtract(b, a)
        denominator = cross(trajectory, gate)
        if abs(denominator) <= EPSILON:
            return None
        offset = subtract(a, previous)
        t = cross(offset, gate) / denominator
        u = cross(offset, trajectory) / denominator
        if -EPSILON <= t <= 1+EPSILON and -EPSILON <= u <= 1+EPSILON:
            return [previous[0]+t*trajectory[0], previous[1]+t*trajectory[1]]
        return None

    def update(self, frame_index: int, observations: list[Observation]):
        if frame_index <= self.last_frame:
            raise ValueError("Frame indices must increase strictly.")
        self.last_frame = frame_index
        seen = set()
        new_events = []
        for observation in observations:
            if observation.track_id in seen:
                raise ValueError("Duplicate track ID within one frame.")
            seen.add(observation.track_id)
            if not all(math.isfinite(float(v)) for v in observation.center):
                raise ValueError("Track center must be finite.")
            if observation.class_id not in self.allowed_classes:
                continue
            # Process multiple intersections in estimated temporal order, not
            # JSON order, when one observation interval crosses several gates.
            ordered = []
            for index, gate in enumerate(self.gates):
                state = self.history.get((gate["gate_id"], observation.track_id))
                order_time = float("inf")
                if state:
                    point = self._intersection(state["point"], observation.center, *gate["line_points"])
                    distance = math.dist(state["point"], observation.center)
                    if point is not None and distance > EPSILON:
                        fraction = math.dist(state["point"], point)/distance
                        order_time = state["frame"] + fraction*(frame_index-state["frame"])
                ordered.append((order_time, index, gate))
            for _, _, gate in sorted(ordered, key=lambda item: (item[0], item[1])):
                gate_id = gate["gate_id"]
                key = gate_id, observation.track_id
                a, b = gate["line_points"]
                current = tuple(map(float, observation.center))
                side = self._side(current, a, b)
                previous = self.history.get(key)
                # A line contact alone is not a crossing. Keep the last nonzero
                # side while updating the actual most recent point on the line.
                if previous and side and previous["side"] and side != previous["side"] and key not in self.counted:
                    signed = "negative_to_positive" if previous["side"] < side else "positive_to_negative"
                    intersection = self._intersection(previous["point"], current, a, b)
                    reason = None
                    semantic = gate["direction_map"].get(signed)
                    if intersection is None:
                        reason = "outside_finite_segment"
                    elif semantic is None:
                        reason = "opposite_direction"
                    elif not any(point_in_polygon(intersection, poly) for poly in gate["eligibility_polygons"][semantic]):
                        reason = "outside_eligible_area"
                    elif self.lock_stream and observation.track_id in self.streams and self.streams[observation.track_id] != semantic:
                        reason = "stream_conflict"
                    if reason:
                        self.rejections.append({"frame": frame_index, "gate_id": gate_id, "track_id": observation.track_id, "reason": reason, "crossing_point": intersection, "candidate_direction": semantic})
                    else:
                        event = {"frame_before": previous["side_frame"], "frame_after": frame_index,
                            "time_s": frame_index/self.config["fps"], "gate_id": gate_id,
                            "track_id": observation.track_id, "direction": semantic,
                            "class_id": observation.class_id, "class_name": self.class_names[observation.class_id],
                            "confidence": observation.confidence, "crossing_point": intersection,
                            "observation_gap_frames": frame_index-previous["frame"],
                            "on_line_contact_frames": previous["on_line_frames"]}
                        self.counted.add(key)
                        self.streams.setdefault(observation.track_id, semantic)
                        self.counts[semantic] += 1
                        self.per_gate[gate_id][semantic] += 1
                        self.classwise.setdefault(event["class_name"], Counter({"IN": 0, "OUT": 0}))[semantic] += 1
                        self.events.append(event)
                        new_events.append(event)
                self.history[key] = {"point": current, "frame": frame_index,
                    "side": side or (previous["side"] if previous else 0),
                    "side_frame": frame_index if side else previous["side_frame"] if previous else frame_index,
                    "on_line_frames": 0 if side else (previous["on_line_frames"] if previous else 0)+1}
        return new_events

    def summary(self):
        assert len(self.events) == self.counts["IN"] + self.counts["OUT"]
        return {"counts": dict(self.counts), "per_gate": {k: dict(v) for k, v in self.per_gate.items()},
            "classwise": {k: dict(v) for k, v in self.classwise.items()},
            "events": len(self.events), "rejection_reasons": dict(Counter(r["reason"] for r in self.rejections)),
            "one_stream_per_track": self.lock_stream,
            "limitations": ["Tracker ID fragmentation can still count a physical vehicle more than once.",
                "A one-stream-per-track rule does not count a deliberate U-turn as a second opposite-direction pass in this clip protocol.",
                "This module consumes tracks; it does not recover undetected or untracked vehicles.",
                "Strict side-change counting differs from the historical upstream line-contact rule."]}
