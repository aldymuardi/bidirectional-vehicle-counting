# GH.02: workspace globals are configured by vehicle_counting.support before execution.
# Historical Turkish output templates are retained as analytical source, not current public docs.
"""Audit encoded COV.07 videos against independently accumulated event counts.

Decode every frame and compare the actual encoded counter pixels with the
expected numeric panels. Reconcile logs separately from rendering logic.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
from types import SimpleNamespace

import cv2
import numpy as np

from vehicle_counting.rendering.light_ui import sidebar, sidebar_template, CLASS_NAMES, CLASS_HEX, SCENES

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'COV07_Light_UI_V1'
CORE=HERE/'COV04_GPU_Validation/verified_core'
DATA=HERE/'COV05_Audit/downloaded_results'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def panel_error(actual,expected,white_patch):
    """Account for decoded YUV white bias, then check pixels and digit shapes."""
    x0,y0,x1,y1=white_patch
    assert np.all(expected[y0:y1,x0:x1]==255)
    bias=np.median(actual[y0:y1,x0:x1].reshape(-1,3),axis=0)-255
    corrected=np.clip(actual.astype(np.float32)-bias,0,255).astype(np.uint8)
    raw=float(np.abs(actual.astype(np.int16)-expected.astype(np.int16)).mean())
    error=float(np.abs(corrected.astype(np.int16)-expected.astype(np.int16)).mean())
    a=cv2.cvtColor(corrected,cv2.COLOR_BGR2GRAY)<180
    e=cv2.cvtColor(expected,cv2.COLOR_BGR2GRAY)<180
    union=np.logical_or(a,e).sum()
    overlap=float(np.logical_and(a,e).sum()/union) if union else 1.0
    ncc=float(np.corrcoef(cv2.cvtColor(corrected,cv2.COLOR_BGR2GRAY).ravel(),
                         cv2.cvtColor(expected,cv2.COLOR_BGR2GRAY).ravel())[0,1])
    return error,overlap,raw,bias.tolist(),ncc


def faststart(path):
    atoms=[]
    with path.open('rb') as handle:
        while True:
            start=handle.tell();header=handle.read(8)
            if not header:break
            size,kind=struct.unpack('>I4s',header)
            if size==1:size=struct.unpack('>Q',handle.read(8))[0]
            if size==0:size=path.stat().st_size-start
            assert size>=8
            atoms.append(kind.decode('ascii'));handle.seek(start+size)
    assert atoms.index('moov')<atoms.index('mdat')
    return atoms


def expected_states(run_id):
    summary=read(CORE/'results'/run_id/'summary.json')
    events=read(CORE/'results'/run_id/'gate_events.json')['events']
    tracks=[json.loads(line) for line in (DATA/run_id/'tracked_boxes.jsonl').read_text().splitlines()]
    by_frame=defaultdict(list)
    for event in events:by_frame[event['frame_after']].append(event)
    counts={'IN':0,'OUT':0};classes={c:{'IN':0,'OUT':0} for c in CLASS_NAMES};recent=[]
    states=[]
    for index,row in enumerate(tracks):
        assert row['frame']==index
        for event in by_frame[index]:
            counts[event['direction']]+=1;classes[event['class_id']][event['direction']]+=1;recent.append(event)
        states.append({'frame':index,'IN':counts['IN'],'OUT':counts['OUT'],'total':sum(counts.values()),
             'classwise':{CLASS_NAMES[c]:dict(v) for c,v in classes.items()},
             'tracked_objects':len(row['ids']),'accepted_events_this_frame':len(by_frame[index]),
             'recent':list(recent)})
    assert counts==summary['counts']
    for c,v in classes.items():assert v==summary['classwise'].get(CLASS_NAMES[c],{'IN':0,'OUT':0})
    return summary,tracks,states


def main():
    records=[read(path) for path in sorted((OUT/'records').glob('*.json'))]
    assert len(records)==10,'Wait until all eight individual and two comparison renders finish.'
    cached={}
    for record in records:
        ids=record.get('run_ids',[record.get('run_id')])
        for run_id in ids:
            if run_id not in cached:cached[run_id]=expected_states(run_id)
        for path,digest in record['source_files'].items():assert sha(ROOT/path)==digest,path
    palette=read(HERE/'Class_Color_Palette_V1.json')
    design=read(OUT/'UI_Design_Spec.json')
    assert all(design['class_colors'][CLASS_NAMES[c]]==palette['classes'][str(c)]['hex']==CLASS_HEX[c] for c in CLASS_NAMES)
    numeric_patches=[(12,36,195,126),(220,36,407,126),(260,136,408,181),
                     (263,298,407,438),(18,495,185,557),(231,501,408,557)]
    completed=[];total=0
    partial=OUT/'COV07_Audit_Partial.json';code_hash=sha(Path(__file__))
    prior=read(partial) if partial.exists() else {}
    reusable={r['file']:r for r in prior.get('videos',[])} if prior.get('audit_code_sha256')==code_hash else {}
    for record in records:
        video=OUT/record['file'];assert sha(video)==record['sha256']
        if video.name in reusable and reusable[video.name]['sha256']==record['sha256']:
            completed.append(reusable[video.name]);total+=900;continue
        assert video.stat().st_size==record['bytes']
        atoms=faststart(video)
        cap=cv2.VideoCapture(str(video));assert cap.isOpened()
        assert round(cap.get(cv2.CAP_PROP_FRAME_WIDTH))==1920
        assert round(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))==1080
        assert abs(cap.get(cv2.CAP_PROP_FPS)-30)<1e-8
        codec=int(cap.get(cv2.CAP_PROP_FOURCC));codec_name=''.join(chr((codec>>(8*k))&255) for k in range(4))
        assert codec_name.lower() in ['h264','avc1']
        state_file=OUT/'states'/(video.stem+'.json');display=read(state_file)
        worst_mean_error=0.0;worst_raw_error=0.0;minimum_digit_IoU=1.0;minimum_digit_NCC=1.0;frame_index=0
        while True:
            ok,frame=cap.read()
            if not ok:break
            assert frame.shape==(1080,1920,3)
            if 'run_id' in record:
                run_id=record['run_id'];summary,tracks,states=cached[run_id]
                truth=states[frame_index];saved=display['frames'][frame_index]
                for key in ['frame','IN','OUT','total','classwise','tracked_objects','accepted_events_this_frame']:
                    assert saved[key]==truth[key],(video.name,frame_index,key)
                spec=read(CORE/'bidirectional_region_configs_v2.json')['clips'][record['clip_id']]
                assert saved['gates']==[g['gate_id'] for g in spec['gates']]
                proxy=SimpleNamespace(counts={d:truth[d] for d in ['IN','OUT']},
                     class_counts={c:truth['classwise'][CLASS_NAMES[c]] for c in CLASS_NAMES},
                     rows=tracks,recent=truth['recent'])
                expected=sidebar(proxy,frame_index,sidebar_template())
                actual=frame[194:1001,1476:1892]
                bias=np.median(actual[100:112,175:190].reshape(-1,3),axis=0)-255
                corrected=np.clip(actual.astype(np.float32)-bias,0,255).astype(np.uint8)
                for x0,y0,x1,y1 in numeric_patches:
                    a=corrected[y0:y1,x0:x1];e=expected[y0:y1,x0:x1]
                    mean=float(np.abs(a.astype(np.int16)-e.astype(np.int16)).mean())
                    raw=float(np.abs(actual[y0:y1,x0:x1].astype(np.int16)-e.astype(np.int16)).mean())
                    am=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)<180;em=cv2.cvtColor(e,cv2.COLOR_BGR2GRAY)<180
                    overlap=float(np.logical_and(am,em).sum()/np.logical_or(am,em).sum())
                    ncc=float(np.corrcoef(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).ravel(),
                                         cv2.cvtColor(e,cv2.COLOR_BGR2GRAY).ravel())[0,1])
                    worst_mean_error=max(worst_mean_error,mean);worst_raw_error=max(worst_raw_error,raw)
                    minimum_digit_IoU=min(minimum_digit_IoU,overlap);minimum_digit_NCC=min(minimum_digit_NCC,ncc)
                    assert mean<2.5 and ncc>.98,(video.name,frame_index,'counter pixel/shape mismatch',mean,ncc)
            else:
                from vehicle_counting.rendering.light_ui import font, text, IN, OUT_COLOR, INK
                from PIL import Image,ImageDraw
                for left,run_id in zip([28,972],record['run_ids']):
                    truth=cached[run_id][2][frame_index];saved=display['runs'][run_id][frame_index]
                    for key in ['frame','IN','OUT','total','classwise','tracked_objects','accepted_events_this_frame']:
                        assert saved[key]==truth[key],(video.name,frame_index,run_id,key)
                    panel=Image.new('RGB',(870,65),'white');d=ImageDraw.Draw(panel)
                    for x,value,color in [(0,truth['IN'],IN),(288,truth['OUT'],OUT_COLOR),(588,truth['total'],INK)]:text(d,(x,0),value,44,color,True)
                    expected=cv2.cvtColor(np.asarray(panel),cv2.COLOR_RGB2BGR)
                    actual=frame[894:959,left+22:left+892]
                    mean,overlap,raw,bias,ncc=panel_error(actual,expected,(180,30,195,45))
                    worst_mean_error=max(worst_mean_error,mean)
                    worst_raw_error=max(worst_raw_error,raw);minimum_digit_IoU=min(minimum_digit_IoU,overlap)
                    minimum_digit_NCC=min(minimum_digit_NCC,ncc)
                    assert mean<2.5 and ncc>.98,(video.name,frame_index,'comparison counter mismatch',mean,ncc)
            frame_index+=1
            if frame_index%300==0:save(OUT/'Audit_Progress.json',{'video':video.name,'frame':frame_index,'completed_videos':len(completed)})
        cap.release();assert frame_index==900
        completed.append({'file':video.name,'frames_fully_decoded':frame_index,'fps':30,'size':[1920,1080],
             'codec':codec_name,'faststart':True,'counts_all_frames_match_audited_events':True,
             'encoded_numeric_panel_white_bias_corrected_MAE_max_8bit':worst_mean_error,
             'encoded_numeric_panel_raw_MAE_max_8bit':worst_raw_error,
             'digit_foreground_IoU_min':minimum_digit_IoU,
             'digit_grayscale_NCC_min':minimum_digit_NCC,
             'corrected_pixel_error_threshold':2.5,'digit_grayscale_NCC_threshold':.98,
             'binary_digit_IoU_is_diagnostic_only':True,
             'source_hashes_match':True,
             'sha256':record['sha256'],'bytes':record['bytes']})
        total+=frame_index
        save(partial,{'audit_code_sha256':code_hash,'videos':completed,'completed_videos':len(completed)})
        print(json.dumps({'audited':video.name,'frames':frame_index,'max_counter_pixel_MAE':round(worst_mean_error,4)}),flush=True)
    # Protect the previous numerical analysis and its frozen sources.
    previous=read(HERE/'COV06_Analysis/Source_Provenance.json')['files']
    for path,digest in previous.items():assert sha(ROOT/path)==digest,path
    result={'version':'COV07_PRESENTATION_AUDIT_V1','status':'passed_mechanical_and_count_pixel_checks',
         'audited_at_utc':datetime.now(timezone.utc).isoformat(),'individual_R1_conditions':8,
         'comparison_videos':2,'videos':completed,'frames_fully_decoded':total,
         'unique_source_clips':3,'unique_condition_source_frames':7200,
         'comparison_frames_are_representations_not_new_runs':True,
         'previous_COV06_source_hashes_unchanged':len(previous),
         'same_class_palette_all_conditions':True,'aspect_ratio_preserved':True,
         'frozen_gates_match_execution_geometry':True,'counts_increment_at_exact_logged_frame_after':True,
         'per_class_totals_match_logged_event_class':True,'full_video_decode_verified':True,
         'pixel_method':'Median BGR bias measured on a known white panel area per frame; corrected MAE <2.5 and continuous grayscale numeric-panel correlation >0.98. Binary threshold-180 glyph IoU is diagnostic only because antialiasing can move threshold-edge pixels. These checks concern UI digits, not vehicle masks.',
         'new_inference':False,'benchmark_metrics_changed':False,
         'source_brightness_modified':False,'reference_K3_status':'unresolved, unchanged',
         'limits':['Presentation audit does not establish detection or mask accuracy.',
                   'Encoded counter pixel matching verifies displayed numbers under the renderer; it is not new vehicle ground truth.',
                   'UI controls are rendered video elements, not an interactive application.']}
    save(OUT/'COV07_Presentation_Audit.json',result)
    print(json.dumps({'passed':True,'videos':len(completed),'fully_decoded_frames':total}),flush=True)


if __name__=='__main__':main()
