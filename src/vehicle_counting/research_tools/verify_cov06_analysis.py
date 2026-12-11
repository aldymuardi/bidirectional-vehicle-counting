# GH.02: workspace globals are configured by vehicle_counting.support before execution.
# Historical Turkish output templates are retained as analytical source, not current public docs.
"""Independently reconcile COV.06 tables with immutable source evidence.

Uses Python's fractions and statistics modules rather than the analysis
script's NumPy aggregation. This verification never runs a model.
"""
import csv
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
OUT = HERE / 'COV06_Analysis'
CORE = HERE / 'COV04_GPU_Validation/verified_core'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def rows(name):
    with (OUT / name).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def close(left, right):
    assert math.isfinite(float(left)) and math.isfinite(float(right))
    assert math.isclose(float(left), float(right), rel_tol=1e-10, abs_tol=1e-9), (left, right)


def main():
    provenance = read(OUT / 'Source_Provenance.json')['files']
    for relative, expected in provenance.items():
        assert hashlib.sha256((PROJECT / relative).read_bytes()).hexdigest() == expected, relative
    protocol = read(CORE / 'bidirectional_protocol.json')
    specs = protocol['test_run_order']
    assert len(specs) == 24 and len({s['run_id'] for s in specs}) == 24
    originals = {s['run_id']: read(CORE / 'results' / s['run_id'] / 'summary.json') for s in specs}
    truth = read(HERE / 'BIDIR_REFERENCE_V1/frozen_count_reference_v1/reference_counts.json')
    scenarios = {'confirmed_only': truth['confirmed_only'],
                 'K3_included': truth['alternative_K3_included']['counts']}
    assert scenarios['confirmed_only']['TEST03']['OUT'] == 46
    assert scenarios['K3_included']['TEST03']['OUT'] == 47
    all_cells = rows('Count_Error_All_Runs.csv')
    primary = rows('Count_Error_Primary_Cells.csv')
    assert len(all_cells) == 96 and len(primary) == 32
    for r in all_cells:
        ref = scenarios[r['scenario']][r['clip_id']][r['direction']]
        pred = originals[r['run_id']]['counts'][r['direction']]
        assert (int(r['reference_count']), int(r['predicted_count'])) == (ref, pred)
        assert int(r['signed_error']) == pred - ref
        assert int(r['absolute_error']) == abs(pred - ref)
        close(r['APE_pct'], Fraction(100 * abs(pred - ref), ref))
    assert all(int(r['repetition']) == 1 for r in primary)
    for r in rows('Count_By_Scope.csv'):
        selected = [s for s in originals.values() if s['repetition'] == 1
                    and s['clip_id'] in r['clips'].split(',')
                    and s['model_task'] == r['model_task'] and s['tracker'] == r['tracker']]
        targets = scenarios[r['scenario']]
        absolute = sum(abs(s['counts'][d] - targets[s['clip_id']][d]) for s in selected for d in ['IN','OUT'])
        denominator = sum(targets[s['clip_id']][d] for s in selected for d in ['IN','OUT'])
        assert int(r['sum_absolute_error']) == absolute
        assert int(r['reference_total']) == denominator
        close(r['WAPE_pct'], Fraction(100 * absolute, denominator))
        close(r['MAE_per_clip_direction'], Fraction(absolute, 2 * len(selected)))
        for d in ['IN','OUT']:
            assert int(r[f'{d}_prediction_total']) == sum(s['counts'][d] for s in selected)
            assert int(r[f'{d}_signed_bias']) == sum(s['counts'][d]-targets[s['clip_id']][d] for s in selected)
    for r in rows('Count_By_Clip.csv'):
        s = next(s for s in originals.values() if s['repetition'] == 1 and all(s[k] == r[k] for k in ['clip_id','model_task','tracker']))
        t = scenarios[r['scenario']][s['clip_id']]
        absolute = sum(abs(s['counts'][d]-t[d]) for d in ['IN','OUT'])
        assert int(r['sum_absolute_error']) == absolute
        close(r['WAPE_pct'], Fraction(100*absolute, t['IN']+t['OUT']))
    runtime = rows('Runtime_Per_Run.csv')
    assert len(runtime) == 24
    for r in runtime:
        s = originals[r['run_id']]
        assert s['frames_processed'] == int(r['frames']) == 900
        with (CORE / 'results' / r['run_id'] / 'frame_observations.csv').open(newline='') as handle:
            frame_times = [float(f['pipeline_s']) for f in csv.DictReader(handle)]
        close(r['pipeline_s'], math.fsum(frame_times))
        close(r['pipeline_fps'], 900/math.fsum(frame_times))
        close(r['mean_frame_pipeline_ms'], 1000*statistics.mean(frame_times))
        close(r['median_frame_pipeline_ms'], 1000*statistics.median(frame_times))
        # NumPy's default percentile is linear interpolation between sorted ranks.
        ordered = sorted(frame_times)
        position = (len(ordered)-1)*0.95
        low = math.floor(position)
        p95 = ordered[low] + (ordered[low+1]-ordered[low])*(position-low)
        close(r['p95_frame_pipeline_ms'], 1000*p95)
        close(r['loop_fps'], 900/s['loop_wall_s'])
        close(r['delivery_fps'], 900/s['delivered_output_wall_s'])
        close(r['GPU_peak_allocated_MiB'], s['loop_peak_GPU_memory_allocated_bytes']/2**20)
        close(r['GPU_peak_reserved_MiB'], s['loop_peak_GPU_memory_reserved_bytes']/2**20)
        close(float(r['pipeline_s'])+float(r['other_loop_s'])+float(r['h264_encoding_s'])+float(r['delivery_overhead_s']),r['delivery_s'])
    groups = rows('Runtime_By_Condition.csv')
    assert len(groups) == 8
    numeric_keys = [k[:-5] for k in groups[0] if k.endswith('_mean')]
    for g in groups:
        sub = [r for r in runtime if all(r[k] == g[k] for k in ['clip_id','model_task','tracker'])]
        assert len(sub) == 3 and {int(r['repetition']) for r in sub} == {1,2,3}
        for k in numeric_keys:
            values = [float(r[k]) for r in sub]
            close(g[k+'_mean'], statistics.mean(values))
            close(g[k+'_sample_sd'], statistics.stdev(values))
            close(g[k+'_min'], min(values)); close(g[k+'_max'], max(values))
        for label in ['pipeline','loop','delivery']:
            close(g['pooled_'+label+'_fps'], 2700/math.fsum(float(r[label+'_s']) for r in sub))
    assert not any(g['clip_id']=='TEST02' and g['model_task']=='segment' for g in groups)
    pairs = rows('Runtime_Paired_Per_Repeat.csv')
    assert len(pairs) == 15
    by_id = {r['run_id']:r for r in runtime}
    for r in pairs:
        base, candidate = by_id[r['baseline_run_id']], by_id[r['candidate_run_id']]
        assert base['clip_id']==candidate['clip_id']==r['clip_id']
        assert base['repetition']==candidate['repetition']==r['repetition']
        ratio = float(candidate['pipeline_s'])/float(base['pipeline_s'])
        close(r['candidate_over_baseline_pipeline_time_ratio'],ratio)
        close(r['candidate_pipeline_time_increase_pct'],100*(ratio-1))
        close(r['candidate_pipeline_fps_change_pct'],100*(float(candidate['pipeline_fps'])/float(base['pipeline_fps'])-1))
    for g in rows('Runtime_Paired_Summary.csv'):
        sub = [r for r in pairs if r['comparison']==g['comparison'] and r['clip_id']==g['clip_id']]
        assert len(sub)==3
        for k in g:
            if k.endswith('_mean'):
                key=k[:-5]; values=[float(r[key]) for r in sub]
                close(g[k],statistics.mean(values))
                close(g[key+'_sample_sd'],statistics.stdev(values))
    sensitivity = rows('K3_Sensitivity.csv')
    assert len(sensitivity)==5
    for r in sensitivity:
        assert int(r['K3_included_reference_total'])==int(r['confirmed_reference_total'])+1
        assert int(r['K3_included_absolute_error'])==int(r['confirmed_absolute_error'])+1
        close(r['WAPE_change_percentage_points'],float(r['K3_included_WAPE_pct'])-float(r['confirmed_WAPE_pct']))
    result = {'version':'COV06_ANALYSIS_AUDIT_V1','passed':True,
              'verified_at_utc':datetime.now(timezone.utc).isoformat(),
              'source_files_sha256_verified':len(provenance),'TEST_runs':24,'conditions':8,
              'frames_reconciled':21600,'count_cells_including_two_reference_scenarios':96,
              'primary_count_cells_including_two_reference_scenarios':32,
              'independent_methods':['fractions.Fraction for weighted count errors',
                  'math.fsum for elapsed time','statistics.stdev for sample SD',
                  'manual linear interpolation for p95'],
              'repeated_counts_not_pooled':True,'CAL01_excluded':True,
              'previous_partial_execution_excluded':True,'missing_TEST02_segmentation_not_imputed':True,
              'input_hashes_unchanged':True,'new_inference':False}
    (OUT/'COV06_Analysis_Audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
