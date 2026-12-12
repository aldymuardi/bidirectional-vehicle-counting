# Release candidate 1.0.0rc1

Prepared on 2026-12-12, Europe/Istanbul. Preparation and publication are different
events; the GitHub release records its actual publication time.

- [Repository](https://github.com/aldymuardi/bidirectional-vehicle-counting)
- [Pre-release and downloads](https://github.com/aldymuardi/bidirectional-vehicle-counting/releases/tag/v1.0.0rc1)
- [Live CPU workflow status](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml)

## Exact source and files

`GH07_Source_1.0.0rc1.zip` contains the exact tagged source under
`bidirectional-vehicle-counting/`. Its outer `RELEASE_IDENTITY.json` records the
real source commit and tree IDs. The instructor program ZIP is prepared from that
same source tree, with the student's private delivery note outside the public tree;
it is distributed separately to the instructor, not attached to the public release.

The public source has no `.git` directory, environment, checkpoint, full input video,
font file or FFmpeg executable. `SHA256SUMS.txt` records complete downloadable
artifact digests, excluding itself. [The file manifest](../provenance/public_file_manifest.json)
excludes its own self-reference. [Current code hashes](../provenance/release_code_hashes.json)
cover the original 30 Python sources, unchanged from GH.06, plus the later plot-only
README helper on main. The immutable tag retains the original 30-file baseline. Historical preparation records
remain historical records rather than being rewritten as publication evidence.

The separate `GH06_Render_Assets_1.0.0rc1.zip` contains exact TEST01/02/03 videos
and two saved R1 mask logs, a manifest and credits. Its GH.06 prefix identifies the
unchanged verified asset bundle, not a different source-code version. See
[the asset guide](assets.md) for controlled import. It contains no model weights.

## License and citation

Software and project-authored diagrams use [AGPL-3.0-only](../LICENSE), with scope
in [NOTICE](../NOTICE), [third-party notices](../THIRD_PARTY_NOTICES.md) and
[generated-data terms](../DATA_NOTICE.md). Original footage and adaptations retain
their [source-specific terms](../MEDIA_ATTRIBUTION.md) and [visual credits](visuals/VISUAL_CREDITS.md).
These terms are not replaced by the software license.

[CITATION.cff](../CITATION.cff) names Aldy Muardi and the original upstream references.
The actual repository address is included; no project DOI, ORCID, personal email or
unverified publication date is invented. Automated packaging commits use an explicitly
non-personal account. Publishing under the repository owner's account does not change
upstream detector/tracker authorship or make an algorithm-novelty claim.

## Verification boundaries

The release preserves the finite-gate counter and archived experiment. Default replay
checks saved observations; optional rendering reconstructs their presentation.
Detection remains the main route. Segmentation is an optional comparison and also
counts box centers. Neither route creates an independent annotation benchmark.

[Hosted CPU checks](https://github.com/aldymuardi/bidirectional-vehicle-counting/actions/workflows/cpu-checks.yml) are reported per source commit across four
Windows/Linux and Python 3.12/3.13 jobs. Actual publication/download receipts and CI
run IDs are maintained separately from the immutable source payload. A workflow
definition, badge or historical local pass alone is not a completed hosted run.
See [the support matrix](support_matrix.md) and [verification](verification.md).

The instructor's required DOCX/PDF report and narrated MP4 of at most 10 minutes
remain separate deliverables. The credited gallery preview is not that submission
video. Publication does not rerun the historical T4 experiment or imply PyPI release.
