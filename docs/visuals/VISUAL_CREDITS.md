# Visual credits and adaptation notices

The original visual assets were published with v1.0.0rc1. The README GIF and overview
figures are subsequent main-branch presentation updates. Photographic views are re-rendered from exact prepared clips and archived R1 observations from
execution `20261210_153541_178be1`. Processing/overlays and authored diagrams/plots:
Aldy Muardi project, developed with assistant support. Software terms are separate.

Changes to photographic material: clip extraction, 30 FPS conversion, audio removal,
H264 encoding, bounding boxes, optional polygons, finite-gate overlays, count panels,
English UI, source-region crops, resizing and scene montage as applicable. No generative
image editing or invented detector output is used. The MP4 joins three four-second excerpts at source playback rate. The README GIF
samples every third master frame, resizes to 960×540, reduces the palette and uses
lossy GIF optimization. It retains 12 seconds and has no audio, slow motion or added
inference. Its 10 animation FPS is not model throughput; a source UI label showing
30 FPS describes original-video playback. Full-quality MP4 and still alternatives remain available.

## HARRAS

Creator: J.-H. Janßen. Source: [File:Sendling Albert Rosshaupter Strasse Harras 01.webmhd.webm](https://commons.wikimedia.org/wiki/File:Sendling_Albert_Rosshaupter_Strasse_Harras_01.webmhd.webm). Original recording license: [CC-BY-SA-3.0](https://creativecommons.org/licenses/by-sa/3.0/).

Files: `test01_saved_ui.png`, `test01_scene_card.png`, `readme_hero.png`, `demo_preview.mp4`, `readme_demo.gif`.

HARRAS image adaptations retain CC BY-SA 3.0. The mixed demo is distributed as an adaptation under CC BY-SA 3.0, with all three component credits retained.

## GOTHENBURG

Creator: Tomasz Sienicki (tsca). © 2009 Tomasz Sienicki. Source: [File:Changing lanes in Gothenburg ubt.ogv](https://commons.wikimedia.org/wiki/File:Changing_lanes_in_Gothenburg_ubt.ogv). Original recording license: [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/).

Files: `test02_saved_ui.png`, `test02_scene_card.png`, `demo_preview.mp4`, `readme_demo.gif`.

Retain the creator/copyright credit, source and license link, and identify project modifications. The mixed demo also retains the HARRAS ShareAlike adaptation terms.

## NIGHT

Creator: Editor. Source: [File:Cars driving at night.webm](https://commons.wikimedia.org/wiki/File:Cars_driving_at_night.webm). Original recording license: [CC-BY-3.0](https://creativecommons.org/licenses/by/3.0/).

Files: `test03_saved_ui.png`, `test03_scene_card.png`, `demo_preview.mp4`, `readme_demo.gif`, `night_failure_n05.png`.

Retain the creator/copyright credit, source and license link, and identify project modifications. The mixed demo also retains the HARRAS ShareAlike adaptation terms.

## Project-authored diagrams and charts

Architecture, counting-rule and result figures are newly drawn from project code and
the linked verified tables. CSV source bytes, plotting code, numerical transformations
and file hashes are retained. Their project-owned software/figure rights use AGPL-3.0-only under LICENSE, NOTICE
and DATA_NOTICE.md; recording terms remain separate. No exclusive rights over bare
facts or unprotectable model output are asserted. Figures do not claim
independent vehicle, track or pixel annotation. Fonts are selected from installed packages;
font files and FFmpeg executables are not redistributed.

See [the machine-readable asset registry](asset_registry.json) for captions, alt text,
source links and hashes. Keep this notice with copied photographic assets or the demo.

## README overview figures

`readme_counting_overview.png/.svg` and `readme_runtime_overview.png/.svg` use only
the detection + ByteTrack rows from T01_Count_By_Clip.csv and T04_Runtime.csv.
Source rows and totals are recorded in `readme_results_data.json`. The portable
plotting source is `scripts/build_readme_overviews.py`. Segmentation/tracker comparisons
remain in the full gallery. `readme_demo_recipe.json` records GIF encoding and source
frame/counter correspondence. All three recording credits above apply to the GIF,
which retains CC BY-SA 3.0 adaptation terms.

## Soft analytics overview style

The current README uses `readme_counting_overview_v2.png/.svg` and
`readme_runtime_overview_v2.png/.svg`: rounded white panels, soft teal/blue/lavender/sand
fills, dark text and summary cards. The counting values, reference uncertainty,
FPS means and sample-SD error bars are unchanged. Version-one figures are retained
for traceability. The same `scripts/build_readme_overviews.py` now rebuilds the
current version-two styling from the unchanged CSV rows.
