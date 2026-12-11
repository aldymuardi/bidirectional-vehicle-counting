# Environment support and observed checks

Python >=3.10 is the declared package minimum, not a claim that every compatible
version or platform has been tested. Historical checks and current hosted CI have
different evidence locations.

| Route / environment | Evidence | Status / limit |
|---|---|---|
| Base replay, Windows Python 3.12.16 | GH.05 and GH.06 fresh installations: 8 conditions, 7,200 saved rows, 15 regressions | Observed locally; no optional libraries/GPU. |
| Base replay, Windows Python 3.13.0 | GH.05 clean installation: same replay/regression scope | Observed locally; all GH.06 Python sources are unchanged in this release. |
| Saved-result rendering, Windows Python 3.13.0 | GH.05 fresh NumPy 2.4.6 / OpenCV 4.14.0.94 / Pillow 11.3.0 environment; six cases and decoded MP4 | Observed locally; no Torch/Ultralytics there; renderer unchanged. |
| Hosted base CPU matrix: Ubuntu 24.04 / Windows 2025, Python 3.12 / 3.13 | [Per-commit workflow runs](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml) | Four configured jobs; actual run conclusions are linked, not inferred from configuration. No model/render/GPU job. |
| Quick-start notebook cells, local Windows Python | GH.06 ran all 11 replay-mode cells against the verified ZIP and fresh-installed wheel | Local execution only; notebook installation disabled for that wheel-based check. |
| Historical research: Linux/CUDA, Tesla T4, Ultralytics 8.4.227, Torch 2.14.1+cu130, FP32 | Three CAL01 checks plus the authoritative 24 TEST runs | Archived GPU execution; not a fresh publication-stage restoration. |
| Python 3.10 / 3.11, macOS, non-CI Linux render setup | No completed execution recorded | Untested; Linux base CI does not establish Linux rendering/GPU support. |
| Fresh hosted Colab / new GPU experiment | Notebook and strict research route provided | Not established by local notebook execution or CPU CI. |
| Public source/assets | [Canonical pre-release](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1) and external publication receipts | Public downloads are checked separately from authenticated internal Drive delivery. |
| Arbitrary-video live inference | No general arbitrary-video inference command in the prepared CLI | A different input/gate configuration needs a separately defined experiment. |

The base package has no runtime dependencies. Optional `render` adds NumPy/OpenCV/Pillow;
`analysis` adds NumPy/Matplotlib. Open ranges are convenience declarations, not exhaustive
compatibility promises. Frozen research requirements belong to a separate route.

GH.05's first unrestricted render installation timed out. A different fresh environment
then passed using three cached wheels verified against official PyPI hashes. Both
observations remain recorded. FFmpeg is external; no binary or system font is copied.
On Windows, extract into a short directory to preserve long frozen resource paths.
