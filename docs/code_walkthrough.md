# Code walkthrough

Read the project in the order in this guide. The central counting module has no machine
learning dependency, so its decisions can be inspected independently of GPU execution.
All paths below refer to the supplied source tree.

## Files and responsibilities

| File | Main responsibility | Origin |
|---|---|---|
| [counter.py](../src/vehicle_counting/counter.py) | Observation validation, finite intersections, direction/region/stream checks, event ledger | Project-added; byte-identical to the archived counter |
| [adapter.py](../src/vehicle_counting/adapter.py) | Converts one tracked Results object to aligned observations; exports masks separately | Project-added; relative import adjusted for packaging |
| [replay.py](../src/vehicle_counting/replay.py) | Verifies package inputs and replays eight saved conditions | Project replay implementation adapted for package resources |
| [cli.py](../src/vehicle_counting/cli.py) | Argument parsing and lazy route dispatch | GH.02 package support |
| [research.py](../src/vehicle_counting/research.py) | Checks assets/source and delegates one frozen condition | GH.02 package support |
| [rendering/runner.py](../src/vehicle_counting/rendering/runner.py) | Validates a render request and writes PNG/MP4 plus JSON | GH.02 configurable presentation route |
| [rendering/light_ui.py](../src/vehicle_counting/rendering/light_ui.py) | Saved-state overlays and light UI drawing | Adapted from the archived project renderer |
| [paths.py](../src/vehicle_counting/paths.py) and [rendering/fonts.py](../src/vehicle_counting/rendering/fonts.py) | File boundaries, hashes, FFmpeg and font selection | GH.02 portability support |
| [run_controlled.py](../research/frozen_runtime/run_controlled.py) | One original locked inference condition and its measurements | Frozen exact-byte project research source |
| [support.py](../src/vehicle_counting/support.py) | Configures optional historical analysis tools | GH.02 working-copy support |
| [manage_assets.py](../scripts/manage_assets.py) | Lists/verifies assets; imports only registered ZIP members; explicit official-weight retrieval | GH.03 documentation and asset support |

Upstream YOLO, ByteTrack, BoT-SORT, Results and Masks implementations are supplied by
Ultralytics, rather than any of these project files. Their pinned source locations and
the file-by-file project mapping are recorded in [provenance](provenance.md).

## 1. Turn boxes into observations

`Observation.from_box` accepts a track ID, finite `xyxy` coordinates, class ID and
confidence. It rejects reversed coordinates and computes a source-pixel box center:

```python
return cls(int(track_id), ((x1+x2)/2, (y1+y2)/2), int(class_id), float(confidence))
```

The adapter reads `result.boxes.id`, `.cls`, `.conf` and `.xyxy` in the same order. It
checks aligned lengths, allowed classes and unique assigned IDs within a frame.
Only rows with an assigned ID become `Observation` instances. The class IDs are COCO
2/car, 3/motorcycle, 5/bus and 7/truck. An unassigned box can be visible in a rendering
without being eligible for an event.

## 2. Decide whether a finite crossing occurred

`BidirectionalCounter._side` uses the cross product divided by gate length to classify
a center relative to a directed gate. `_intersection` solves the two finite segment
parameters and rejects a parallel or out-of-range intersection. Both use `EPSILON`.
`point_in_polygon` includes polygon edges in the eligible area.

`update` requires strictly increasing frame indices and rejects duplicate track IDs in
one frame. It stores gate/track history and checks each candidate transition. A strict
side change alone is insufficient: an extension of a gate outside its endpoints must
not count. The direction map and eligibility polygons further restrict the intersection.

The rejection ledger distinguishes `outside_finite_segment`, `opposite_direction`,
`outside_eligible_area` and `stream_conflict`. Accepted events record the previous
side frame, current frame/time, gate/track/class, confidence, intersection, observation
gap and line-contact history. Their event time is the current source frame divided by
FPS; it is not a separately measured physical crossing timestamp.

