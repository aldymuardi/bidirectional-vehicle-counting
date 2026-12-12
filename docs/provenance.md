# Code provenance and third-party references

The project analyzes and runs existing open-source perception/tracking components, then
adds counting, execution control, evidence checks and presentation. The upstream detector
and tracker algorithms are not claimed as project inventions. Development used assistant
support.

## Upstream boundary

The archived installed package is Ultralytics 8.4.227, pinned to commit
`f0974362ffa732a7e4fe705a4e5f82cc95887157`. GH.01 compared 25 source/config/license files
against that pinned source and recorded exact byte matches. The original research
protocol separately records its installed-source digests.

Relevant pinned sources include:

- [YOLO26 model configuration](https://github.com/ultralytics/ultralytics/blob/f0974362ffa732a7e4fe705a4e5f82cc95887157/ultralytics/cfg/models/26/yolo26.yaml)
- [ByteTrack implementation](https://github.com/ultralytics/ultralytics/blob/f0974362ffa732a7e4fe705a4e5f82cc95887157/ultralytics/trackers/byte_tracker.py)
- [BoT-SORT implementation](https://github.com/ultralytics/ultralytics/blob/f0974362ffa732a7e4fe705a4e5f82cc95887157/ultralytics/trackers/bot_sort.py)
- [Tracking integration](https://github.com/ultralytics/ultralytics/blob/f0974362ffa732a7e4fe705a4e5f82cc95887157/ultralytics/trackers/track.py)
- [Results and Masks interfaces](https://github.com/ultralytics/ultralytics/blob/f0974362ffa732a7e4fe705a4e5f82cc95887157/ultralytics/engine/results.py)

The [current official tracking documentation](https://docs.ultralytics.com/modes/track/)
is useful for API background, but can change beyond the pinned version. For this
experiment, the frozen code, configuration and source hashes take precedence.
ByteTrack and BoT-SORT remain their original authors' work as integrated upstream.

## Project boundary

Fourteen project Python sources from the final handoff are mapped to their prepared
targets in [source_to_public_map.csv](../provenance/source_to_public_map.csv). The frozen
counter is byte-identical. The adapter changes only its package-relative import.
The renderer and replay were adapted for explicit inputs/package resources. Original
runtime/config files remain under [research/frozen_runtime](../research/frozen_runtime).

GH.02 added CLI/path/font/research wrappers; GH.03 adds explanatory documents, notebook
orchestration, an asset manifest and a retrieval script. The notebook calls installed
modules and does not contain a second counter or model implementation.
[gh02_code_hashes.json](../provenance/gh02_code_hashes.json) records the historical 26-file
GH.02 Python baseline. The current [release baseline](../provenance/release_code_hashes.json)
includes 30 Python sources. GH.06 changes only the package version constant among those
sources; the counter, adapter, replay and renderer remain byte-identical to GH.05. The GH.03 preparation report separately records new/documentation
files and its verification results.

Prepared replay summaries omit unnecessary original machine/session metadata while
preserving the fields needed to verify results. That transformation is recorded in
[public_data_preparation.json](../provenance/public_data_preparation.json). Source/output
hashes support traceability; they do not independently validate scene annotation.

## License and media status

The preserved upstream [AGPL-3.0 text](../licenses/Ultralytics-AGPL-3.0.txt) is included
with its upstream notice. Official model terms are linked from the
[asset manifest](../assets/manifest.json). The integrated software candidate is
[AGPL-3.0-only](../LICENSE), with [scope](../NOTICE), [third-party notices](../THIRD_PARTY_NOTICES.md)
and [data terms](../DATA_NOTICE.md). No alternate upstream license is claimed.

Original video licenses and credits are documented separately in
[MEDIA_ATTRIBUTION.md](../MEDIA_ATTRIBUTION.md). In particular, adaptations of Harras
material retain CC BY-SA 3.0 terms. No model weights, original/full prepared input video, standalone mask logs, Windows
fonts, FFmpeg executables or virtual environment are included in the source ZIP. Selected
derived views and a 12-second credited demo are now included; see [visual credits](visuals/VISUAL_CREDITS.md).

## Practical reading order

Begin with [the architecture](architecture.md), then inspect the
[counter/adapter walkthrough](code_walkthrough.md) and run [replay](replay.md).
Use [evaluation](evaluation.md) for what the archived experiment supports and
[research reproduction](research_reproduction.md) for the stricter new-execution route.
This keeps source understanding, numerical consistency and actual model execution
as three explicit parts of the analysis.

## Post-release README presentation update

The main branch adds `scripts/build_readme_overviews.py`, a plot-only helper. All 30
Python files in v1.0.0rc1 remain byte-identical. The current hash manifest includes
the added helper; archived release payloads and source identity remain unchanged.
