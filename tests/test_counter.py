"""Behavioral tests for edge cases and the actual reviewed TEST01 overlaps."""

import copy
import json
import unittest
from pathlib import Path

from vehicle_counting.counter import BidirectionalCounter, Observation


def config(gates=None):
    polygon = [[0,0],[20,0],[20,20],[0,20]]
    return {"width":21,"height":21,"fps":30,"one_stream_per_track":True,
        "gates":gates or [{"gate_id":"OUT","line_points":[[10,2],[10,18]],
            "direction_map":{"negative_to_positive":"OUT"},
            "eligibility_polygons":{"OUT":[polygon]}}]}


class CrossingTests(unittest.TestCase):
    def counter(self):
        return BidirectionalCounter(config())

    def test_valid_out_once_despite_repeated_crossings(self):
        counter=self.counter()
        for frame, point in enumerate([(15,10),(5,10),(15,10),(5,10)]):
            counter.update(frame,[Observation(1,point)])
        self.assertEqual(counter.summary()["counts"],{"IN":0,"OUT":1})

    def test_opposite_crossing_does_not_consume_deduplication(self):
        counter=self.counter()
        for frame,point in enumerate([(5,10),(15,10),(5,10)]):
            counter.update(frame,[Observation(1,point)])
        self.assertEqual(counter.counts["OUT"],1)
        self.assertEqual(counter.rejections[0]["reason"],"opposite_direction")

    def test_outside_finite_gate(self):
        counter=self.counter()
        counter.update(0,[Observation(1,(15,1))])
        counter.update(1,[Observation(1,(5,1))])
        self.assertEqual(len(counter.events),0)

    def test_first_observation_after_gate_is_not_a_crossing(self):
        counter=self.counter()
        counter.update(0,[Observation(1,(5,10))])
        counter.update(1,[Observation(1,(4,10))])
        self.assertEqual(len(counter.events),0)

    def test_contact_and_retreat_does_not_count(self):
        counter=self.counter()
        for frame,point in enumerate([(15,10),(10,10),(15,10)]):
            counter.update(frame,[Observation(1,point)])
        self.assertEqual(len(counter.events),0)

    def test_contact_then_true_crossing_counts(self):
        counter=self.counter()
        for frame,point in enumerate([(15,10),(10,10),(5,10)]):
            counter.update(frame,[Observation(1,point)])
        self.assertEqual(counter.counts["OUT"],1)

    def test_travel_on_line_outside_gate_does_not_invent_inside_crossing(self):
        counter=self.counter()
        for frame,point in enumerate([(15,10),(10,19),(5,10)]):
            counter.update(frame,[Observation(1,point)])
        self.assertEqual(len(counter.events),0)

    def test_shared_gate_assigns_opposite_semantics(self):
        cfg=config()
        cfg["gates"][0]["direction_map"]["positive_to_negative"]="IN"
        cfg["gates"][0]["eligibility_polygons"]["IN"]=[[[0,0],[20,0],[20,20],[0,20]]]
        counter=BidirectionalCounter(cfg)
        counter.update(0,[Observation(1,(15,10)),Observation(2,(5,10))])
        counter.update(1,[Observation(1,(5,10)),Observation(2,(15,10))])
        self.assertEqual(counter.summary()["counts"],{"IN":1,"OUT":1})

    def test_stream_lock_uses_crossing_order_not_gate_order(self):
        polygon=[[0,0],[20,0],[20,20],[0,20]]
        gates=[{"gate_id":"IN","line_points":[[0,5],[20,5]],"direction_map":{"negative_to_positive":"IN"},"eligibility_polygons":{"IN":[polygon]}},
            {"gate_id":"OUT","line_points":[[8,0],[8,20]],"direction_map":{"negative_to_positive":"OUT"},"eligibility_polygons":{"OUT":[polygon]}}]
        counter=BidirectionalCounter(config(gates))
        counter.update(0,[Observation(1,(10,0))])
        counter.update(1,[Observation(1,(0,10))])
        self.assertEqual(counter.summary()["counts"],{"IN":0,"OUT":1})
        self.assertIn("stream_conflict",counter.summary()["rejection_reasons"])

    def test_eligibility_polygon_blocks_nonroad_crossing(self):
        cfg=config()
        cfg["gates"][0]["eligibility_polygons"]["OUT"]=[[[0,0],[20,0],[20,8],[0,8]]]
        counter=BidirectionalCounter(cfg)
        counter.update(0,[Observation(1,(15,10))]);counter.update(1,[Observation(1,(5,10))])
        self.assertEqual(len(counter.events),0)
        self.assertEqual(counter.rejections[0]["reason"],"outside_eligible_area")

    def test_frame_gap_is_recorded(self):
        counter=self.counter()
        counter.update(0,[Observation(1,(15,10))]);counter.update(8,[Observation(1,(5,10))])
        self.assertEqual(counter.events[0]["observation_gap_frames"],8)

    def test_invalid_frame_order_is_rejected(self):
        counter=self.counter();counter.update(0,[])
        with self.assertRaises(ValueError):counter.update(0,[])

    def test_duplicate_frame_identity_is_rejected(self):
        with self.assertRaises(ValueError):self.counter().update(0,[Observation(1,(2,2)),Observation(1,(3,3))])

    def test_invalid_box_is_rejected(self):
        with self.assertRaises(ValueError):Observation.from_box(1,[5,5,1,1],2)

    def test_real_TEST01_original_draft_rejects_two_IN_overlaps(self):
        audit_file=Path(__file__).resolve().parent/"context/TEST01_Geometry_Audit.json"
        if not audit_file.exists(): raise FileNotFoundError("The included historical draft regression fixture is missing.")
        audit=json.loads(audit_file.read_text())
        gate={"gate_id":"CITY_OUT","line_points":[[1400,690],[1400,920]],
            "direction_map":{"negative_to_positive":"OUT"},
            "eligibility_polygons":{"OUT":[[[1300,650],[1500,650],[1500,950],[1300,950]]]}}
        cfg={"width":1920,"height":1080,"fps":30,"gates":[gate]}
        for tracker in ["bytetrack","botsort"]:
            counter=BidirectionalCounter(cfg)
            rows=audit["summary"][tracker]["reviewed_in_vehicles_also_intersecting_vertical"]
            for frame,row in enumerate(rows):
                tid=row["track_id"];y=row["event"]["point"][1]
                counter.update(frame*2,[Observation(tid,(1390,y))])
                counter.update(frame*2+1,[Observation(tid,(1410,y))])
            self.assertEqual(counter.counts["OUT"],0)
            self.assertEqual(counter.summary()["rejection_reasons"]["opposite_direction"],2)


if __name__=="__main__":
    unittest.main(verbosity=2)
