# Exact assets and retrieval

Base replay includes its data and needs no external assets. Optional offline rendering
needs the exact prepared TEST videos and, for segmentation, saved R1 polygon logs.

## Public render bundle

Download [GH06_Render_Assets_1.0.0rc1.zip](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/download/v1.0.0rc1/GH06_Render_Assets_1.0.0rc1.zip)
from the [pre-release](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1). Compare its whole-archive SHA-256 against
`SHA256SUMS.txt`, then import registered files from the source directory:

```sh
python scripts/manage_assets.py list
python scripts/manage_assets.py import-zip --archive GH06_Render_Assets_1.0.0rc1.zip --group render --root assets/local
python scripts/manage_assets.py import-zip --archive GH06_Render_Assets_1.0.0rc1.zip --group masks --root assets/local
python scripts/manage_assets.py verify --group render --root assets/local
python scripts/manage_assets.py verify --group masks --root assets/local
```

The bundle contains three videos and two saved logs, each with an expected size/hash
in [assets/manifest.json](../assets/manifest.json), plus credits and data notices. It
has no executable code, CAL01 video or checkpoints. Its historical GH.06 prefix
identifies the same previously verified bundle. Existing matching files are safely
reported as `already_verified`; a different existing destination is refused.

The helper imports only uniquely matching registered members and validates bytes
before committing a file. It does not execute or blindly extract an asset archive.
Use `--asset TEST03` or `--asset TEST03_masks` when only one scene/log is needed.
The `comparison` group covers TEST01/TEST03 videos and their masks.

## Other asset routes

| Group | Inputs | Use |
|---|---|---|
| render | TEST01.mp4, TEST02.mp4, TEST03.mp4 | Saved-result UI |
| masks / comparison | Two R1 polygon logs; comparison also includes matched videos | Saved masks and detection/segmentation pairs |
| calibration | CAL01.mp4 | Original frozen calibration condition |
| models | yolo26n.pt, yolo26n-seg.pt | New strict research execution only |
| research | Four videos and two checkpoints | Historical environment restoration |

The original complete runtime remains separately supplied through the instructor/internal
research handoff; it is not rehosted as a public release asset. That approved archive can
still be imported through `import-zip --group research` into a separate runtime copy.
The combined render bundle is not sufficient to restore the full research experiment.

Official model retrieval is explicit and unnecessary for replay/render:

```sh
python scripts/manage_assets.py download --asset yolo26n.pt --asset yolo26n-seg.pt --root assets/local
python scripts/manage_assets.py verify --group models --root assets/local
```

Model URLs use the registered official Ultralytics assets release v8.4.0. That release
label differs from the archived Python package version 8.4.227. Bytes must match the
manifest; retrieval does not load a checkpoint. Individual prepared-video download URLs
remain unset because those files travel inside a credited bundle. The archive URL is
recorded separately, rather than incorrectly passing ZIP bytes as a raw video download.

## Media and evidence boundaries

TEST01/Harras: J.-H. Janßen, CC BY-SA 3.0. TEST02/Gothenburg: Tomasz Sienicki (tsca),
CC BY 3.0. TEST03/night: Editor, CC BY 3.0. CAL01/Lysaker: Kjetil_r, public domain.
See [MEDIA_ATTRIBUTION.md](../MEDIA_ATTRIBUTION.md) for sources, notices and changes.
The manifest records extracted time intervals, conversions and exact hashes; re-encoding
an original recording does not guarantee identical prepared bytes.

Coordinates/polygons are model-generated observations under [the data notice](../DATA_NOTICE.md),
not independent annotation. Preserve source credits with derivatives. New CUDA execution
also requires the [research environment checks](research_reproduction.md); downloading
assets or rendering archived tracks does not establish that restoration.
