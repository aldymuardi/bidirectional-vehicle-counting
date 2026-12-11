# Third-party notices and source references

The application combines existing open-source components with project counting,
execution control, replay, analysis and presentation. The upstream model/tracker
algorithms remain their creators' work. Project development used assistant support.
This source package does not vendor a complete third-party Python library, checkpoint,
font or FFmpeg executable.

## Ultralytics and integrated trackers

The research uses Ultralytics **8.4.227**, pinned to commit
[`f0974362ffa732a7e4fe705a4e5f82cc95887157`](https://github.com/ultralytics/ultralytics/tree/f0974362ffa732a7e4fe705a4e5f82cc95887157).
The preserved upstream license is [Ultralytics-AGPL-3.0.txt](licenses/Ultralytics-AGPL-3.0.txt).
The original installed-source hashes and package locks are retained in the
[frozen protocol](research/frozen_runtime/bidirectional_protocol.json). The official
[Ultralytics license page](https://www.ultralytics.com/license) describes its open-source
AGPL route; no enterprise/proprietary license is supplied or claimed by this project.

YOLO26 checkpoint architectures, ByteTrack, BoT-SORT, Results and Masks are existing
upstream components. The project uses the implementations integrated in that pinned
Ultralytics version; it does not present the project counter as upstream ObjectCounter
or rebrand the original tracker repositories as project code.

Relevant scholarly sources:

- Yifu Zhang, Peize Sun, Yi Jiang, Dongdong Yu, Fucheng Weng, Zehuan Yuan, Ping Luo,
  Wenyu Liu and Xinggang Wang. *ByteTrack: Multi-object Tracking by Associating Every
  Detection Box*. ECCV 2022, pp. 1–21.
  [Publisher record](https://doi.org/10.1007/978-3-031-20047-2_1).
- Nir Aharon, Roy Orfaig and Ben-Zion Bobrovsky. *BoT-SORT: Robust Associations
  Multi-Pedestrian Tracking*. arXiv:2206.14651, 2022.
  [Primary preprint](https://arxiv.org/abs/2206.14651).

The upstream papers' benchmark metrics are not measurements made by this course project.
Project-specific results are the limited counting/timing comparisons in the documentation.

## Dependencies installed separately

The base replay uses Python's standard library. Rendering optionally uses NumPy,
OpenCV and Pillow; analytical figures additionally use Matplotlib. New frozen inference
also uses Torch/Ultralytics and the separate research dependency lock. The following
metadata describes the actually inspected distributions, rather than replacing their
complete notices or relicensing them:

| Distribution / inspected version | Distribution license metadata | Where used |
|---|---|---|
| NumPy 2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | Optional numerical/render support |
| opencv-python 4.14.0.94 | Apache 2.0 (package metadata; consult bundled component notices) | Video/image I/O and drawing |
| Pillow 11.3.0 | MIT-CMU | Optional UI text/image composition |
| Matplotlib 3.10.0 | Matplotlib license agreement; complete terms in its distribution | Optional scientific plots |
| Torch 2.14.1 | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND MIT | Archived inference environment; exact CUDA build recorded separately |
| Ultralytics 8.4.227 | AGPL-3.0 as declared upstream | Archived detector/tracker implementation |

Installed wheels and their embedded components can contain additional notices. Keep
those supplied by each distribution when installing or redistributing that distribution.
This source candidate omits the dependency wheels/binaries. Its software license does
not replace NumPy/OpenCV/Pillow/Matplotlib/Torch or bundled-component terms.

The frozen Linux/CUDA lock is research evidence, not the dependency list for replay or
offline rendering. The test environments and limits are in
[the support matrix](docs/support_matrix.md).

## Recording, font and tool boundaries

Recording creators and source/adaptation licenses are listed in
[MEDIA_ATTRIBUTION.md](MEDIA_ATTRIBUTION.md). HARRAS-derived imagery and the mixed demo
retain CC BY-SA 3.0; Gothenburg/night-derived images retain the stated CC BY 3.0 terms.
Source credits and modification notices travel with the selected derivatives.

No Windows or other font files are copied into this source package. Font selection
uses separately available files or Pillow's installed fallback. FFmpeg is an explicitly
selected external tool; no FFmpeg executable or claim about every possible build's
configuration is included. Photographic/recording terms remain separate from software
and tool/font terms.

## Project provenance

The [source-to-public map](provenance/source_to_public_map.csv) identifies fourteen
original project Python files and their packaging adaptations. Historical stage hashes
remain unchanged; the release's current Python hashes are recorded separately in
[release_code_hashes.json](provenance/release_code_hashes.json). The counter and frozen
research source remain byte-identical. The release-version string is a packaging change.
