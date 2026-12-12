# Visual gallery

These are actual archived observations re-rendered in the English light UI. Counts are
accumulated at the selected source frame, not the full-clip total. The primary mode is
YOLO26n + ByteTrack; box centers drive the counter. Original clips and event references
remain unchanged. [All visual credits](visuals/VISUAL_CREDITS.md) apply when reusing media.

## README animation and compact results

The [README](../README.md) opens with a [12-second GIF](visuals/readme_demo.gif) sampled
at 10 animation FPS from the unchanged credited MP4. It keeps the source elapsed time;
the loop and scene cuts reset the displayed source context. [Encoding and source states](visuals/readme_demo_recipe.json)
identify the actual sampled frames. The full MP4 retains more visual detail.

Two compact main-mode figures summarize [counts](visuals/readme_counting_overview_v2.svg)
and [runtime](visuals/readme_runtime_overview_v2.svg). Their [data record](visuals/readme_results_data.json)
and [plot source](../scripts/build_readme_overviews.py) preserve the numerical inputs.
The detailed multi-tracker, segmentation and timing figures below retain their full scope.

## Three traffic conditions

The mobile cards retain the source viewport and restate its verified prefix counters.
Open each full UI image to inspect the complete side panel. Cropping/resizing is disclosed;
it does not add detections or change the counting geometry.

### TEST01

![Light application UI showing urban daylight, consistent class-colored boxes, active IN/OUT gate geometry and prefix counters 0 IN, 2 OUT. This is a re-render of saved observations, not live inference.](visuals/test01_scene_card.png)

TEST01: Urban daylight; saved detection/ByteTrack R1 at zero-based frame 570 (19.00 s), 0 IN / 2 OUT accumulated from the source prefix. Mobile card crops the existing video viewport and restates its verified counters.

[Full UI](visuals/test01_saved_ui.png) · [Exact frame metadata](visuals/test01_saved_ui.png.json)

### TEST02

![Light application UI showing daylight divided road, consistent class-colored boxes, active IN/OUT gate geometry and prefix counters 11 IN, 3 OUT. This is a re-render of saved observations, not live inference.](visuals/test02_scene_card.png)

TEST02: Daylight divided road; saved detection/ByteTrack R1 at zero-based frame 270 (9.00 s), 11 IN / 3 OUT accumulated from the source prefix. Mobile card crops the existing video viewport and restates its verified counters.

[Full UI](visuals/test02_saved_ui.png) · [Exact frame metadata](visuals/test02_saved_ui.png.json)

### TEST03

![Light application UI showing night divided road, consistent class-colored boxes, active IN/OUT gate geometry and prefix counters 15 IN, 12 OUT. This is a re-render of saved observations, not live inference.](visuals/test03_scene_card.png)

TEST03: Night divided road; saved detection/ByteTrack R1 at zero-based frame 360 (12.00 s), 15 IN / 12 OUT accumulated from the source prefix. Mobile card crops the existing video viewport and restates its verified counters.

[Full UI](visuals/test03_saved_ui.png) · [Exact frame metadata](visuals/test03_saved_ui.png.json)

## Short recorded preview

[Open/download the 12-second MP4](visuals/demo_preview.mp4). It is silent and uses hard
cuts at four and eight seconds. Each scene retains its own source-prefix count and
source clock; counters must not be summed across a cut. The three source ranges are
TEST01 frames 540–659 (18–22 s), TEST02 240–359 (8–12 s), and TEST03 330–449 (11–15 s).
Frame ranges are inclusive; time intervals are end-exclusive. Playback is 30 FPS and
is not an inference-throughput claim. [All-frame source mapping](visuals/demo_preview_timeline.json).

## Architecture and counting rule

![Six stages from the prepared frame through upstream inference/tracking, project adaptation/counting, saved logs and replay or offline UI; optional masks bypass the counter.](visuals/architecture.svg)

[PNG fallback](visuals/architecture.png). The project does not recreate the upstream
detector/tracker. Mask polygons are stored for inspection/UI and are not counting anchors.

![Four schematic finite-gate examples: accepted directed crossing, rejected extension crossing, rejected line contact, and rejected reverse flow.](visuals/counting_rule.svg)

[PNG fallback](visuals/counting_rule.png). These are illustrative coordinates with one
configured IN direction, not a new camera rule. All four outcomes were checked against
the unchanged counter. [Schematic outcomes](visuals/counting_rule_checks.json).

## Source-linked results

![Reference and detection predictions by clip/direction: TEST01 4/4 for all methods; TEST02 reference 23/17 versus predictions 23/16; TEST03 reference 45/46 versus ByteTrack 45/40 and BoT-SORT 44/41.](visuals/count_by_clip.svg)

[PNG](visuals/count_by_clip.png) · [CSV](visuals/data/T01_Count_By_Clip.csv).
Detection only, R1 after repeat equality checks, confirmed reference 139. Total count
agreement is not event-level or class accuracy. The same counts are available as
readable tables in [evaluation](evaluation.md).

![On the two matched clips, detection/ByteTrack WAPE is 6.06% with reference 99 or 7.00% with K3 reference 100; segmentation/ByteTrack is 13.13% or 14.00%, using another checkpoint and the same box-center counter.](visuals/matched_segmentation.svg)

[PNG](visuals/matched_segmentation.png) · [CSV](visuals/data/T03_Matched_Segmentation.csv).
Only TEST01/03 with ByteTrack are plotted. The two scenarios retain unresolved K3.
Different checkpoints prevent isolating the effect of masks alone.

![Three FPS panels compare pipeline, I/O loop and H264 delivery for eight conditions, with sample-SD error bars from three repeats in one T4 session.](visuals/runtime_boundaries.svg)

[PNG](visuals/runtime_boundaries.png) · [CSV](visuals/data/T04_Runtime.csv).
01/02/03 identify TEST clips; det/seg the task; Byte/BoT the tracker. Bars show run-level
FPS means, and whiskers show sample SD, not confidence intervals over scenes. The
source resolutions and actual tensors differ. See [timer definitions](evaluation.md#timing).

## An illustrative night failure mechanism

![Detection ID 8 is observed crossing the IN gate at frame 44; segmentation ID 28 is first observed at frame 49 beyond that gate. The two cropped views use different source times and are not independent identity ground truth.](visuals/night_failure_n05.png)

[Read the N05 case](night_case.md). This is a qualitative late-initialization example,
not a complete false-negative inventory or an automatic cross-model identity label.

## Recreate the visuals

Install the optional plotting/render dependencies and prepare the exact three TEST
videos and two saved mask logs using [the asset guide](assets.md). No weights are needed.

```sh
python -m pip install ".[render,analysis]"
python scripts/manage_assets.py verify --group render --root assets/local
python scripts/manage_assets.py verify --group masks --root assets/local
python scripts/build_visuals.py --assets-root assets/local --output-root regenerated_visuals --include-demo
```

Use a new output directory. Omit `--include-demo` to skip video encoding; pass `--ffmpeg`
if the executable is not on PATH. This calls the same package renderer/counter and draws
figures from the bundled CSVs. Font/encoder/library differences can affect pixels or
encoded bytes; unchanged saved events and data remain the scientific checks.

The SVGs provide scalable text; Markdown tables and CSVs provide data alternatives.
Mobile scene cards prioritize readable headings/counters. Small details in full UI
screenshots or dense runtime plots may need zoom; the alt text and evaluation tables
remain available. This review is not a full screen-reader/WCAG certification. Sources
and manual checks are recorded in the GH.04 validation package.
