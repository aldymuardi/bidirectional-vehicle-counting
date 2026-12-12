# Colab notebook guide

Use [vehicle_counting_quickstart.ipynb](../notebooks/vehicle_counting_quickstart.ipynb).
Its default path runs the same package modules as the command-line guides. CPU is
enough for replay and saved-result rendering; no model inference is launched here.

## Files to have ready

Download the standalone notebook and `GH07_Source_1.0.0rc1.zip` from the
[GitHub pre-release](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1). The notebook is an `.ipynb`; the source ZIP contains the
`.py` modules, configuration, replay data and documentation. Import the notebook into
Colab first, rather than trying to import a `.py` as a notebook.

The source ZIP is sufficient for the default cells. Optional rendering additionally
needs exact prepared videos, and optional segmentation needs the saved polygon logs,
all supplied in `GH06_Render_Assets_1.0.0rc1.zip`. No weights are required for these
saved-result operations. See [the asset guide](assets.md) for the public bundle, exact bytes and credits.

## Default replay workflow

1. In Colab, choose **File → Upload notebook** and select the `.ipynb`.
2. Read the configuration cell. Keep render/comparison/video switches false for the
   first run. Leave Drive mounting off unless you want to use files in your Drive.
3. Run setup. With no source path entered, its upload widget asks for one source ZIP.
   Select `GH07_Source_1.0.0rc1.zip`; wait for upload to finish. While it is
   waiting for your selection, the cell is intentionally waiting for input.
4. Source extraction verifies the current source-package Python hashes (30 in the tag, 31 in the updated main branch). Installation
   uses the notebook's current Python. The base package has no runtime dependencies.
5. Continue through replay and regression cells. Expect eight conditions, 7,200 frame
   rows, 15 regression tests and a list of 27 frozen conditions. Listing is not execution.
6. The remaining render cells print that they are skipped. The export creates a small
   evidence ZIP. Enable `DOWNLOAD_EVIDENCE` to ask Colab to download it, or retrieve it
   from the printed notebook work directory.

An existing source directory or ZIP path can be entered instead of using the upload
widget. If the configuration cell is rerun, it creates a new temporary work directory;
rerun the following setup cells too. This keeps output names new instead of overwriting
an earlier evidence set.

## Optional Drive and rendering

Set `USE_GOOGLE_DRIVE=True` only if using mounted Drive files. Mounting requires the
normal account interaction in your own Colab session. Enter your paths in the provided
configuration fields; there are no personal directories embedded in the notebook.

For rendering, choose an existing `ASSET_DIRECTORY`, or provide `RUNTIME_ARCHIVE` and
`MASK_ARCHIVE` paths. The same combined render-bundle path may be used for both archive fields. The helper imports only known assets with matching sizes/hashes.
Enable `RUN_OPTIONAL_RENDER=True`. The default TEST03/frame 360 preview should display
15 IN / 12 OUT from the saved source prefix. Missing rendering dependencies are installed
through the project's render extra only when that optional route is requested.

Set `RUN_SEGMENTATION_COMPARISON=True` to add the saved pair at frame 53 for TEST01/03.
Set `RUN_VIDEO_EXCERPT=True` for a 16-frame detection excerpt at frames 350–365. The
video requires FFmpeg; pass `FFMPEG_EXECUTABLE` when it is not available on PATH.
Changing these switches does not start model inference or the 24-run experiment.

Keep the generated JSON sidecars and source credits with rendered media. The exported
evidence includes them, along with replay/environment/regression results; it excludes
weights, source footage and virtual environments. It is a new notebook-inspection
record, rather than a replacement for the archived authoritative experiment.

## What this notebook does not establish

Local execution checks of notebook cells are recorded in the GH.03 validation artifact.
They are not a claim that this notebook has already completed on a fresh hosted Colab
VM or restored the historical T4 environment. Live hosted validation and broader platform
checks remain later work. Replay success is not a new detector benchmark or independent
vehicle annotation.

The [official Colab FAQ](https://research.google.com/colaboratory/faq.html) explains notebook
upload, sharing and resource limits. Hosted resources, including GPU availability,
are variable. Sharing a notebook does not automatically share the VM's installed
packages or files, which is why setup and asset inputs are explicit here. Keep useful
evidence outside an ephemeral runtime before ending that session.

New model execution belongs to [the frozen research route](research_reproduction.md),
with its own environment and new output identity. There is deliberately no batch-launch
cell in this quick-start notebook.
