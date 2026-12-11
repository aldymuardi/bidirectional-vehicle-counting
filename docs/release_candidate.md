# Release candidate 1.0.0rc1

Prepared on 2026-12-12, Europe/Istanbul. This date records preparation, not publication.
The intended later tag is `v1.0.0rc1`; no tag or public GitHub release has been created.
The full source is reviewable before repository creation.

## Contents and identity

The source ZIP and instructor program ZIP contain the same exact Git-tracked source
tree under `bidirectional-vehicle-counting/`. An outer `RELEASE_IDENTITY.json` records
the real local source commit and tree IDs. Commit metadata uses a clearly identified
automated packaging account; it does not infer the author's email or GitHub identity.
The instructor archive additionally has a Turkish delivery note outside that source tree.
No `.git` directory, environment, installed library, checkpoint or full input video is
inside either source ZIP. The outer filename alone is not a source identity.

An external `SHA256SUMS.txt` lists complete archive digests. Internal file hashes in
[public_file_manifest.json](../provenance/public_file_manifest.json) exclude that manifest
itself. [release_code_hashes.json](../provenance/release_code_hashes.json) covers the
current 30 Python sources. Historical GH.02–GH.05 code/source maps remain historical
records; the only GH.06 Python change is the package version constant.

The separately prepared render-asset ZIP contains exact TEST01/02/03 videos and the
two R1 mask logs, with an asset manifest and per-source credits. It contains no model
weights. [The asset guide](assets.md) explains controlled import. Private delivery URLs
are supplied outside the public source; real public URLs will be added only after
publication and access checks.

## License and attribution

- Software/project-authored diagrams: [AGPL-3.0-only](../LICENSE), subject to the scope
  in [NOTICE](../NOTICE) and existing third-party notices.
- Generated records and factual outputs: [DATA_NOTICE.md](../DATA_NOTICE.md).
- Third-party libraries, original tracking papers and pinned upstream source:
  [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
- Original footage and adaptations: [MEDIA_ATTRIBUTION.md](../MEDIA_ATTRIBUTION.md)
  and [visual credits](visuals/VISUAL_CREDITS.md). Source-specific CC BY / CC BY-SA
  obligations continue to apply; the software license does not replace them.
- Software citation metadata: [CITATION.cff](../CITATION.cff). No project DOI,
  repository address, publication date or personal identifier has been invented.

## Reviewed boundaries

The default route replays saved tracks and checks archived counts. Optional rendering
reconstructs their presentation. Neither is a new model execution. The detection route
remains the main application and segmentation remains an optional comparison. All
counting uses box centers, including segmentation runs. No new accuracy or FPS result
is introduced by release packaging.

The instructor code ZIP is one required component of the final assignment. The Turkish
report (DOCX/PDF) and narrated MP4 of at most 10 minutes are separate deliverables. The
gallery demo has no narration and does not replace the final submission video.

See [CHANGELOG.md](../CHANGELOG.md) and [the support matrix](support_matrix.md).
GH.07 still needs the intended owner/name, publication, hosted CPU CI, public download
checks and final URL recording. Do not label those as complete in this candidate.
