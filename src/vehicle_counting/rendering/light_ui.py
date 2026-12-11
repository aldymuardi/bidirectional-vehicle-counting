"""Offline light UI using explicit video/log inputs; no model inference."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw

from ..paths import new_output, read_json, resolve_ffmpeg, sha256
from ..replay import replay_condition
from .fonts import configure_fonts, get_font

W, H = 1920, 1080
BG = '#F2F5F9'; INK = '#203149'; MUTED = '#6C7A8C'; LINE = '#E0E6ED'
IN = '#168F83'; OUT_COLOR = '#C28524'
CLASS_NAMES = {2:'car', 3:'motorcycle', 5:'bus', 7:'truck'}
CLASS_LABELS = {2:'Car', 3:'Motorcycle', 5:'Bus', 7:'Truck'}
CLASS_HEX = {2:'#70B8F0', 3:'#69CCB0', 5:'#BAA6EB', 7:'#EDA58E'}
SCENES = {'TEST01':('City','Urban daylight'), 'TEST02':('Daylight','Daylight divided road'), 'TEST03':('Night','Night divided road')}
GATE_LABELS = {'CITY_IN':(240,815),'CITY_OUT':(1460,785),'HIGHWAY_SHARED':(12,156),'NIGHT_IN':(430,810),'NIGHT_OUT':(1680,450)}


def font(size, bold=False):
    return get_font(size, bold)


def rgb(color):return tuple(bytes.fromhex(color.lstrip('#')))

def bgr(color):return tuple(reversed(rgb(color)))

def text(d,xy,value,size=18,color=INK,bold=False,anchor=None):
    d.text(xy,str(value),font=font(size,bold),fill=color,anchor=anchor)

def card(d,box,fill='white',radius=18):
    x0,y0,x1,y1=box
    d.rounded_rectangle((x0,y0+3,x1,y1+3),radius=radius,fill='#E8EDF3')
    d.rounded_rectangle(box,radius=radius,fill=fill,outline=LINE,width=1)

def pill(d,xy,label,color=IN,bg='#E8F4F1',size=15):
    x,y=xy;width=math.ceil(d.textlength(label,font=font(size,True)))+26
    d.rounded_rectangle((x,y,x+width,y+32),radius=16,fill=bg)
    text(d,(x+13,y+5),label,size,color,True)
    return width

def base_header(clip,mode,comparison=False):
    image=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(image)
    d.rectangle((0,0,W,84),fill='white');d.line((0,84,W,84),fill=LINE)
    d.rounded_rectangle((28,20,72,64),radius=13,fill=IN)
    d.line([(39,53),(45,32)],fill='white',width=3);d.line([(57,53),(63,32)],fill='white',width=3)
    for y in [35,44,53]:d.line((51,y,52,y-3),fill='white',width=2)
    text(d,(88,15),'Smart Traffic',25,bold=True)
    text(d,(89,48),'Detection  /  Tracking  /  Bidirectional counting',13,MUTED)
    for x,(key,(name,_)) in zip([724,845,966],SCENES.items()):
        selected=key==clip
        pill(d,(x,25),name,IN if selected else MUTED,'#E8F4F1' if selected else '#F4F6F9',16)
    pill(d,(1610,26),'Recorded analysis',MUTED,'#F1F4F8',15)
    text(d,(28,108),'Detection and segmentation' if comparison else 'Traffic flow',32,bold=True)
    text(d,(29,153),f'{clip}   /   {SCENES[clip][1]}   /   30-second source clip',17,MUTED)
    if not comparison:
        pill(d,(1065,122),mode,INK,'#E7EDF5',15)
        text(d,(1476,112),'Count panel',25,bold=True)
        text(d,(1477,151),'By direction and predicted class · R1',16,MUTED)
    else:
        pill(d,(1482,123),'Same source frame · ByteTrack · R1',INK,'#E7EDF5',15)
    text(d,(28,1057),'Aldy Muardi  ·  Intelligent Vehicles',13,MUTED)
    text(d,(1890,1057),'Recorded model output  /  30 FPS playback',13,MUTED,anchor='ra')
    return image

class Run:
    def __init__(self, bundle, spec, source, mask_log=None):
        self.clip = spec['clip_id']; self.task = spec['model_task']; self.tracker = spec['tracker']
        self.id = spec['run_id']; self.summary = bundle.summary(spec)
        self.rows = list(bundle.rows(spec)); self.events = bundle.events(spec)
        self.source = Path(source).expanduser().resolve()
        if sha256(self.source) != self.summary['input_sha256']:
            raise ValueError('Source video checksum does not match this archived condition.')
        self.sources = {'source_video_sha256':sha256(self.source), 'original_summary_sha256':spec['source_summary_sha256']}
        self.spec = bundle.geometry[self.clip]
        self.mask_rows = None
        if self.task == 'segment':
            if not mask_log:
                raise ValueError('Segmentation rendering requires --mask-log. Replay counting does not need masks.')
            mask_path = Path(mask_log).expanduser().resolve()
            if sha256(mask_path) != spec['mask_geometry_sha256']:
                raise ValueError('Mask log checksum does not match the archived segmentation condition.')
            with gzip.open(mask_path,'rt',encoding='utf-8') as handle:
                self.mask_rows = [json.loads(line) for line in handle]
            if len(self.mask_rows) != spec['expected_frames']:
                raise ValueError('Mask log frame count is inconsistent.')
            self.sources['mask_log_sha256'] = sha256(mask_path)
        self.by_frame = defaultdict(list)
        for event in self.events: self.by_frame[event['frame_after']].append(event)
        self.counts = {'IN':0,'OUT':0}
        self.class_counts = {c:{'IN':0,'OUT':0} for c in CLASS_NAMES}
        self.recent = []; self.last_index = -1; self.state_rows = []
        self.boxes_drawn = 0; self.mask_objects = 0
        self.model = 'YOLO26n-seg' if self.task == 'segment' else 'YOLO26n'
        self.tracker_name = 'ByteTrack' if self.tracker == 'bytetrack' else 'BoT-SORT'
        self.mode = self.model + ' + ' + self.tracker_name

    def advance(self,index):
        assert index==self.last_index+1
        new=self.by_frame.get(index,[])
        for event in new:
            self.counts[event['direction']]+=1
            self.class_counts[event['class_id']][event['direction']]+=1
            self.recent.append(event)
        row={'frame':index,'source_time_s':index/30,'IN':self.counts['IN'],'OUT':self.counts['OUT'],
             'total':sum(self.counts.values()),'tracked_objects':len(self.rows[index]['ids']),
             'accepted_events_this_frame':len(new),'gates':[g['gate_id'] for g in self.spec['gates']],
             'classwise':{CLASS_NAMES[c]:dict(v) for c,v in self.class_counts.items()}}
        self.state_rows.append(row);self.last_index=index


def annotated_image(raw,run,index,width,height):
    """Scale once with preserved aspect ratio; map every overlay with that scale."""
    sw,sh=run.spec['width'],run.spec['height']
    scale=min(width/sw,height/sh)
    rw,rh=round(sw*scale),round(sh*scale)
    left,top=(width-rw)//2,(height-rh)//2
    image=np.full((height,width,3),bgr('#E9EEF4'),dtype=np.uint8)
    view=cv2.resize(raw,(rw,rh),interpolation=cv2.INTER_AREA if scale<1 else cv2.INTER_LINEAR)
    point=lambda p:(int(round(p[0]*scale)),int(round(p[1]*scale)))
    row=run.rows[index]
    assert len({len(row[k]) for k in ['ids','classes','confidences','boxes_xyxy']})==1
    if run.mask_rows:
        mask_row=run.mask_rows[index];assert mask_row['frame']==index
        assert len(mask_row['objects'])==len(row['ids'])
        overlay=view.copy()
        for j,obj in enumerate(mask_row['objects']):
            assert obj['object_index']==j and obj['track_id']==row['ids'][j]
            assert obj['class_id']==row['classes'][j] and obj['box_xyxy']==row['boxes_xyxy'][j]
            polygon=np.array([point(p) for p in obj['polygon_xy']],np.int32)
            if len(polygon)>=3:cv2.fillPoly(overlay,[polygon],bgr(CLASS_HEX[obj['class_id']]),lineType=cv2.LINE_AA)
        cv2.addWeighted(overlay,.24,view,.76,0,dst=view)
        run.mask_objects+=len(mask_row['objects'])
    # Gates are exactly the active frozen finite segments, not extended decoration.
    for gate in run.spec['gates']:
        semantics=set(gate['direction_map'].values())
        a,b=[point(p) for p in gate['line_points']]
        recent=[e for e in run.recent if e['gate_id']==gate['gate_id'] and 0<=index-e['frame_after']<=11]
        color=IN if semantics=={'IN'} else OUT_COLOR if semantics=={'OUT'} else IN
        if len(semantics)==2 and recent:color=IN if recent[-1]['direction']=='IN' else OUT_COLOR
        cv2.line(view,a,b,(255,255,255),8 if recent else 6,cv2.LINE_AA)
        cv2.line(view,a,b,bgr(color),4 if recent else 3,cv2.LINE_AA)
        if len(semantics)==2:
            distance=math.dist(a,b)
            for start in range(0,int(distance),28):
                p=tuple(round(a[k]+(b[k]-a[k])*start/distance) for k in [0,1])
                q=tuple(round(a[k]+(b[k]-a[k])*min(start+13,distance)/distance) for k in [0,1])
                cv2.line(view,p,q,bgr(OUT_COLOR),3,cv2.LINE_AA)
        for end in [a,b]:cv2.circle(view,end,4,bgr(color),-1,cv2.LINE_AA)
        vector=np.array(b,dtype=float)-a;normal=np.array([-vector[1],vector[0]])/np.linalg.norm(vector)
        for j,(transition,direction) in enumerate(gate['direction_map'].items()):
            fraction=.45 if len(semantics)==1 else (.3 if j==0 else .7)
            center=np.array(a)+fraction*vector
            travel=normal*(1 if transition=='negative_to_positive' else -1)
            start=tuple(np.rint(center-travel*19).astype(int));end=tuple(np.rint(center+travel*19).astype(int))
            cv2.arrowedLine(view,start,end,(255,255,255),7,cv2.LINE_AA,tipLength=.32)
            cv2.arrowedLine(view,start,end,bgr(IN if direction=='IN' else OUT_COLOR),3,cv2.LINE_AA,tipLength=.32)
        x,y=point(GATE_LABELS[gate['gate_id']]);label='IN / OUT' if len(semantics)==2 else next(iter(semantics))
        (tw,th),bl=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,.52,2)
        x=min(max(8,x),rw-tw-22);y=min(max(th+16,y),rh-12)
        cv2.rectangle(view,(x-7,y-th-7),(x+tw+9,y+bl+6),(250,252,254),-1)
        cv2.putText(view,label,(x,y),cv2.FONT_HERSHEY_SIMPLEX,.52,bgr(color),2,cv2.LINE_AA)
    # Every returned box is drawn; only labels become compact at small sizes.
    labels=[]
    for tid,c,confidence,box in zip(row['ids'],row['classes'],row['confidences'],row['boxes_xyxy']):
        x1,y1=point(box[:2]);x2,y2=point(box[2:])
        x1,x2=max(0,min(rw-1,x1)),max(0,min(rw-1,x2))
        y1,y2=max(0,min(rh-1,y1)),max(0,min(rh-1,y2))
        color=bgr(CLASS_HEX[c]);cv2.rectangle(view,(x1,y1),(x2,y2),(31,40,52),4,cv2.LINE_AA)
        cv2.rectangle(view,(x1,y1),(x2,y2),color,2,cv2.LINE_AA)
        cv2.circle(view,point(((box[0]+box[2])/2,(box[1]+box[3])/2)),2,color,-1,cv2.LINE_AA)
        run.boxes_drawn+=1
        if x2-x1>=24 and y2-y1>=15:
            label=f'{CLASS_NAMES[c]} #{tid}' if x2-x1>=85 else f'#{tid}'
            size=.42 if width>1000 else .35
            (tw,th),bl=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,size,1)
            lx=min(max(3,x1),rw-tw-12);ly=y1-7 if y1>th+16 else min(rh-bl-7,y2+th+9)
            labels.append((label,lx,ly,tw,th,bl,color,size))
    for label,x,y,tw,th,bl,color,size in labels:
        cv2.rectangle(view,(x-3,y-th-6),(x+tw+7,y+bl+3),(37,46,59),-1)
        cv2.rectangle(view,(x-3,y-th-6),(x,y+bl+3),color,-1)
        cv2.putText(view,label,(x+3,y),cv2.FONT_HERSHEY_SIMPLEX,size,(249,251,253),1,cv2.LINE_AA)
    for event in run.recent:
        age=index-event['frame_after']
        if 0<=age<=11:
            center=point(event['crossing_point']);color=bgr(IN if event['direction']=='IN' else OUT_COLOR)
            cv2.circle(view,center,7+age//2,(255,255,255),4,cv2.LINE_AA)
            cv2.circle(view,center,7+age//2,color,2,cv2.LINE_AA)
    image[top:top+rh,left:left+rw]=view
    return image,{'x':left,'y':top,'width':rw,'height':rh,'uniform_scale':scale}

def sidebar_template():
    image=Image.new('RGB',(416,807),BG);d=ImageDraw.Draw(image)
    card(d,(0,0,415,184));d.line((208,19,208,126),fill=LINE)
    text(d,(22,18),'IN · ENTRY',15,IN,True);text(d,(230,18),'OUT · EXIT',15,OUT_COLOR,True)
    d.line((20,132,395,132),fill=LINE);text(d,(22,147),'Total passages',17,MUTED)
    card(d,(0,202,415,446));text(d,(22,216),'Passage breakdown',21,bold=True)
    text(d,(22,245),'By predicted class',13,MUTED)
    text(d,(278,273),'IN',13,IN,True);text(d,(358,273),'OUT',13,OUT_COLOR,True)
    for y,c in zip([307,341,375,409],CLASS_NAMES):
        d.rounded_rectangle((22,y+5,34,y+17),radius=4,fill=CLASS_HEX[c])
        text(d,(45,y),CLASS_LABELS[c],17)
    card(d,(0,464,415,567));text(d,(22,478),'Tracks in this frame',15,MUTED)
    text(d,(236,478),'Source time',15,MUTED)
    card(d,(0,585,415,801));text(d,(22,600),'Recent passages',21,bold=True)
    return image

def sidebar(run,index,template):
    image=template.copy();d=ImageDraw.Draw(image)
    text(d,(22,46),run.counts['IN'],57,IN,True);text(d,(230,46),run.counts['OUT'],57,OUT_COLOR,True)
    text(d,(390,141),sum(run.counts.values()),28,INK,True,anchor='ra')
    for y,c in zip([307,341,375,409],CLASS_NAMES):
        text(d,(294,y),run.class_counts[c]['IN'],18,INK,True,anchor='ra')
        text(d,(390,y),run.class_counts[c]['OUT'],18,INK,True,anchor='ra')
    text(d,(22,501),len(run.rows[index]['ids']),32,bold=True)
    text(d,(236,511),f'{index/30:05.2f} s',22,bold=True)
    if not run.recent:text(d,(22,655),'No passages yet',17,MUTED)
    for y,event in zip([644,692,740],reversed(run.recent[-3:])):
        direction=event['direction'];color=IN if direction=='IN' else OUT_COLOR
        pill(d,(21,y),direction,color,'#E8F4F1' if direction=='IN' else '#FBF1DE',13)
        text(d,(92,y-1),CLASS_LABELS[event['class_id']]+f" · #{event['track_id']}",16,bold=True)
        text(d,(93,y+21),f"{event['time_s']:.2f} s",13,MUTED)
        if index-event['frame_after']<=11:d.ellipse((387,y+10,394,y+17),fill=color)
    return cv2.cvtColor(np.asarray(image),cv2.COLOR_RGB2BGR)

def timeline(frame,index,left,width,y):
    cv2.line(frame,(left,y),(left+width,y),bgr('#DCE4EC'),4,cv2.LINE_AA)
    head=left+round(width*index/899)
    cv2.line(frame,(left,y),(head,y),bgr(IN),4,cv2.LINE_AA);cv2.circle(frame,(head,y),5,bgr(IN),-1,cv2.LINE_AA)
    cv2.putText(frame,f'{index/30:05.2f} / 30.00 s',(left,y+29),cv2.FONT_HERSHEY_SIMPLEX,.46,bgr(MUTED),1,cv2.LINE_AA)
    label=f'FRAME {index+1:03d} / 900'
    (tw,_),_=cv2.getTextSize(label,cv2.FONT_HERSHEY_SIMPLEX,.43,1)
    cv2.putText(frame,label,(left+width-tw,y+29),cv2.FONT_HERSHEY_SIMPLEX,.43,bgr(MUTED),1,cv2.LINE_AA)

def compare_base(clip):
    image=base_header(clip,'comparison',True);d=ImageDraw.Draw(image)
    for left,title,subtitle in [(28,'Detection + tracking','YOLO26n + ByteTrack'),(972,'Segmentation + tracking','YOLO26n-seg + ByteTrack')]:
        card(d,(left,194,left+920,996))
        text(d,(left+22,211),title,24,bold=True);text(d,(left+22,247),subtitle+'  ·  R1',16,MUTED)
        d.line((left+20,851,left+900,851),fill=LINE)
        text(d,(left+22,869),'IN · ENTRY',15,IN,True);text(d,(left+310,869),'OUT · EXIT',15,OUT_COLOR,True)
        text(d,(left+610,869),'TOTAL',15,MUTED,True)
        text(d,(left+22,967),'Same box-center counter  ·  recorded predictions',14,MUTED)
    return cv2.cvtColor(np.asarray(image),cv2.COLOR_RGB2BGR)
