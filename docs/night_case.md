# N05: a track first appears beyond the gate

The night example uses the saved TEST03 R1 ByteTrack conditions and the same box-center
counter. It illustrates late track initialization rather than assigning an independent,
exhaustive error label. The two displayed crops deliberately use different source frames.

![Detection ID 8 crossing at f44 and segmentation ID 28 first observed at f49 beyond the IN line.](visuals/night_failure_n05.png)

| Observation | Zero-based frame | Source time | Saved evidence |
|---|---:|---:|---|
| Detection ID 8: preceding side | 43 | 1.43 s | Last side before its IN event |
| Detection ID 8: accepted IN event | 44 | 1.47 s | Gate NIGHT_IN; intersection y=760 |
| Segmentation candidate ID 28: first observation | 49 | 1.63 s | Center y=795.75, already beyond y=760 |

There is no stored event for segmentation ID 28. Its first assigned observation has
no earlier side from which the counter can establish the crossing, so the counter does
not retrospectively add one. Adding mask polygons does not change that rule because
both tasks use bounding-box centers. The source crop is x=802–1257, y=567–994 in the
native 1920×1080 image, then enlarged for reading; both panels use that same region.

The cross-method visual association comes from the reviewed image region. It is not an
independent physical identity label. Raw rejected detector candidates were not retained,
so the detector and tracker contributions cannot always be separated. Different model
weights are also involved. This single example does not imply segmentation is uniformly
worse or that the aggregate count difference equals the complete false-negative count.

The N05 example does not resolve the unrelated uncertain K3 end-of-clip event. Both
reference scenarios remain unchanged. [Numerical and event evidence](visuals/night_failure_n05_evidence.json)
comes from the packaged tracks/events and exact saved mask log. Original recording:
Editor, [Cars driving at night](https://commons.wikimedia.org/wiki/File:Cars_driving_at_night.webm),
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Project modifications are
declared in [visual credits](visuals/VISUAL_CREDITS.md).
