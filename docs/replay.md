# Replay tutorial

Replay is the shortest route to an executable result. It uses saved tracker observations
and the unchanged project counter, so the base package has no optional dependencies.
It checks consistency with archived predictions, rather than calculating new detections.

## Install and run

From the extracted source root, activate your virtual environment and install the package:

```sh
python -m pip install .
python -m vehicle_counting replay --all
```

The JSON contains eight per-run results and reports 7,200 total frame rows. Each run
must show `replayed_events_match_exactly: true`. The complete event details and counts,
per-gate totals and classwise totals are checked internally before success is returned.
The source ZIP includes all necessary replay inputs.

## Select a single condition

```sh
python -m vehicle_counting replay --clip TEST03 --task detect --tracker bytetrack
python -m vehicle_counting replay --clip TEST03 --task segment --tracker bytetrack
python -m vehicle_counting replay --run-id BIDIR_TEST02_detect_botsort_R1
```

The expected archived predictions are:

| Clip | Model task | Tracker | Frames | IN | OUT |
|---|---|---|---:|---:|---:|
| TEST01 | detect | ByteTrack | 900 | 4 | 4 |
| TEST01 | detect | BoT-SORT | 900 | 4 | 4 |
| TEST01 | segment | ByteTrack | 900 | 4 | 4 |
| TEST02 | detect | ByteTrack | 900 | 23 | 16 |
| TEST02 | detect | BoT-SORT | 900 | 23 | 16 |
| TEST03 | detect | ByteTrack | 900 | 45 | 40 |
| TEST03 | detect | BoT-SORT | 900 | 44 | 41 |
| TEST03 | segment | ByteTrack | 900 | 39 | 39 |

These are prediction totals, not independent reference counts. Segmentation was not
executed for TEST02 or with BoT-SORT; selecting either combination returns an error.

## Inspect the data

The [replay index](../src/vehicle_counting/resources/replay_index.json) maps run IDs to
compressed frame rows, saved events and prepared summaries. A frame row contains
`frame`, `ids`, `classes`, `confidences` and `boxes_xyxy` with aligned array positions.
A missing track ID is represented by `null`. Unassigned rows remain visible to an
auditor but are not counted. Frame positions must run from 0 through 899.

The saved summaries are public preparation copies with only the fields needed for
this route; their transformations are recorded in
[public_data_preparation.json](../provenance/public_data_preparation.json). Original
summary hashes remain in the index. Replay input and counter hashes are checked
against that index before comparison. This is an integrity check against the supplied
index, rather than cryptographic proof of authorship or independent scene truth.

An optional `--bundle PATH` uses another complete replay bundle with the same schema.
It is not a route to arbitrary raw video. Editing track rows, event files, geometry or
counter source will normally fail the integrity check, rather than silently changing
the archived result. A deliberate new protocol should have its own version and evidence.

## Regression checks and interpretation

```sh
python -m unittest discover -s tests -v
```

There are 15 counter regression tests. One retains a historical draft-geometry fixture
as a diagnostic. It is explicitly not final geometry or an accuracy label set. These
tests address counting behavior; they do not measure YOLO accuracy, tracker identity
quality or segmentation IoU.

Successful replay shows that relocating and packaging the counter preserved events
for these saved observations. It does not rerun the detector, restore the GPU session,
or turn the same three traffic scenes into a larger independent test set. Continue to
[evaluation](evaluation.md) for the accuracy comparisons and reference limitations.
