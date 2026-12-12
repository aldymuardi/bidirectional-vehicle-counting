# Bidirectional vehicle counting

A research application that counts vehicles crossing finite IN/OUT gates in traffic
video. Existing Ultralytics models and trackers are combined with a project counting
layer, verified saved-track replay and an offline light UI.

[![CPU consistency checks](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml/badge.svg)](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml)
[Open in Colab](https://colab.research.google.com/github/aldymuardi/bidirectional-vehicle-counting/blob/main/notebooks/vehicle_counting_quickstart.ipynb)
· [v1.0.0rc1 downloads](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1)

![Animated recorded UI: four seconds each of urban daylight, divided-road daylight and night traffic. Class-colored boxes, active IN/OUT gates and per-scene saved counters are visible. The 12-second GIF loops; it does not perform live inference.](docs/visuals/readme_demo.gif)

**Recorded application preview.** Three four-second excerpts, shown at their original
elapsed speed and sampled to 10 animation FPS. Counters belong to each source scene
and reset with the montage loop. Animation/playback FPS is separate from model throughput.

[Full-quality MP4](docs/visuals/demo_preview.mp4) · [Full-resolution still](docs/visuals/readme_hero.png)
· [Three-scene gallery](docs/visual_gallery.md) · [Media credits](docs/visuals/VISUAL_CREDITS.md)

## At a glance

| Feature | Included |
|---|---|
| Main application | YOLO26n + ByteTrack, class-colored boxes and finite IN/OUT counting gates |
| Optional comparison | YOLO26n-seg + ByteTrack, with masks for inspection and presentation |
| Counting rule | Bounding-box centers in both model tasks |
| CPU replay | Eight saved R1 conditions and 7,200 rows; no GPU, weights or video required |
| Outputs | Saved events/counts, inspected tracks and an offline PNG/MP4 interface |

The detector/tracker algorithms remain upstream work. Development used assistant
support. This README includes presentation updates after the fixed `v1.0.0rc1`
snapshot; the release page records its exact source identity.

## Key results

The overview focuses on **YOLO26n + ByteTrack** across three 30-second clips.
The full experiment contains 24 TEST runs: eight conditions repeated three times
in one T4 session. Calibration checks are separate; repeats do not add independent scenes.

### Counting compared with the reference

![Main-application counts by direction. IN reference/prediction: TEST01 4/4, TEST02 23/23, TEST03 45/45. OUT: TEST01 4/4, TEST02 17/16, TEST03 46/40. Total reference 139, prediction 132, WAPE 5.04%.](docs/visuals/readme_counting_overview_v2.svg)

The confirmed reference has **139 crossings**, versus **132 predicted**: **5.04% WAPE**.
The uncertain K3 OUT case changes the reference to 140 and WAPE to 5.71%, with the same
predictions. The counting reference is limited and is not independent annotation.
[Source CSV](docs/visuals/data/T01_Count_By_Clip.csv) · [PNG](docs/visuals/readme_counting_overview_v2.png)
· [Evaluation and K3](docs/evaluation.md)

### Performance depends on the timer boundary

![Recorded mean FPS of detection plus ByteTrack on TEST01, TEST02 and TEST03, with sample-SD error bars over three repeats per clip. Pipeline, I/O loop and delivered H.264 output measure different work; later light-UI rendering and GIF playback are separate.](docs/visuals/readme_runtime_overview_v2.svg)

Bars show **mean ± sample SD over three repeats per clip** in one Tesla T4 session.
Pipeline includes model tracking, adaptation, counting and basic view; the I/O loop
and delivered H.264 output add further work. Source resolutions and tensor shapes differ.
The polished light UI and this GIF were rendered later and are separate from these timings.
[Source CSV](docs/visuals/data/T04_Runtime.csv) · [PNG](docs/visuals/readme_runtime_overview_v2.png)
· [Timer definitions](docs/evaluation.md)

Tracker comparisons, segmentation results and detailed figures are in the
[full gallery](docs/visual_gallery.md). To rebuild these overviews, install the analysis
extra and run `python scripts/build_readme_overviews.py --output-root regenerated_readme`.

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
