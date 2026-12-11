# Evaluation and archived results

The authoritative result set is execution `20261210_153541_178be1`. This page summarizes
the verified revised experiment. [evaluation_snapshot.json](data/evaluation_snapshot.json)
preserves the underlying numerical rows, execution/protocol identity and source-summary
hash. The documentation does not pool the earlier historical execution into these results.

## Design and counting scope

The experiment has eight conditions: detection with two trackers on three clips, plus
segmentation with ByteTrack on two clips. Three repeats make 24 TEST runs and 21,600
processed frame rows. The actual TEST material remains three 30-second clips at 30 FPS:
2,700 unique source-frame positions. Three 300-frame CAL01 validations are separate.

Counting uses R1 after equal counts across R1/R2/R3 were verified. Runtime uses the three
repeats per condition. Summing repeat counts as additional observed vehicles would inflate
the sample without adding independent traffic. TEST02 segmentation and segmentation with
BoT-SORT were not executed and have no imputed result.

The manually reviewed reference has the following direction totals:

| Clip | Confirmed IN | Confirmed OUT | OUT if K3 is included |
|---|---:|---:|---:|
| TEST01 | 4 | 4 | 4 |
| TEST02 | 23 | 17 | 17 |
| TEST03 | 45 | 46 | 47 |
| Total | 72 | 67 | 68 |

This reference comes from two reviews by the same assistant, with prior exposure to
earlier model predictions, plus partial user review of selected cases. It is not a
fully independent, exhaustively human-annotated ground-truth dataset. In particular,
the user remained uncertain about K3. The two reference scenarios must remain visible.

## Metrics

For each clip/direction cell, signed error is prediction minus reference, and absolute
error is its magnitude. The reported aggregate is:

```text
WAPE (%) = 100 * sum(abs(predicted_count - reference_count)) / sum(reference_count)
MAE per clip-direction = sum(abs(predicted_count - reference_count)) / number_of_cells
Signed total bias = sum(predicted_count - reference_count)
```

WAPE is aggregated over matched clip/direction cells. It is not the unweighted mean of
cell percentages, nor a per-vehicle probability of correctness. A cell with zero
reference has undefined individual percentage error and must be labeled accordingly.
Aggregate WAPE requires a positive aggregate reference denominator.

Net direction deficits are not an exhaustive false-negative event count. A missed event
and a duplicate can cancel in a direction total. Precise event-level precision/recall
would require reconciled one-to-one physical-vehicle event matching, which is not
available for the entire dataset.

## Detection across all three clips

| Tracker | Predicted IN | Predicted OUT | Reference total | Sum absolute error | WAPE |
|---|---:|---:|---:|---:|---:|
| ByteTrack | 72 | 60 | 139 | 7 | 5.04% |
| BoT-SORT | 71 | 61 | 139 | 7 | 5.04% |

Their aggregate errors tie, but direction errors differ. ByteTrack matches the reference
IN total and is seven below for OUT; BoT-SORT is one below for IN and six below for OUT.
This is not evidence that either tracker always counts the same individual vehicles.

## Matched detection versus segmentation

For TEST01 and TEST03, the confirmed reference is 99. Detection/ByteTrack predicts
49 IN / 44 OUT, with six absolute errors and WAPE 6.06%. Segmentation/ByteTrack predicts
43 IN / 43 OUT, with 13 absolute errors and WAPE 13.13%. Both use the same box-center
counter and frozen geometry, while the checkpoints and returned observations differ.

The project therefore retains segmentation as an optional comparison/educational mode,
rather than the default counting path. This conclusion is confined to these two clips,
these checkpoints and this rule; it is not a general rejection of instance segmentation.

## K3 sensitivity

K3 is an uncertain physical OUT crossing in the night scene. Including it adds one OUT
to the reference without changing any prediction. Overall detection WAPE becomes 8/140,
or 5.71%, for both trackers. The matched subset becomes 100 reference vehicles: detection
is 7.00% and segmentation 14.00%. Do not use a model's own crossing to resolve this
reference uncertainty and then evaluate that model against the resolved label.

## Timing

The original pipeline interval surrounds one `model.track` call, common Results
extraction, all-gate counting and the identical basic box/count renderer, with CUDA
synchronization immediately before and after. It includes first-frame tracker creation
and native segmentation decoding. It excludes source-frame reading and later log/video
writes. Mask polygon export/serialization is outside this interval but inside the loop.

The loop interval includes source reading, per-frame processing, logging, mask export,
sample creation, disk/video writes, and closing/releasing those outputs. H.264 conversion
is measured separately. Delivered-output time starts with the loop and ends after that
conversion, excluding later decode verification and Drive transfer. Imports, checks,
model construction, warmup and preliminary probes are outside the measured loop.

FPS is processed frames divided by the corresponding total elapsed time. The table
reports means across three run-level FPS observations, with sample SD (`ddof=1`):

| Clip | Task / tracker | Pipeline FPS mean ± SD | Loop FPS mean | Delivered FPS mean |
|---|---|---:|---:|---:|
| TEST01 | detect / ByteTrack | 38.15 ± 0.55 | 20.67 | 5.45 |
| TEST01 | detect / BoT-SORT | 22.53 ± 0.09 | 14.96 | 4.96 |
| TEST01 | segment / ByteTrack | 34.41 ± 0.94 | 18.58 | 5.33 |
| TEST02 | detect / ByteTrack | 52.13 ± 1.88 | 43.71 | 21.86 |
| TEST02 | detect / BoT-SORT | 34.87 ± 0.75 | 30.74 | 18.40 |
| TEST03 | detect / ByteTrack | 34.54 ± 0.28 | 20.15 | 6.25 |
| TEST03 | detect / BoT-SORT | 21.49 ± 0.11 | 14.88 | 5.61 |
| TEST03 | segment / ByteTrack | 31.91 ± 0.61 | 17.73 | 6.03 |

TEST01/03 originate at 1920×1080 with actual model tensor 1×3×384×640; TEST02 originates
at 640×480 with tensor 1×3×480×640. Encoding and I/O can dominate delivered output.
The later light UI has its own separate rendering cost and is not substituted into
the original common-pipeline benchmark. A 30 FPS MP4 is playback, not an end-to-end
real-time guarantee.

These SDs describe repeats in one T4 session. They are not confidence intervals over
traffic scenes or statistical evidence of general superiority. No new timing benchmark
is generated by the replay notebook or documentation checks.

## What was verified and what was not

Mechanical audits reconcile saved tracks, counter events, mask/box row alignment and
displayed source-prefix states. The qualitative review identifies cases involving
missing returned tracks, interrupted continuity or first appearance beyond a gate.
Rejected raw detection candidates were not retained, so detector failure and tracker
acceptance/association failure cannot always be isolated.

There is no independent box/identity/pixel annotation set. The project does not report
mAP, MOTA, IDF1, HOTA, mask AP or mask IoU. Selected mask/error frames illustrate
behavior and do not establish exhaustive error frequencies or a mask temporal-stability
score. Read [limitations](limitations.md) alongside any result table.
