# Verification and CPU CI

The public candidate separates file integrity, counter consistency, offline rendering
and new inference. A successful CPU check does not restore the historical T4 session
or provide independent vehicle/identity/pixel ground truth.

## Check the supplied files

From an extracted source directory, before installation:

```sh
python scripts/check_public_candidate.py
```

This standard-library script verifies every file listed in
`provenance/public_file_manifest.json`, parses Python sources and notebook code, requires
cleared notebook outputs, checks local Markdown/catalog targets and the visual registry,
and confirms the exact-byte checkout rule. It does not run optional modules or models.
The manifest is a record of the supplied candidate, not a digital signature or an
independent scientific validation. An intentional source change needs a newly reviewed
manifest; merely editing a hash to hide an unintended change is not a verification.

On Windows, extract into a short directory path. The archived run IDs produce long
relative resource filenames; a deeply nested extraction can exceed the platform's
path limit and fail before Python runs. GH.05 encountered this in its first overly
nested test directory, then completed extraction in shorter directories without
renaming files or changing their hashes.

`.gitattributes` disables text normalization because the frozen project contains both
LF and CRLF files whose exact hashes are meaningful. Binary assets remain marked as
binary. Changing an editor's line-ending setting can still change a source file; the
integrity checks should catch that difference before it reaches a packaged replay.

## Run the installed base-package checks

Create/activate a virtual environment as described in the README, then run:

```sh
python -m pip install --no-deps .
python scripts/run_cpu_checks.py --output outputs/cpu_checks.json
```

Use the environment's Python, and remove source-tree `PYTHONPATH` overrides. The script
rejects an import directly from this tree's `src/` so that it actually checks the
installed package. It verifies the eight replay conditions and all event/count details,
runs the 15 existing counter regressions, checks the five CLI help routes, lists the
27 frozen conditions and rejects an absent segmentation combination. The reported
7,200 frame rows are saved observations, not new model processing or independent scenes.

The optional libraries are not required for this path. A still/video render additionally
needs the explicit assets and rendering environment described in
[rendering](rendering.md) and [assets](assets.md).

The first unrestricted render-extra installation in GH.05 exceeded a 300-second
timeout. The verified render check therefore installed the known Windows versions from
intact wheel archives whose size and SHA-256 matched their official PyPI release metadata.
No installed library directory was copied from the old environment. This proves the
tested package combination in an isolated environment, not successful completion of
every unconstrained network installation. The pinned list is
[render-tested-windows.txt](../requirements/render-tested-windows.txt).

## Current publication checks

[Live hosted CPU runs](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml) report actual conclusions per source commit.
Publication receipts record the run ID, four matrix jobs, tag/source identity and
anonymous artifact downloads separately from the historical GH.05 snapshot below.
No current CI pass is inferred merely from YAML inspection.

## Workflow definition

[cpu-checks.yml](../.github/workflows/cpu-checks.yml) configures Ubuntu 24.04 and Windows
2025 runners with Python 3.12 and 3.13. It checks the candidate, installs only the base
package, then calls the same CPU script. It does not download videos/weights, run a
model, render a demo, publish a release or access a research account.

The workflow grants only `contents: read`. Checkout does not persist credentials.
Its two official actions are pinned to complete, verified commit SHAs:

- [actions/checkout v6.0.2](https://github.com/actions/checkout/commit/de0fac2e4500dabe0009e67214ff5f5447ce83dd)
- [actions/setup-python v6.1.0](https://github.com/actions/setup-python/commit/83679a892e2d95755f2dac6acb0bfd1e9ac5d548)

The selected versions are explicit stable references, not a claim to track every later
release. The node24 actions require a compatible hosted runner. See the official
[secure-use guidance](https://docs.github.com/en/actions/reference/security/secure-use).

No repository exists at this preparation stage, so a hosted Actions run has not
occurred. A checked workflow definition and local execution of its Python commands
are not a green GitHub CI badge. The Ubuntu jobs remain pending execution; the local
host does not have an installed Linux/WSL/container runtime. Support claims must follow
actual test evidence, not the matrix entries alone.

## Environment evidence

The course's authoritative model execution remains the archived Linux/T4 session.
GH.02–GH.04 verified replay and saved-result rendering on Windows and recorded their
own environment boundaries. GH.05 uses separately created environments and extracted
source copies; its final report records actual Python/package versions, executed
routes, negative input checks and result-file hashes. These are separate inspection
records, not replacement counting/timing evidence.

Python 3.10 remains the declared minimum in `pyproject.toml`; a declaration is not proof
of a completed test on that version. macOS, fresh hosted Colab, Linux GPU restoration
and anonymous release downloads remain unverified until their own checks are completed.
The formal release support matrix is prepared in the release phase.

## Asset access and limits

Replay needs no external assets. Exact archived runtime and mask ZIPs are available
through the approved internal Drive delivery. The source manifest records their
logical roles and asset hashes; the internal retrieval note provides real Drive links.
Authenticated connector downloads and checksum verification do not prove anonymous
access. Canonical [public release links](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1) and the credited render bundle
are now documented in the [asset guide](assets.md). Historical Drive checks do not
substitute for the publication-stage anonymous download receipts.

The official weight retrieval route checks exact final bytes against the manifest and
does not load a model. A website returning an error, challenge or sign-in page must not
be counted as a successful asset download. It is recorded as a route/access limitation
if that occurs, while other verification work can continue.

## GH.05 recorded local results

| Route | Environment | Result |
|---|---|---|
| Clean extraction and installed base | Windows Python 3.12.16 | 8 replay conditions / 7,200 rows; 15 counter tests; console and five help routes passed. |
| Clean extraction and installed base | Windows Python 3.13.0 | 8 replay conditions / 7,200 rows; 15 counter tests; console and five help routes passed. |
| Fresh saved-result rendering | Windows Python 3.13.0 | Three scenes, night segmentation/pair, and a 16-frame MP4; all displayed counts match saved prefixes. |
| Workflow definition | Two pinned official actions; four planned OS/Python jobs | YAML and action definitions checked; hosted execution pending. |

The fresh render environment installed NumPy 2.4.6, OpenCV 4.14.0.94 and Pillow 11.3.0. Torch and Ultralytics were absent. Both official checkpoint downloads completed with exact expected bytes, without loading weights.

[Machine-readable verification snapshot](data/verification_snapshot.json). Ten canonical documentation/source URLs were accessed; the three approved Drive archives were downloaded through authenticated access and matched their complete registered bytes. This does not establish anonymous access or a hosted Colab/GPU run.
