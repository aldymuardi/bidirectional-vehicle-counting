# GH.02: workspace globals are configured by vehicle_counting.support before execution.
# Historical Turkish output templates are retained as analytical source, not current public docs.
"""Analyze audited COV.04 results without inference or input modification.

Counting uses one fixed representative repeat after equality checks. Runtime
uses all three repeats per clip and condition, with sample SD (ddof=1).
"""
from collections import defaultdict
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
CORE = HERE / 'COV04_GPU_Validation/verified_core'
COV05 = HERE / 'COV05_Audit'
REF = HERE / 'BIDIR_REFERENCE_V1/frozen_count_reference_v1'
OUT = HERE / 'COV06_Analysis'
PROTOCOL_SHA = 'fd3b851ab573038b7f395ee013edadd308d680b11c9f0ad9216d8ae205727a25'
SESSION_SHA = 'd9b27aeb4055d708cdc452d6da04264da4228c9506780ce2dd982d691c6e38c1'


def read(path): return json.loads(path.read_text())
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name, value): (OUT / name).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')



def verify_archived_session(path):
    """Require the exact frozen session without embedding its hardware identifier."""
    body = path.read_bytes()
    assert hashlib.sha256(body).hexdigest() == SESSION_SHA, 'Archived execution session checksum mismatch.'
    session = json.loads(body)
    assert not session['resumptions_at_utc']
    return session


