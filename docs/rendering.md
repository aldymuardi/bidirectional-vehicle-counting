# Offline rendering tutorial

This route makes the saved results inspectable in the light UI, using consistent
vehicle-class colors and active IN/OUT gates. It consumes archived tracks/events,
the exact prepared source clip and, optionally, its saved segmentation polygons.
It does not call a model or measure inference speed.

## Requirements

Install rendering support in the same environment as the base package:

```sh
python -m pip install ".[render]"
python -m vehicle_counting render --help
```

NumPy, OpenCV and Pillow are needed for PNG/JPEG as well as MP4. FFmpeg with an H.264
encoder is additionally needed for MP4. The project does not redistribute FFmpeg or
font binaries. For the verified Windows Python 3.13 combination, use the known-version
list rather than treating every later dependency version as tested:

```sh
python -m pip install -r requirements/render-tested-windows.txt
python -m pip install --no-deps .
```

GH.05 used independently hash-verified wheel archives for these versions after its
unrestricted network installation timed out. The pinned command still needs network
access or an approved local wheel source; it does not bypass an unavailable index. The versions used in the existing Windows check are recorded in
[render-tested-windows.txt](../requirements/render-tested-windows.txt). Declared minimum
versions are requirements, not a test matrix covering every combination.

Prepare the video assets using [the asset guide](assets.md). Source checksums, dimensions,
30 FPS rate and 900-frame length are verified. A clip downloaded from the original
recording page will have a different hash from the prepared input and will be rejected.

## A single saved frame

```sh
python -m vehicle_counting render --clip TEST03 --source assets/local/inputs/TEST03.mp4 --frame 360 --output outputs/night.png
```

Frame indices are zero-based. At frame 360 in the saved detection/ByteTrack run, the
displayed source-prefix count is 15 IN / 12 OUT. The output is a 1920×1080 image plus
`outputs/night.png.json`. Choose a new name when rerunning; the renderer refuses to
replace an existing output or sidecar.

For other scenes:

```sh
python -m vehicle_counting render --clip TEST01 --source assets/local/inputs/TEST01.mp4 --frame 899 --output outputs/city.png
python -m vehicle_counting render --clip TEST02 --source assets/local/inputs/TEST02.mp4 --frame 899 --output outputs/day.png
```

Those end-frame saved predictions are respectively 4/4 and 23/16 IN/OUT. The 640×480
TEST02 source is fitted into the presentation view; that does not increase its native
detail or change its counting coordinates.

## A short MP4 excerpt

```sh
python -m vehicle_counting render --clip TEST03 --source assets/local/inputs/TEST03.mp4 --start-frame 350 --end-frame 365 --output outputs/night_excerpt.mp4
```

The end frame is inclusive, so this example writes 16 frames at 30 FPS. If FFmpeg is not
on PATH, pass `--ffmpeg /path/to/ffmpeg`, or set `VEHICLE_COUNTING_FFMPEG`. On Windows,
use a quoted executable path when it contains spaces. MP4 encoding uses `libx264` and
the renderer's presentation settings; these settings are separate from the original
research runner's timed output encoding.

The renderer advances its state from source frame zero. Consequently an excerpt starts
with the accumulated source-prefix count rather than an artificially reset zero. Its
timeline also retains source time. Omitting the range explicitly requests the full
saved condition and can take longer; it still performs no inference.

## Compare detection and segmentation

Import the mask logs and verify them first:

```sh
python scripts/manage_assets.py import-zip --archive GH03_Segmentation_Mask_Logs.zip --group masks --root assets/local
python scripts/manage_assets.py verify --group masks --root assets/local
python -m vehicle_counting render --clip TEST03 --task segment --source assets/local/inputs/TEST03.mp4 --mask-log assets/local/masks/TEST03_mask_geometry.jsonl.gz --frame 53 --output outputs/night_mask.png
python -m vehicle_counting render --clip TEST03 --compare --source assets/local/inputs/TEST03.mp4 --mask-log assets/local/masks/TEST03_mask_geometry.jsonl.gz --frame 53 --output outputs/night_pair.png
```

`--compare` selects the saved ByteTrack detection/segmentation pair. Leave `--task` and
`--tracker` at their defaults when using it. Only TEST01 and TEST03 have the matching
segmentation records. The example at frame 53 shows detection 3/0 and segmentation
2/2 IN/OUT from their own saved event prefixes. These differences reflect different
model outputs; the overlay does not apply mask-based counting.

The exact mask log must match its run. Polygons are model observations in source pixels,
rounded during export. No pixel annotation is supplied, so an attractive mask edge
cannot be used as a numerical segmentation-accuracy claim.

## Fonts, colors and output audit

Use `--font-regular` and `--font-bold` to select licensed font files available on your
machine. Defaults try DejaVu and then Pillow's bundled font. Font fallback may change
text metrics; reproducing the exact pixels of an older encoded UI additionally needs
that UI's font/layout. No Windows font files are included.

The [class palette](../src/vehicle_counting/resources/configs/class_palette.json) is shared
across videos. Changing it changes presentation, not the saved events. The sidecar records
the run IDs, output hash, original source-frame interval, saved-source hashes and displayed
count state. `new_inference` and `benchmark_measurement` are false. Keep this JSON with
the media when reviewing an excerpt, and include [source credits](../MEDIA_ATTRIBUTION.md)
when sharing an adapted view.
