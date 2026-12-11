# Bidirectional vehicle counting

A Python research application for counting cars, motorcycles, buses and trucks
across finite IN/OUT gates in traffic video. It combines existing Ultralytics
YOLO26 and tracking implementations with a project counting layer, audited saved
observations and an offline video interface.

**Main mode:** YOLO26n + ByteTrack. **Optional comparison:** YOLO26n-seg + ByteTrack.
Both modes count **bounding-box centers**; segmentation masks are used for inspection
and presentation. The project does not introduce a new detector or tracker.

This is release candidate **1.0.0rc1**, prepared on 2026-12-12.
The [pre-release page](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1) records downloadable artifacts and the source identity. The course report is complete; the final
narrated submission video is still a separate task. Development used assistant support.


![Light application UI showing urban daylight, consistent class-colored boxes, active IN/OUT gate geometry and prefix counters 0 IN, 2 OUT. This is a re-render of saved observations, not live inference.](docs/visuals/readme_hero.png)

TEST01: Urban daylight; saved detection/ByteTrack R1 at zero-based frame 570 (19.00 s), 0 IN / 2 OUT accumulated from the source prefix. [Three-scene gallery, diagrams and charts](docs/visual_gallery.md) · [12-second recorded preview](docs/visuals/demo_preview.mp4) · [Media credits](docs/visuals/VISUAL_CREDITS.md)