def csv_save(name, rows):
    assert rows
    with (OUT / name).open('w', newline='', encoding='utf-8-sig') as h:
        writer = csv.DictWriter(h, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def stats(values):
    values = np.asarray(values, dtype=float)
    assert len(values) == 3 and np.isfinite(values).all()
    return {'mean': float(values.mean()), 'sample_sd': float(values.std(ddof=1)),
            'min': float(values.min()), 'max': float(values.max()), 'n': 3}


def main():
    OUT.mkdir(exist_ok=True)
    provenance = {}
    def source(path):
        provenance[str(path.relative_to(PROJECT)).replace('\\', '/')] = digest(path)
        return read(path)
    protocol = source(CORE / 'bidirectional_protocol.json')
    assert digest(CORE / 'bidirectional_protocol.json') == PROTOCOL_SHA
    session_path = CORE / 'execution_session.json'
    session = verify_archived_session(session_path)
    provenance[str(session_path.relative_to(PROJECT)).replace('\\', '/')] = digest(session_path)
    previous = source(COV05 / 'COV05_Audit_Summary.json')
    assert previous['runs_audited'] == 24 and previous['all_counter_event_lists_exactly_replayed']
    reference = source(REF / 'reference_counts.json')
    assert digest(REF / 'reference_freeze_manifest.json') == protocol['reference_manifest_sha256']
    source(REF / 'reference_freeze_manifest.json')
    source(COV05 / 'bidirectional_integrity_audit.json')
    cases = source(COV05 / 'Visual_Case_Review_Ledger.json')
    completed = source(CORE / 'completed_runs.json')
    run_hashes = {r['run_id']: r['summary_sha256'] for r in completed}
    summaries, timings, groups = [], [], defaultdict(list)
    for spec in protocol['test_run_order']:
        run = spec['run_id']; folder = CORE / 'results' / run
        summary = source(folder / 'summary.json')
        assert digest(folder / 'summary.json') == run_hashes[run]
        assert summary['protocol_sha256'] == session['protocol_sha256'] == PROTOCOL_SHA
        assert summary['gpu_before']['uuid'] == summary['gpu_after']['uuid'] == session['gpu_uuid']
        assert summary['frames_processed'] == summary['model_track_calls'] == summary['tracker_updates'] == 900
        assert not summary['cpu_compatibility_only'] and not summary['validation_run']
        assert not summary['tracked_backend_fp16'] and not summary['tracked_backend_end2end']
        assert summary['weights_sha256'] == protocol['models'][spec['model_task']]['sha256']
        source(folder / 'checksums.json')
        frame_path = folder / 'frame_observations.csv'
        provenance[str(frame_path.relative_to(PROJECT)).replace('\\', '/')] = digest(frame_path)
        assert digest(frame_path) == read(folder / 'checksums.json')['frame_observations.csv']
        with frame_path.open(newline='') as h: frames = list(csv.DictReader(h))
        assert len(frames) == 900 and [int(r['frame_index_0based']) for r in frames] == list(range(900))
        seconds = np.array([float(row['pipeline_s']) for row in frames])
        assert np.isfinite(seconds).all() and (seconds > 0).all()
        assert math.isclose(float(seconds.sum()), summary['pipeline_s'], rel_tol=1e-10)
        assert math.isclose(900 / seconds.sum(), summary['pipeline_fps'], rel_tol=1e-10)
        assert math.isclose(float(np.median(seconds)), summary['median_frame_pipeline_s'], rel_tol=1e-10)
        assert math.isclose(float(np.percentile(seconds, 95)), summary['p95_frame_pipeline_s'], rel_tol=1e-10)
        for elapsed, fps in [('loop_wall_s','loop_fps'),('delivered_output_wall_s','delivered_output_fps')]:
            assert math.isclose(900/summary[elapsed],summary[fps],rel_tol=1e-10)
        other_loop = summary['loop_wall_s'] - summary['pipeline_s']
        delivery_overhead = summary['delivered_output_wall_s'] - summary['loop_wall_s'] - summary['h264_conversion_s']
        assert other_loop >= 0 and delivery_overhead >= -1e-6
        row = {'run_id':run,'clip_id':spec['clip_id'],'model_task':spec['model_task'],'tracker':spec['tracker'],
               'repetition':spec['repetition'],'frames':900,
               'pipeline_s':summary['pipeline_s'],'pipeline_fps':summary['pipeline_fps'],
               'mean_frame_pipeline_ms':summary['pipeline_s']/900*1000,
               'median_frame_pipeline_ms':summary['median_frame_pipeline_s']*1000,
               'p95_frame_pipeline_ms':summary['p95_frame_pipeline_s']*1000,
               'first_frame_pipeline_ms':summary['first_frame_pipeline_s']*1000,
               'loop_s':summary['loop_wall_s'],'loop_fps':summary['loop_fps'],
               'other_loop_s':other_loop,'h264_encoding_s':summary['h264_conversion_s'],
               'delivery_overhead_s':delivery_overhead,'delivery_s':summary['delivered_output_wall_s'],
               'delivery_fps':summary['delivered_output_fps'],
               'h264_share_of_delivery_pct':100*summary['h264_conversion_s']/summary['delivered_output_wall_s'],
               'mask_export_s':summary['mask_export_serialization_s'],
               'GPU_peak_allocated_MiB':summary['loop_peak_GPU_memory_allocated_bytes']/1048576,
               'GPU_peak_reserved_MiB':summary['loop_peak_GPU_memory_reserved_bytes']/1048576,
               'actual_input_tensor_shape':'x'.join(map(str,summary['actual_input_tensor_shape'])),
               'source_width_px':protocol['clips'][spec['clip_id']]['width'],
               'source_height_px':protocol['clips'][spec['clip_id']]['height'],
               'gpu_uuid':session['gpu_uuid']}
        timings.append(row); summaries.append(summary)
        groups[(spec['clip_id'],spec['model_task'],spec['tracker'])].append((summary,row))
    assert len(timings) == 24
    for key, group in groups.items():
        assert {s['repetition'] for s,r in group} == {1,2,3}
        assert len({json.dumps(s['counts'],sort_keys=True) for s,r in group}) == 1
    scenarios = {'confirmed_only':reference['confirmed_only'],
                 'K3_included':reference['alternative_K3_included']['counts']}
    cells = []
    for scenario, truth in scenarios.items():
        for s in summaries:
            for direction in ['IN','OUT']:
                target,pred = truth[s['clip_id']][direction],s['counts'][direction]
                error = pred-target
                cells.append({'scenario':scenario,'run_id':s['run_id'],'clip_id':s['clip_id'],'model_task':s['model_task'],
                              'tracker':s['tracker'],'repetition':s['repetition'],'direction':direction,
                              'reference_count':target,'predicted_count':pred,'signed_error':error,'absolute_error':abs(error),
                              'APE_pct':100*abs(error)/target if target else None,
                              'percentage_status':'defined' if target else 'undefined_zero_reference'})
    primary = [r for r in cells if r['repetition']==1]
    assert len(cells)==96 and len(primary)==32
    clip_counts=[]
    for scenario in scenarios:
        for key in sorted(groups):
            clip,task,tracker=key
            sub=[r for r in primary if r['scenario']==scenario and (r['clip_id'],r['model_task'],r['tracker'])==key]
            assert len(sub)==2
            row={'scenario':scenario,'clip_id':clip,'model_task':task,'tracker':tracker,'counting_repetition':1}
            for r in sub:
                for label,key2 in [('reference','reference_count'),('prediction','predicted_count'),('signed_error','signed_error'),('absolute_error','absolute_error')]:
                    row[f'{r["direction"]}_{label}']=r[key2]
                row[f'{r["direction"]}_APE_pct']=r['APE_pct']
            denominator=sum(r['reference_count'] for r in sub);sae=sum(r['absolute_error'] for r in sub)
            row.update(sum_absolute_error=sae,reference_total=denominator,WAPE_pct=100*sae/denominator,MAE_per_direction=sae/2)
            clip_counts.append(row)
    scopes=[]
    for scenario in scenarios:
        for scope,clips,conditions in [('all_three_clips',['TEST01','TEST02','TEST03'],[('detect','bytetrack'),('detect','botsort')]),
                                       ('matched_TEST01_TEST03',['TEST01','TEST03'],[('detect','bytetrack'),('detect','botsort'),('segment','bytetrack')])]:
            for task,tracker in conditions:
                sub=[r for r in primary if r['scenario']==scenario and r['clip_id'] in clips and r['model_task']==task and r['tracker']==tracker]
                assert len(sub)==len(clips)*2
                denominator=sum(r['reference_count'] for r in sub);sae=sum(r['absolute_error'] for r in sub)
                row={'scenario':scenario,'scope':scope,'clips':','.join(clips),'model_task':task,'tracker':tracker,
                     'source_clips_n':len(clips),'clip_direction_cells_n':len(sub),'counting_repetition':1,
                     'reference_total':denominator,'prediction_total':sum(r['predicted_count'] for r in sub),
                     'sum_absolute_error':sae,'WAPE_pct':100*sae/denominator,'MAE_per_clip_direction':sae/len(sub),
                     'signed_total_bias':sum(r['signed_error'] for r in sub)}
                for direction in ['IN','OUT']:
                    direction_rows=[r for r in sub if r['direction']==direction]
                    truth=sum(r['reference_count'] for r in direction_rows)
                    row.update({f'{direction}_reference_total':truth,
                                f'{direction}_prediction_total':sum(r['predicted_count'] for r in direction_rows),
                                f'{direction}_signed_bias':sum(r['signed_error'] for r in direction_rows),
                                f'{direction}_sum_absolute_error':sum(r['absolute_error'] for r in direction_rows),
                                f'{direction}_WAPE_pct':100*sum(r['absolute_error'] for r in direction_rows)/truth})
                scopes.append(row)
    sensitivity=[]
    for base in [r for r in scopes if r['scenario']=='confirmed_only']:
        alt=next(r for r in scopes if r['scenario']=='K3_included' and all(r[k]==base[k] for k in ['scope','model_task','tracker']))
        sensitivity.append({k:base[k] for k in ['scope','model_task','tracker']} |
            {'confirmed_reference_total':base['reference_total'],'K3_included_reference_total':alt['reference_total'],
             'confirmed_absolute_error':base['sum_absolute_error'],'K3_included_absolute_error':alt['sum_absolute_error'],
             'confirmed_WAPE_pct':base['WAPE_pct'],'K3_included_WAPE_pct':alt['WAPE_pct'],
             'WAPE_change_percentage_points':alt['WAPE_pct']-base['WAPE_pct'],
             'prediction_changed':False})
    runtime=[]
    measures=[k for k,v in timings[0].items() if isinstance(v,(float,int)) and k not in ['repetition','frames','source_width_px','source_height_px']]
    for key,group in sorted(groups.items()):
        row={'clip_id':key[0],'model_task':key[1],'tracker':key[2],'repetitions_n':3,'frames_per_run':900,
             'actual_input_tensor_shape':group[0][1]['actual_input_tensor_shape'],
             'source_width_px':group[0][1]['source_width_px'],'source_height_px':group[0][1]['source_height_px']}
        for measure in measures:
            calculated=stats([r[measure] for s,r in group])
            for field,value in calculated.items():
                if field!='n':row[f'{measure}_{field}']=value
        row['pooled_pipeline_fps']=2700/sum(r['pipeline_s'] for s,r in group)
        row['pooled_loop_fps']=2700/sum(r['loop_s'] for s,r in group)
        row['pooled_delivery_fps']=2700/sum(r['delivery_s'] for s,r in group)
        runtime.append(row)
    indexed={(r['clip_id'],r['model_task'],r['tracker'],r['repetition']):r for r in timings}
    paired=[]
    for clip in ['TEST01','TEST02','TEST03']:
        conditions=[('botsort_vs_bytetrack','detect','botsort')]
        if clip!='TEST02':conditions.append(('segment_vs_detect','segment','bytetrack'))
        for comparison,task,tracker in conditions:
            for repetition in [1,2,3]:
                base=indexed[(clip,'detect','bytetrack',repetition)];candidate=indexed[(clip,task,tracker,repetition)]
                paired.append({'comparison':comparison,'clip_id':clip,'repetition':repetition,
                               'baseline_run_id':base['run_id'],'candidate_run_id':candidate['run_id'],
                               'candidate_over_baseline_pipeline_time_ratio':candidate['pipeline_s']/base['pipeline_s'],
                               'candidate_pipeline_time_increase_pct':100*(candidate['pipeline_s']/base['pipeline_s']-1),
                               'candidate_pipeline_fps_change_pct':100*(candidate['pipeline_fps']/base['pipeline_fps']-1),
                               'candidate_over_baseline_loop_time_ratio':candidate['loop_s']/base['loop_s'],
                               'candidate_over_baseline_delivery_time_ratio':candidate['delivery_s']/base['delivery_s'],
                               'candidate_GPU_allocated_increase_MiB':candidate['GPU_peak_allocated_MiB']-base['GPU_peak_allocated_MiB'],
                               'candidate_GPU_allocated_increase_pct':100*(candidate['GPU_peak_allocated_MiB']/base['GPU_peak_allocated_MiB']-1)})
    paired_summary=[]
    for comparison,clip in sorted({(r['comparison'],r['clip_id']) for r in paired}):
        subset=[r for r in paired if r['comparison']==comparison and r['clip_id']==clip]
        result={'comparison':comparison,'clip_id':clip,'paired_repetitions_n':3}
        for measure,value in subset[0].items():
            if isinstance(value,(int,float)) and measure!='repetition':
                for field,number in stats([r[measure] for r in subset]).items():
                    if field!='n':result[f'{measure}_{field}']=number
        paired_summary.append(result)
    for name,rows in [('Count_Error_All_Runs.csv',cells),('Count_Error_Primary_Cells.csv',primary),
                      ('Count_By_Clip.csv',clip_counts),('Count_By_Scope.csv',scopes),('K3_Sensitivity.csv',sensitivity),
                      ('Runtime_Per_Run.csv',timings),('Runtime_By_Condition.csv',runtime),
                      ('Runtime_Paired_Per_Repeat.csv',paired),('Runtime_Paired_Summary.csv',paired_summary)]:csv_save(name,rows)
    save('bidirectional_count_analysis.json',{'primary_unit':'clip x direction, all target classes combined',
         'primary_repetition':1,'all_three_counts_verified_equal':True,'primary_cells':primary,'clip_summaries':clip_counts,
         'scope_summaries':scopes,'formulas':{'signed_error':'P-R','absolute_error':'abs(P-R)',
         'WAPE_pct':'100*sum(abs(P-R))/sum(R), across matched clip-direction cells',
         'MAE':'sum(abs(P-R))/number_of_clip_direction_cells'},
         'repeat_policy':'Do not multiply reference counts or effective scene sample size by three.',
         'no_event_precision_recall_or_detection_tracking_accuracy_claim':True})
    save('K3_Sensitivity.json',{'uncertain_reference_event':'BIDIR_TEST03_OUT_U03','K3_presence_remains_unresolved':True,
         'changed_input_only':'TEST03 reference OUT: 46 to 47','predictions_unchanged':True,'scenarios':sensitivity,
         'note':'Model box-center crossings do not resolve physical-body-center reference uncertainty.'})
    save('bidirectional_runtime_analysis.json',{'execution_id':'20261210_153541_178be1','gpu_uuid':session['gpu_uuid'],
         'VM_boot_id':session['VM_boot_id'],'resumptions':session['resumptions_at_utc'],
         'runs':timings,'condition_summaries':runtime,'paired_comparisons':paired,'paired_summaries':paired_summary,
         'timing_definitions':protocol['timing_definitions'],'arithmetic_FPS_mean_definition':'Mean of three run FPS values, each run FPS = 900/sum(frame pipeline seconds).',
         'pooled_FPS_definition':'2700/sum(three run elapsed seconds); not the mean of per-frame reciprocal latencies.',
         'sample_SD_definition':'sqrt(sum((x-mean)^2)/(n-1)), n=3',
         'uncertainty':'Descriptive repeat variability on one GPU and fixed scenes; no significance tests or scene-generalization confidence intervals.',
         'playback_FPS_is_not_processing_FPS':True,'imports_warmup_model_load_hashing_and_Drive_copy_excluded_from_measured_delivery_time':True})
    save('bidirectional_error_cases.json',{'source_audit':'COV.05','cases':cases,
         'causal_limit':'Returned track logs do not include all raw detector proposals. Detection and association causes cannot always be separated.',
         'net_count_difference_is_not_FN_count':True,'physical_TP_FP_FN_exhaustively_labeled':False})
    save('segmentation_comparison.json',{'matched_clips':['TEST01','TEST03'],'primary_reference_total':99,
         'alternative_K3_reference_total':100,'same_bbox_center_counter':True,'different_model_checkpoints':True,
         'scope_summaries':[r for r in scopes if r['scope']=='matched_TEST01_TEST03'],
         'runtime_pairs':[r for r in paired_summary if r['comparison']=='segment_vs_detect'],
         'TEST02_segmentation':'not run; missing condition is not zero error or zero runtime',
         'pixel_mask_ground_truth_available':False})
    methodology={'input_execution':'20261210_153541_178be1','counting_analysis_unique_source_scenes':3,
         'counting_source_frame_positions':2700,'runtime_runs':24,'repeats_per_condition':3,'runtime_frames':21600,
         'counting_primary_repeat':1,'calibration_runs_excluded_from_metrics':3,
         'partial_previous_execution_excluded':True,'new_inference':False,'parameters_or_reference_changed':False,
         'class_accuracy_assessed':False,'descriptive_only':True,
         'WAPE_does_not_estimate_detection_mAP_or_vehicle_event_recall':True}
    save('Methodology.json',methodology)
    save('Source_Provenance.json',{'generated_at_utc':datetime.now(timezone.utc).isoformat(),'files':provenance})
    print(json.dumps({'count_scope_summaries':scopes,
          'runtime':[{k:r[k] for k in ['clip_id','model_task','tracker','pipeline_fps_mean','pipeline_fps_sample_sd','loop_fps_mean','delivery_fps_mean','h264_share_of_delivery_pct_mean']} for r in runtime],
          'paired_summaries':paired_summary},indent=2))


if __name__=='__main__':main()
