# Exact assets and retrieval

The base replay already includes its data. Rendering and new research execution need
additional exact assets. [assets/manifest.json](../assets/manifest.json) records eight
external files with logical destination, byte size, SHA-256, role, source and license
status. It also records the 28 packaged replay inputs. No expiring signed links or
machine-specific source paths are used.

## Which files are needed?

| Group | Files | Route |
|---|---|---|
| `render` | inputs/TEST01.mp4, TEST02.mp4, TEST03.mp4 | Offline saved-result rendering |
| `masks` / `comparison` | masks/TEST01_mask_geometry.jsonl.gz and TEST03_mask_geometry.jsonl.gz | Saved segmentation overlays/pairs |
| `calibration` | inputs/CAL01.mp4 | Frozen calibration condition |
| `models` | models/yolo26n.pt and models/yolo26n-seg.pt | New frozen inference, not replay/render |
| `research` | Four videos plus two checkpoints | Frozen runtime restoration |

`all` selects all eight files. A chosen render only needs its selected video; the
`render` group verifies the complete three-scene video set. Likewise, `masks` verifies
both saved logs, while `--asset TEST03_masks` verifies only the night log.

## Current delivery status

This preparation candidate has no public GitHub release URLs. The approved historical
runtime ZIP and the new `GH03_Segmentation_Mask_Logs.zip` are supplied through the
project's internal review delivery. The accompanying internal retrieval note contains
their actual Drive links, sizes and checksums. Access follows those files' existing
sharing settings; anonymous access has not been established by this stage.

There is no working public-download badge or invented release URL. The manifest leaves
project download URLs empty until a real release is published and checked. Original
recording pages and official weight URLs are canonical third-party sources, not a claim
that prepared project files are already publicly hosted.

## Combined render-asset candidate

The internal GH.06 delivery also supplies `GH06_Render_Assets_1.0.0rc1.zip`: the exact
three TEST videos and two saved R1 mask logs, credits and SHA-256 manifest. The same
helper can import both registered groups without extracting executable code:

```sh
python scripts/manage_assets.py import-zip --archive GH06_Render_Assets_1.0.0rc1.zip --group render --root assets/local
python scripts/manage_assets.py import-zip --archive GH06_Render_Assets_1.0.0rc1.zip --group masks --root assets/local
python scripts/manage_assets.py verify --group comparison --root assets/local
```

This combined archive has no CAL01 clip or model weights. Its videos retain individual
CC BY-SA 3.0 / CC BY 3.0 terms; generated observations retain their data notice. It is
not a substitute for the complete frozen GPU research inputs.

## Import exact prepared inputs

Download the approved historical runtime ZIP using the supplied internal link. Keep its
filename or adapt the command to your saved name. From the source root:

```sh
python scripts/manage_assets.py list
python scripts/manage_assets.py import-zip --archive COV04_Bidirectional_24_Run_Runtime_V1.zip --group render --root assets/local
python scripts/manage_assets.py verify --group render --root assets/local
```

The helper imports only registered matching members. It checks the expected size and
SHA-256 before committing each file; it does not extract or execute other code in the
runtime ZIP. It refuses ambiguous matching members and different existing destinations.
Correct existing files are reported as `already_verified`, making a repeated import
safe to resume. If a selected file is not present, import reports `not_in_archive`;
run `verify` afterwards to confirm that your required set is complete.

For saved masks:

```sh
python scripts/manage_assets.py import-zip --archive GH03_Segmentation_Mask_Logs.zip --group masks --root assets/local
python scripts/manage_assets.py verify --group masks --root assets/local
```

For a restored research runtime, copy the supplied `research/frozen_runtime` directory
to a separate working location and use that location as `--root` with group `research`.
Its `inputs/` and `models/` paths then align with the original runner. See the
[research guide](research_reproduction.md). Asset verification does not validate CUDA,
installed source hashes or the hardware environment.

## Official model retrieval

Weights are not needed for either replay or offline rendering. If restoring a research
runtime, the helper can explicitly retrieve the registered official release bytes:

```sh
python scripts/manage_assets.py download --asset yolo26n.pt --asset yolo26n-seg.pt --root assets/local
python scripts/manage_assets.py verify --group models --root assets/local
```

The manifest records the official Ultralytics assets release `v8.4.0` URLs and the
locally verified release digests. That release label is not the installed Python
package version, which is 8.4.227 for the archived experiment. Downloads are accepted
only after matching the manifest size and SHA-256. No model is loaded during retrieval.

## Original media and prepared bytes

The four original sources are E18-Lysaker (02) by Kjetil_r (public domain), Harras by
J.-H. Janßen (CC BY-SA 3.0), Changing lanes in Gothenburg by Tomasz Sienicki (CC BY 3.0),
and Cars driving at night by Editor (CC BY 3.0). Each canonical recording page and
license URL is in the manifest and [media credits](../MEDIA_ATTRIBUTION.md).

The prepared inputs extract specified intervals, convert to 30 FPS, remove audio and
encode H.264. Their interval records are retained in the manifest. Downloading an
original or re-encoding it on another FFmpeg build may produce different bytes. Such
a result can be useful for a new experiment but will not pass the frozen input hash.
Do not update a checksum merely to bypass that distinction.

Saved mask logs and replay coordinates are project-generated model observations, not
human labels. Their final public data declaration remains a release task. Source-media
credits are retained separately; recording licenses do not transfer ownership of the
upstream model or settle the software license.
