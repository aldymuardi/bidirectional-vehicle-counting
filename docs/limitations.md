# Limitations and evidence boundaries

The application demonstrates a traceable counting pipeline and an inspectable source
implementation. Its evidence has the following practical limits.

## Scene and reference limits

Only three TEST clips are available, and segmentation covers two. Each clip is 30 seconds.
Three execution repeats add timing observations but no new scene content. CAL01 is a
separate validation clip, not an additional TEST scene. Scene diversity, weather,
viewpoint and long-term traffic behavior are therefore only lightly sampled.

The reference was created through two reviews by the same assistant after exposure to
prior predictions, with partial user review of selected events. It is not an independent
full human annotation. K3 remains unresolved, so confirmed-only and K3-included scenarios
are retained. The reported accuracy is relative to that documented reference policy.

Geometry, reference and counting rules were revised after earlier inspection. They
were locked before the authoritative new 24-run execution, but that does not make the
entire project a blind test. Earlier 18-run counts/timing belong to a different scope.

## Counting and tracking limits

The counter consumes tracker IDs and box centers. It cannot recover an undetected or
untracked vehicle. A track beginning beyond a gate can miss the crossing; fragmentation
can count the same physical vehicle under multiple IDs. ID persistence does not prove
physical identity. Observations separated by a gap can be linked geometrically, with
the gap recorded, but no unobserved path is measured.

Finite segments, directed flow mappings and eligibility polygons are camera-specific.
A longer line is not automatically a better rule if it intersects unrelated movement.
The one-stream-per-track setting suppresses an opposite pass with the same ID, so this
short-clip protocol does not fully model U-turns. Reconfiguring another camera needs
fresh geometric review and event reference annotation.

Counts and per-class displays do not establish class accuracy. There is no exhaustive,
independent class reference; visually ambiguous class assignments remain possible.
Aggregated net errors also do not identify every false-positive or false-negative event.

## Segmentation limits

Detection and segmentation use different checkpoints. Both count box centers, not mask
centroids or road-contact points. No hybrid or mask-based counter was evaluated. Mask
rows and polygons can be mechanically consistent while their boundaries remain wrong.
Selected qualitative frames provide examples rather than a pixel benchmark or temporal
jitter metric. TEST02 segmentation and segmentation/BoT-SORT are absent conditions.

## Performance and execution limits

The timing comparison is descriptive and comes from one Tesla T4 session. Actual tensor
shape, input resolution, CPU logging, polygon export and encoding affect different
timers. Native mask decoding is in the pipeline; explicit mask export is in the loop.
The separate polished UI adds another presentation stage. Source-rate playback does
not prove real-time end-to-end throughput, and repeat SD is not scene-generalization
uncertainty.

GH.02 verified isolated base installation/replay on Windows Python 3.12 and rendering
on an existing Windows Python 3.13 environment. GH.03 checks the actual notebook code
locally and records that environment separately. A live Colab/Linux/T4 restoration is
not implied. Colab resources and GPU types are not guaranteed; consult the
[official Colab FAQ](https://research.google.com/colaboratory/faq.html).

## Distribution and provenance limits

The current candidate has no GitHub repository, public release or tested anonymous asset
downloads. Exact large assets are supplied through internal review; release hosting,
final code/data declarations and final publication checks remain later phases. Project
additions are distinct from existing upstream model/tracker algorithms. Development
used assistant support; the source mapping is retained to make that boundary reviewable.

Pretrained data overlap has not been ruled out. Separating the project's CAL01/TEST
recordings does not prove that none of their content was present in upstream training.
The application is a course/research demonstration, not validated safety-critical vehicle
control or a general deployment assurance claim.
