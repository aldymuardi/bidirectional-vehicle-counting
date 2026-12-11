# Environment support and observed checks

This table separates observed runs from metadata promises. Python >=3.10 is the declared
syntax/package minimum. It does not mean every compatible version or operating system
has been exercised. No compatibility badge should imply a hosted CI pass before one exists.

| Route / environment | Evidence | Status / limit |
|---|---|---|
| Base replay, Windows, Python 3.12.16 | GH.05 clean ZIP extraction, isolated installation; 8 conditions / 7,200 rows and 15 counter tests | Observed locally; no optional libraries or GPU required. GH.06 repeats current-version package and notebook checks. |
| Base replay, Windows, Python 3.13.0 | GH.05 separate clean installation; same 8 replay conditions and 15 tests | Observed locally for the preceding source; GH.06 changes release metadata/version only. |
| Saved-result rendering, Windows, Python 3.13.0 | GH.05 fresh render-only environment: NumPy 2.4.6, OpenCV 4.14.0.94, Pillow 11.3.0; six cases including decoded MP4 | Observed locally; no Torch or Ultralytics in that render environment. Rendering code unchanged in GH.06. |
| Quick-start notebook cells, local Windows Python | GH.03/GH.05 cell execution; GH.06 executes the current notebook's 11 default cells against the release candidate | Local execution of actual cells; not a hosted Colab session. |
| Hosted CPU CI: Ubuntu 24.04 / Windows 2025, Python 3.12 / 3.13 | Workflow YAML and pinned official action definitions inspected in GH.05 | Four planned jobs; not yet run on GitHub. |
| Historical research execution: Linux/CUDA, Tesla T4, Ultralytics 8.4.227, Torch 2.14.1+cu130, FP32 | Authoritative archived session: three CAL01 checks and 24 TEST runs | Archived execution evidence; no fresh GPU restoration in GH.03–GH.06. |
| New arbitrary-video inference | No general arbitrary-video inference command in the prepared CLI | Outside the current interface; a new source/gate setting needs a new experiment. |
| Python 3.10 / 3.11, macOS, fresh Linux installation | No completed local execution recorded | Untested, despite declared Python compatibility. |
| Fresh hosted Colab setup / GPU availability | Notebook provided; no hosted current-candidate run recorded | Untested; resource availability and platform packages can change. |
| Public assets / anonymous release downloads | Internal Drive delivery read back through the connected account | Public/anonymous access still requires GH.07 verification. |

## Installation boundaries

The base package has zero runtime dependencies. The optional `render` extra adds
NumPy/OpenCV/Pillow; `analysis` adds NumPy/Matplotlib. Their open version ranges are
convenience declarations, not an exhaustive compatibility guarantee. The frozen research
requirements belong to a different route and must not be treated as the base install.

GH.05's first unconstrained online render-dependency installation timed out. A separate
fresh installation from three cached wheels whose hashes matched official PyPI metadata
then passed `pip check` and the six render checks. Both observations are retained; the
timeout is not counted as a passing network install.

On Windows, extract into a short folder. Frozen run-ID paths are intentionally retained
and can exceed path limits when nested beneath a long directory. FFmpeg is external and
needed only for MP4 rendering; no executable or system font is redistributed. A compatible
installed font or fallback is used. The reviewed FFmpeg output is presentation evidence,
not an inference-speed measurement.

See [verification](verification.md), [release candidate](release_candidate.md),
[research reproduction](research_reproduction.md), and [troubleshooting](troubleshooting.md).