[![CPU consistency checks](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml/badge.svg)](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml)
[Open the notebook in Colab](https://colab.research.google.com/github/aldymuardi/bidirectional-vehicle-counting/blob/main/notebooks/vehicle_counting_quickstart.ipynb)

## Start with replay

Download `GH07_Source_1.0.0rc1.zip` from the [release page](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1).
Alternatively clone this repository. Extract the ZIP and open a terminal in the directory containing
`pyproject.toml`. Use Python 3.10 or newer; Python 3.12 Windows was used for the
isolated base-package checks. A virtual environment keeps the installation separate.

```sh
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on Linux/macOS, or
`.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Then run:

```sh
python -m pip install .
python -m vehicle_counting check-environment
python -m vehicle_counting replay --all
python -m unittest discover -s tests -v
```

The equivalent console command is `vehicle-counting`. Replay needs no GPU, weights,
video, NumPy, OpenCV or PyTorch. It checks eight included R1 conditions, containing
**7,200 recorded frames**, against every saved event and the count summaries. Successful
JSON output reports `runs_verified: 8`, `frames_verified: 7200` and
`new_model_execution: false`. The 15 counter regression tests are separate from
detector/tracker accuracy evaluation.

## Choose the route you need

| Route | What it does | Additional inputs | Evidence it provides |
|---|---|---|---|
| Replay | Runs the unchanged counter over saved observations | None | Event and count equivalence with the archived outputs |
| Render | Rebuilds the light UI from saved tracks/events, and optional masks | Exact prepared video; render dependencies; FFmpeg for MP4 | An inspectable rendering of those saved observations |
| Research reproduction | Delegates one predeclared condition to the frozen runner | Exact runtime, weights, Linux/CUDA environment and Tesla T4 | A new execution, separately identified and checked |

Rendering does not perform inference. The current CLI does not offer a general
arbitrary-video inference mode. Replacing a source clip or changing gates is a new
experiment and needs its own configuration and evaluation.

## Render a saved result

Obtain the exact assets following [the asset guide](docs/assets.md). Original recordings
and prepared clips have different checksums. The source ZIP intentionally omits
original/full prepared input videos, weights, mask logs, font files and FFmpeg executables. A separately credited 12-second derived demo is included under `docs/visuals/`.

```sh
python -m pip install ".[render]"
python scripts/manage_assets.py verify --group render --root assets/local
python -m vehicle_counting render --clip TEST03 --source assets/local/inputs/TEST03.mp4 --frame 360 --output outputs/night.png
```

This creates a 1920×1080 preview and `outputs/night.png.json`. For the saved ByteTrack
condition at source frame 360, the displayed prefix is **15 IN / 12 OUT**. A preview
of a later frame includes events from earlier source frames.

For masks, import the two saved R1 logs and follow the
[segmentation comparison example](docs/rendering.md#compare-detection-and-segmentation).
Video excerpts, font selection and FFmpeg configuration are also described there.
The UI is an offline presentation layout, rather than an interactive web application.
An MP4 playing at 30 FPS does not establish 30 FPS inference.

## What the archived results show

The authoritative experiment contains **24 TEST runs**, eight conditions repeated
three times on one T4 session. There are three 30-second TEST clips, or **2,700 unique
TEST frame positions**. Three CAL01 validations are separate. Repeats supply timing
observations; they do not create additional independent traffic scenes.

| Counting comparison | Reference | Predicted IN / OUT | WAPE |
|---|---:|---:|---:|
| Detection + ByteTrack, all three clips | 139 | 72 / 60 | 5.04% |
| Detection + BoT-SORT, all three clips | 139 | 71 / 61 | 5.04% |
| Detection + ByteTrack, matched TEST01 + TEST03 | 99 | 49 / 44 | 6.06% |
| Segmentation + ByteTrack, matched TEST01 + TEST03 | 99 | 43 / 43 | 13.13% |

The uncertain night case K3 changes the reference to 140 overall and 100 on the matched
subset. The corresponding WAPE values become 5.71% overall for both detection trackers,
7.00% for matched detection and 14.00% for matched segmentation. Predictions do not change.
These are descriptive comparisons with a limited, non-independent counting reference.
See [evaluation](docs/evaluation.md), [limitations](docs/limitations.md), and the
[source-linked numerical snapshot](docs/data/evaluation_snapshot.json) before interpreting them.

## Documentation

- [Verification and CPU CI](docs/verification.md)

- [Visual gallery and source-linked figures](docs/visual_gallery.md)
- [N05 night case](docs/night_case.md)

- [Architecture and data flow](docs/architecture.md)
- [Code walkthrough and the boundary with upstream code](docs/code_walkthrough.md)
- [Replay tutorial and expected results](docs/replay.md)
- [Offline rendering tutorial](docs/rendering.md)
- [Exact assets, checksums and source licenses](docs/assets.md)
- [Frozen research reproduction](docs/research_reproduction.md)
- [Evaluation and timing definitions](docs/evaluation.md)
- [Limitations and evidence boundaries](docs/limitations.md)
- [Colab setup and notebook instructions](docs/colab.md)
- [Code provenance and third-party references](docs/provenance.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Colab notebook](notebooks/vehicle_counting_quickstart.ipynb)

## Attribution and release status

Ultralytics **8.4.227** is pinned to commit
[`f0974362ffa732a7e4fe705a4e5f82cc95887157`](https://github.com/ultralytics/ultralytics/tree/f0974362ffa732a7e4fe705a4e5f82cc95887157).
Its model and tracker implementations remain upstream work. The upstream license text
is preserved in [licenses/Ultralytics-AGPL-3.0.txt](licenses/Ultralytics-AGPL-3.0.txt).
Project-added components are identified in [the source map](provenance/source_to_public_map.csv).

The software is licensed under [AGPL-3.0-only](LICENSE), with scope in [NOTICE](NOTICE),
[third-party notices](THIRD_PARTY_NOTICES.md) and [generated-data terms](DATA_NOTICE.md).
Media credits remain per source in [MEDIA_ATTRIBUTION.md](MEDIA_ATTRIBUTION.md).
See [the release candidate](docs/release_candidate.md), [support matrix](docs/support_matrix.md),
[changelog](CHANGELOG.md) and [citation metadata](CITATION.cff). The prepared source and
instructor ZIP share one local Git commit recorded in their outer identity files.
The [live CPU workflow](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml) reports per-commit status.
Public release availability is checked separately from historical local checks; no PyPI
publication, fresh GPU restoration or untested platform support is implied.
