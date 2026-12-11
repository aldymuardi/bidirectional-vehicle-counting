# Architecture and data flow

The application answers a specific question: how do tracked vehicle observations become
reproducible IN/OUT events at configured gates? Model inference, event counting and
presentation are distinct stages, so a visually convincing overlay cannot replace
an evaluation of the underlying events.

## The three routes

```mermaid
flowchart TD
    A[Exact prepared video] --> B[Upstream YOLO model and tracker]
    B --> C[Project Results adapter]
    C --> D[Bounding-box centers with track IDs]
    D --> E[Project finite-gate counter]
    C --> F[Saved track and mask observations]
    E --> G[Saved crossing events and counts]
    F --> H[Replay using the same counter]
    H --> I[Check every archived event and summary]
    F --> J[Offline renderer]
    G --> J
    A --> J
    J --> K[PNG or MP4 plus provenance sidecar]
```

The upper path describes the frozen research execution. The replay and rendering
paths consume its saved outputs and do not load a model. A segmentation result adds
polygon observations to the record, but its counting path still uses box centers.

## Inference and tracking: upstream responsibility

The archived runner constructs an Ultralytics YOLO model from an official checkpoint
and calls `model.track` once per source frame with `persist=True` and an explicit
tracker YAML. YOLO supplies detections or instance masks, while ByteTrack or BoT-SORT
maintains IDs. The project does not reimplement those algorithms.

The primary model is `yolo26n.pt`; the optional model is `yolo26n-seg.pt`. These are
different checkpoints. Their comparison therefore measures the combined effect of
the selected model task/checkpoint and its processing path. It cannot isolate a
universal benefit or cost of adding masks to identical predictions.

## Adaptation and counting: project responsibility

[`LiveGateAdapter`](../src/vehicle_counting/adapter.py) reads one returned Results object
and keeps the box, ID, class and confidence arrays aligned. It does not call the model.
Rows without assigned IDs remain in the observation log, but cannot create a counting
event. The adapter passes a single observation set to all gates through one counter.
There is no second tracking update for another gate or for the segmentation overlay.

[`Observation.from_box`](../src/vehicle_counting/counter.py) calculates
`((x1 + x2) / 2, (y1 + y2) / 2)` in source-frame pixels. The counter checks a directed,
finite line segment and the flow eligibility polygons. Gate labels IN/OUT come from
the configuration; a positive signed side is not inherently IN.

For a proposed event, the counter requires a strict transition between opposite
nonzero sides, an intersection on the finite segment, an accepted signed direction,
an intersection inside the relevant eligibility polygon, and no conflicting stream
assignment. A track can contribute once per gate. With the frozen
`one_stream_per_track` setting, its first accepted flow also prevents an opposite
flow later in that clip. This is a protocol rule, rather than a general solution to U-turns.

Contact with the line alone is insufficient. On-line observations preserve the last
nonzero side while updating the latest point. Missing observations may bridge a gap;
the event records `observation_gap_frames`. Gate candidates within one observation
interval are processed in estimated crossing-time order. Full counter details and
their limitations are in [the code walkthrough](code_walkthrough.md).

## Saved evidence and replay

The compact package contains one R1 record per executed condition: six detection
conditions across TEST01–03 and two segmentation conditions across TEST01/03. Each
record has 900 frame rows. The R2/R3 records and timing evidence belong to the full
historical experiment, rather than the compact replay sample.

The replay index identifies each tracks/events/summary file and its hash. Replay also
checks the unchanged counter source hash. It then rebuilds the events and compares
their complete details, not only their total number. Counts, per-gate totals and
classwise totals must match the saved summaries. This proves consistency of this
counter with these observations; physical vehicle accuracy needs reference annotation.

## Rendering and presentation

The renderer first verifies the replay data and the requested condition. It verifies
the exact video hash, dimensions, frame count and frame rate. A mask overlay additionally
requires the corresponding exact R1 polygon log. The same class palette applies across
all videos, and the configured active IN/OUT gates are drawn in the source view.

Rendering an excerpt advances observation/event state from source frame zero before
writing the selected range. The displayed time refers to the original prepared clip.
A new output name is required. PNG/JPEG is a single-frame route; MP4 uses FFmpeg and
is explicitly requested through frame-range arguments.

The output JSON sidecar records source range, displayed prefix counts, run IDs,
source/output hashes and the absence of new inference or benchmark measurement. The
modern 1920×1080 layout is generated offline. Its resolution and playback FPS do not
describe the model input tensor or inference throughput.

## Boundaries that matter when extending the application

The frozen clip geometry and the renderer's video hashes intentionally prevent a
different recording from being silently treated as the archived experiment. A new
camera requires its own dimensions, gates, eligible regions and reference review.
The public wrapper currently delegates only frozen conditions for new inference.
Changing those restrictions would be an application extension with new validation,
rather than a documentation edit.

The optional historical analysis utilities also have a narrower contract: they expect
the complete historical working-copy layout. They are retained for traceability and
are not required for the quick start. See [research reproduction](research_reproduction.md)
and [provenance](provenance.md).