The `counted` set uses `(gate_id, track_id)`. A new tracker ID for the same physical
vehicle can still produce a second event. Conversely, retaining a stream assignment
suppresses a later opposite-direction pass with the same ID. There is no physical
vehicle re-identification layer or missing-detection recovery in this counter.

## 3. Feed every gate once

The archived runner's tracked-frame path is:

```python
result = model.track(frame, persist=True, tracker=str(root / f"configs/{tracker}.yaml"), **cfg)[0]
row = adapter.consume(result, frame_index)
basic = adapter.draw_basic(frame, row)
```

The call is upstream inference/tracking. `consume` performs the project conversion and
all-gate update. `draw_basic` produces the same simple box/count view for both model
tasks in the timed pipeline. The later light UI is a different, offline rendering stage.
Changing the number of track calls or replacing the basic renderer would change that
benchmark definition.

## 4. Keep mask rows aligned

For segmentation, `export_masks` checks that the number of masks matches the box rows.
It exports `Masks.xy` polygons, source shape, object index, track ID (including `None`),
class, confidence and box. Coordinates are rounded to 0.01 source pixel for the saved
log. Polygon geometry is not passed to the counter. The masks therefore help explain
what the model returned without silently changing the counting anchor.

Mask extraction/serialization occurs outside the common pipeline interval but within
the full loop. The segmentation model's native decoding is already inside `model.track`.
These two costs must not be merged or described as absent. See [timing definitions](evaluation.md#timing).

## 5. Verify replay before presentation

`ReplayBundle.verify` checks hashes for 28 packaged inputs plus the counter source.
`rows` enforces consecutive zero-based frame positions and equal column lengths.
`replay_condition` rebuilds observations, requires the expected 900 rows, compares
the complete event list and checks counts, classwise totals and per-gate totals.
`--all` covers the eight R1 conditions. An absent condition is an error, not an estimate.

The renderer uses that verified bundle. Its state advances through the source prefix
before the first written excerpt frame. This explains why an excerpt can begin with
nonzero counters. It writes a sidecar so displayed counts can be reconciled against
the source event prefix later.

## 6. Inspect the frozen environment boundary

`research_run` reads the frozen protocol, lists its 24 TEST plus three calibration
conditions, and verifies the selected source/config/video/model hashes. `--check-only`
stops before inference. An actual request delegates one condition to the exact original
runner using a selected Python executable and a new output directory outside the runtime.

The original runner checks installed Ultralytics source hashes, the complete frozen
package set, CUDA, Torch version and T4 name. It initializes a fresh model/tracker/counter
for each condition, sets seeds/threads, performs five predict-only warmup calls, and
reopens from source frame zero. Hash-valid inputs alone do not demonstrate a restored GPU
environment. Do not remove assertions to make a different machine appear equivalent.

## 7. Understand optional analysis utilities

The seven utilities under `research_tools/` cover analysis, verification, plotting,
historical UI audit/packaging, mask review and the segmentation decision summary.
Some historical report templates remain Turkish. The supported wrapper requires a
working copy of the complete archived layout; direct execution of these old modules
is not a portable quick start.

The analysis session guard now requires the exact archived-session SHA-256, so a literal
hardware identifier need not be embedded in public source. Per-run GPU identity is
still checked against that session. This checks the old evidence only; a new execution
needs its own new session and analysis, rather than impersonating the old session.

## 8. Understand the asset helper

`manage_assets.py` reads [the asset manifest](../assets/manifest.json), accepts an explicit
asset root and operates on registered relative paths. ZIP import finds only matching
members, checks their sizes and hashes, and refuses to replace different existing data.
It does not blindly extract the whole research ZIP. Official model downloads require
explicit asset IDs and verified final bytes. No retrieval command loads the weights.

The helper does not modify the counting, adapter, replay or renderer implementation.
[gh02_code_hashes.json](../provenance/gh02_code_hashes.json) records the historical GH.02
Python baseline for this documentation stage.
