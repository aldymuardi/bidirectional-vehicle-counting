# Troubleshooting

| Symptom | Cause or next check |
|---|---|
| Deeply nested ZIP extraction fails on Windows | Use a shorter destination directory. Archived run-ID/resource paths are long; retain their names and exact bytes rather than renaming frozen inputs. |
| Colab cannot import a `.py` file as a notebook | Upload `vehicle_counting_quickstart.ipynb` as the notebook. Supply the separate source ZIP in its setup cell. |
| Setup shows a file-selection widget | It is intentionally waiting for the source ZIP. Choose the supplied source package; this is not a model download or GPU job. |
| `No module named vehicle_counting` | Install from the extracted directory containing `pyproject.toml` using the same Python executable as the current environment. |
| `vehicle-counting` executable is unavailable | Activate the intended environment or use `python -m vehicle_counting`. |
| Optional dependency unavailable | Replay needs none; rendering needs the render extras. Historical plots require analysis extras and their full evidence layout. |
| Replay checksum mismatch | Restore the original supplied data/counter. Do not rewrite a hash to make modified results look archived. |
| TEST02 segmentation or segmentation/BoT-SORT rejected | Those conditions were not executed. Use one of the eight recorded combinations. |
| Asset verification reports `missing` | Import the appropriate approved runtime/mask ZIP into the same asset root passed to `verify`. |
| Asset import reports `not_in_archive` | That selected asset is not in this ZIP. Import its companion archive, then verify the required group. |
| Asset import refuses a destination | A different existing file will not be replaced. Inspect it or select a new asset root. |
| Video or mask hash differs | Original, re-encoded, shortened or wrong-run inputs are not the exact prepared assets. Retrieve the approved archived version. |
| Output/sidecar already exists | Choose a new output filename or output directory. The renderer does not overwrite prior evidence. |
| FFmpeg cannot be found | Put the executable on PATH, set `VEHICLE_COUNTING_FFMPEG`, or use `--ffmpeg` with its full path. A still image does not require FFmpeg. |
| Text spacing differs on another machine | Font fallback changes metrics. Select suitable regular/bold font paths; exact historical pixel audits need their original settings. |
| Colab does not provide a T4 | CPU is sufficient for replay/render. The frozen research inference route requires its T4/environment conditions; another GPU is a separate execution. |
| Frozen runner rejects packages/source | Check the complete research virtual environment and installed source hashes. Keep this CLI/notebook installation outside that frozen environment. |
| `research-tool` cannot find inputs | It needs the full historical evidence working-copy hierarchy, not only the compact replay resources. |
| Excerpt starts with nonzero counts | The renderer intentionally includes events from the earlier source prefix. Inspect the JSON sidecar for the original frame interval. |
| MP4 plays smoothly but processing is slow | Playback FPS and inference/loop/delivery FPS are different quantities. See the timer definitions in the evaluation guide. |

Keep commands and errors with a new evidence folder when investigating a reproduction.
Do not mix failed/restarted new outputs with the authoritative archived session. The
[replay](replay.md), [assets](assets.md), [rendering](rendering.md) and
[research](research_reproduction.md) guides describe the inputs for each route.
