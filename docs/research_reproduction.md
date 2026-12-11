# Frozen research reproduction

This guide describes the existing strict research route. It is more demanding than
replay or offline rendering, because it executes a model and preserves the original
environment checks. No command here silently starts the full 24-run experiment.

## What is frozen?

The supplied [protocol](../research/frozen_runtime/bidirectional_protocol.json) declares
24 TEST runs: detection with ByteTrack and BoT-SORT on three clips, plus segmentation
with ByteTrack on TEST01/03, each repeated three times. Three CAL01 validations precede
that historical TEST execution. TEST clips have 900 frames each; CAL01 has 300.

The original research session used Linux, a virtual environment, **Tesla T4**, Ultralytics
**8.4.227** and Torch **2.14.1+cu130**. The complete package set is recorded in
[research-linux-cuda.lock.txt](../requirements/research-linux-cuda.lock.txt). Installed
Ultralytics file hashes, project runner hashes, geometry, tracker YAMLs, model weights
and videos are part of the protocol. A package version string alone is insufficient.

The inference settings are `imgsz=640`, `rect=True`, batch 1, classes `[2,3,5,7]`,
confidence 0.10, IoU 0.50, `max_det=300`, FP32 (`half=False`), NMS enabled and the
end-to-end backend disabled. `retina_masks=False` is frozen. Seeds are zero; Torch
intra/inter-op and OpenCV thread limits are two. TF32 and cuDNN benchmarking are disabled.

The source images do not all create the same actual tensor shape. TEST01/03 used
1×3×384×640; TEST02 used 1×3×480×640. Do not call these identical workloads just because
their configured `imgsz` matches.

## Inspect without inference

List the predeclared conditions from the small source tree:

```sh
python -m vehicle_counting research-run --runtime-root research/frozen_runtime --list
```

This returns 27 conditions, including their calibration/TEST distinction. It does not
require the large assets or validate hardware. Choose one listed run ID for subsequent
checks, rather than inventing a new combination.

## Restore inputs in a separate directory

Copy `research/frozen_runtime` into a new `research_runtime` directory outside the source
tree. Import the registered exact inputs and weights into that copy:

```sh
python scripts/manage_assets.py import-zip --archive COV04_Bidirectional_24_Run_Runtime_V1.zip --group research --root research_runtime
python scripts/manage_assets.py verify --group research --root research_runtime
python -m vehicle_counting research-run --runtime-root research_runtime --run-id BIDIR_TEST01_detect_bytetrack_R1 --check-only
```

The copy operation is a normal directory copy in your file manager or shell. The
`research_runtime` root must contain `bidirectional_protocol.json`, `run_controlled.py`,
the frozen lock/config files, and `inputs/` and `models/`. This preserves the source
candidate and keeps outputs separate. The wrapper's `--check-only` verifies selected
source/assets, not the installed environment, CUDA execution or all 27 conditions.

The frozen environment must be restored separately using the archived package lock
and matching package sources. Installing the project's base or render extras does
not do this. The complete `pip freeze` set must match the runner lock exactly, so
adding this package or notebook libraries to the research virtual environment can
invalidate it. Keep the lightweight CLI environment separate and pass the research
Python executable through `--python`.

## Explicitly run one condition

After the matching research environment and runtime are ready, a one-condition request
has this form. The paths to executables/results are user-selected local paths:

```sh
python -m vehicle_counting research-run --runtime-root research_runtime --run-id BIDIR_TEST01_detect_bytetrack_R1 --output new_reproduction/TEST01_detect_R1 --python /path/to/research-venv/bin/python
```

The new output directory must not exist and must remain outside the immutable runtime.
The original runner verifies its strict environment before proceeding. A different
GPU, changed package set, or installed-source mismatch must be recorded as a different
execution; removing its assertions would not reproduce the old protocol.

The historical batch required all three CAL01 validations to reproduce **10 IN / 7 OUT**
before starting TEST runs. The public single-condition wrapper does not implement that
entire batch/calibration gate. For a formal fresh batch, retain the full calibration
sequence, run order and single-session checks in a separately documented execution.
The quick-start notebook never runs that batch.

Each new run requires fresh model/tracker/counter state. Five predict-only warmup calls
must leave counting/tracking state empty; processing reopens the video at frame zero.
Store the new summary, events, tracking log, frame timing observations, checksums and
output video as new evidence. A nominally identical machine can still yield different
timing; compare definitions as well as numerical values.

## Analysis and archive boundaries

The archived authoritative execution is `20261210_153541_178be1`. Its original session
and outputs are not replaced by a new reproduction. The historical 18-run execution
has different geometry/counting and timing boundaries and remains separate too.

The optional `research-tool` route is an archival maintenance route. Its layout check is:

```sh
python -m vehicle_counting research-tool --tool analyze --workspace-root /path/to/research-working-copy --check-only
```

That working copy needs the complete `outputs/Odev3_Bidirectional/` evidence hierarchy,
including the verified COV04 core/results, COV05 audit/downloaded results, frozen
reference and derived-stage inputs. The compact replay ZIP is insufficient. The
seven utilities have been import-checked, but GH.02/GH.03 do not claim a complete fresh
execution of their historical analysis/UI pipeline.

The historical analysis guard checks the exact old session checksum. It is not a
generic analysis entry point for a new reproduction. New results need a new manifest,
session identity, reference policy and analysis record. A reference checksum or session
hash must never be changed just to make old utilities accept unrelated results.
