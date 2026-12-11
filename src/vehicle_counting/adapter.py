"""One tracked Results object supplies all gates and aligned mask observations.

This project adapter uses Ultralytics 8.4.227 under its upstream AGPL-3.0
license. Counting remains based on source-frame box centers in both tasks.
"""
from __future__ import annotations

import cv2
import numpy as np
from .counter import BidirectionalCounter, Observation

NAMES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
COLORS = {2: (240, 184, 112), 3: (176, 204, 105), 5: (235, 166, 186), 7: (142, 165, 237)}


class LiveGateAdapter:
    def __init__(self, geometry):
        self.geometry = geometry
        self.counter = BidirectionalCounter(geometry, NAMES)
        self.frames = 0

    def consume(self, result, frame_index):
        """Never call a model here. All rows use the same returned Results order."""
        assert frame_index == self.frames
        assert tuple(result.orig_shape) == (self.geometry["height"], self.geometry["width"])
        boxes = result.boxes
        count = 0 if boxes is None else len(boxes)
        ids = [None] * count if boxes is None or boxes.id is None else [int(x) for x in boxes.id.cpu().tolist()]
        classes = [] if boxes is None else [int(x) for x in boxes.cls.cpu().tolist()]
        scores = [] if boxes is None else [float(x) for x in boxes.conf.cpu().tolist()]
        xyxy = [] if boxes is None else boxes.xyxy.cpu().tolist()
        assert len(ids) == len(classes) == len(scores) == len(xyxy)
        assert all(c in NAMES for c in classes)
        assigned = [i for i in ids if i is not None]
        assert len(assigned) == len(set(assigned)), "Duplicate track ID in one frame."
        observations = [Observation.from_box(i, box, cls, score) for i, box, cls, score in zip(ids, xyxy, classes, scores) if i is not None]
        self.counter.update(frame_index, observations)
        self.frames += 1
        return {"frame": frame_index, "ids": ids, "classes": classes, "confidences": scores, "boxes_xyxy": xyxy}

    def export_masks(self, result, row):
        """Run outside the controlled pipeline timer; retain unassigned rows."""
        count = len(row["ids"])
        if result.masks is None:
            assert count == 0, "Nonempty segment result has no masks."
            polygons = []
        else:
            assert len(result.masks) == count, "Mask and box rows lost alignment."
            polygons = result.masks.xy
            assert len(polygons) == count
        objects = []
        width, height = self.geometry["width"], self.geometry["height"]
        for index, polygon in enumerate(polygons):
            polygon = np.asarray(polygon, dtype=float).reshape(-1, 2)
            assert np.isfinite(polygon).all()
            if len(polygon):
                assert polygon[:, 0].min() >= -1 and polygon[:, 0].max() <= width + 1
                assert polygon[:, 1].min() >= -1 and polygon[:, 1].max() <= height + 1
            objects.append({"object_index": index, "track_id": row["ids"][index], "class_id": row["classes"][index],
                "confidence": row["confidences"][index], "box_xyxy": row["boxes_xyxy"][index],
                "polygon_xy": polygon.round(2).tolist()})
        return {"frame": row["frame"], "original_shape_hw": [height, width], "encoding": "Ultralytics Masks.xy; source pixels, rounded to 0.01 pixel; no pixel-GT claim", "objects": objects}

    def draw_basic(self, frame, row):
        """Identical basic renderer for detection and segmentation benchmark calls."""
        canvas = frame.copy()
        for gate in self.geometry["gates"]:
            points = [tuple(round(v) for v in p) for p in gate["line_points"]]
            cv2.line(canvas, *points, (14, 20, 30), 6, cv2.LINE_AA)
            cv2.line(canvas, *points, (65, 218, 225), 2, cv2.LINE_AA)
        for track_id, cls, score, box in zip(row["ids"], row["classes"], row["confidences"], row["boxes_xyxy"]):
            x1, y1, x2, y2 = map(round, box)
            color = COLORS[cls]
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (14, 20, 30), 4)
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
            label = f'{NAMES[cls]} | ID {track_id if track_id is not None else "unassigned"} | {score:.2f}'
            cv2.putText(canvas, label, (max(0, x1), max(18, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, .48, (14, 20, 30), 4, cv2.LINE_AA)
            cv2.putText(canvas, label, (max(0, x1), max(18, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, .48, color, 1, cv2.LINE_AA)
        cv2.rectangle(canvas, (12, 10), (360, 46), (14, 20, 30), -1)
        counts = self.counter.counts
        cv2.putText(canvas, f'IN {counts["IN"]}   OUT {counts["OUT"]}   frame {row["frame"]}', (22, 34), cv2.FONT_HERSHEY_SIMPLEX, .65, (235, 240, 245), 2, cv2.LINE_AA)
        return canvas


def draw_mask_sample(frame, mask_row):
    """Separate presentation preview, never part of the common pipeline timer."""
    overlay = frame.copy()
    for item in mask_row["objects"]:
        polygon = np.array(item["polygon_xy"], np.int32).reshape(-1, 1, 2)
        if len(polygon) >= 3:
            cv2.fillPoly(overlay, [polygon], COLORS[item["class_id"]])
    return cv2.addWeighted(overlay, .35, frame, .65, 0)
