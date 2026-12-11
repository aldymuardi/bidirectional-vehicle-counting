"""Build factual figures and saved-result media using shared project modules."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
import numpy as np
from PIL import Image, ImageDraw

from vehicle_counting.counter import BidirectionalCounter, Observation
from vehicle_counting.paths import resolve_ffmpeg
from vehicle_counting.replay import ReplayBundle
from vehicle_counting.rendering import light_ui as ui
from vehicle_counting.rendering.fonts import configure_fonts, get_font
from vehicle_counting.rendering.runner import render

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'docs/visuals/data'
BG='#F2F5F9'; INK='#203149'; MUTED='#536274'; TEAL='#168F83'; AMBER='#C28524'
VIOLET='#7662AD'; BLUE='#3876A2'; REFERENCE='#7A8798'; GRID='#DCE4ED'
ORIGINS={'TEST01':'HARRAS','TEST02':'GOTHENBURG','TEST03':'NIGHT'}


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rows(name):
    with (DATA/name).open(encoding='utf-8-sig',newline='') as handle:return list(csv.DictReader(handle))


class Builder:
    def __init__(self,args):
        self.args=args
        self.out=args.output_root.expanduser().resolve()
        if self.out.exists():raise FileExistsError('Use a new output directory; previous figures are not overwritten.')
        self.out.mkdir(parents=True)
        self.assets=args.assets_root.expanduser().resolve()
        self.bundle=ReplayBundle()
        self.bundle.verify()
        self.registry=[]
        self.layout_checks=[]
        configure_fonts(args.font_regular,args.font_bold)
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':17,'text.color':INK,
            'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':INK,'axes.spines.top':False,
            'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':GRID,
            'svg.fonttype':'none','figure.facecolor':BG,'axes.facecolor':'white','savefig.facecolor':BG})

    def register(self,path,identifier,caption,alt,sources=None,origins=None,details=None):
        row={'id':identifier,'file':path.name,'bytes':path.stat().st_size,'sha256':sha(path),
            'caption_EN':caption,'alt_text_EN':alt,'sources':sources or [],'media_source_ids':origins or [],
            'publication_status':'prepared_not_published','new_inference':False}
        if origins:row['media_license_policy']='Retain per-source attribution and applicable adaptation terms in VISUAL_CREDITS.md.'
        else:row['license_status']='Project-authored figure; final project/data declaration pending release stage.'
        if details:row.update(details)
        self.registry.append(row)

    def figure(self,fig,name,identifier,caption,alt,sources=None):
        fig.canvas.draw()
        renderer=fig.canvas.get_renderer()
        clipped=[]
        for item in fig.findobj(matplotlib.text.Text):
            if not item.get_visible() or not item.get_text():continue
            box=item.get_window_extent(renderer)
            if box.x0 < -2 or box.y0 < -2 or box.x1 > fig.bbox.width+2 or box.y1 > fig.bbox.height+2:
                # Tick objects outside the chosen data range are not drawn by the axis.
                if item in [t for ax in fig.axes for t in ax.get_xticklabels()+ax.get_yticklabels()]:continue
                clipped.append(item.get_text())
        self.layout_checks.append({'figure':name,'canvas_text_outside':clipped})
        for suffix in ['.png','.svg']:
            path=self.out/(name+suffix)
            fig.savefig(path,dpi=200,metadata={'Date':None} if suffix=='.svg' else None)
            if suffix=='.svg':
                ET.register_namespace('','http://www.w3.org/2000/svg')
                tree=ET.parse(path);root=tree.getroot()
                root.set('role','img');root.set('aria-labelledby',name+'-title '+name+'-desc')
                title=ET.Element('{http://www.w3.org/2000/svg}title',id=name+'-title');title.text=caption
                desc=ET.Element('{http://www.w3.org/2000/svg}desc',id=name+'-desc');desc.text=alt
                root.insert(0,title);root.insert(1,desc);tree.write(path,encoding='utf-8',xml_declaration=True)
            self.register(path,identifier,caption,alt,sources)
        plt.close(fig)

    def stills(self):
        scenes=[('TEST01',570,'Urban daylight'),('TEST02',270,'Daylight divided road'),('TEST03',360,'Night divided road')]
        for clip,frame,label in scenes:
            path=self.out/f'{clip.lower()}_saved_ui.png'
            spec=self.bundle.select(clip)[0]
            render(self.bundle,[spec],self.assets/f'inputs/{clip}.mp4',path,frame=frame,
                regular_font=self.args.font_regular,bold_font=self.args.font_bold)
            record=read(path.with_suffix('.png.json'));count=record['counts_at_end'][spec['run_id']]
            cap=f"{clip}: {label}; saved detection/ByteTrack R1 at zero-based frame {frame} ({frame/30:.2f} s), {count['IN']} IN / {count['OUT']} OUT accumulated from the source prefix."
            alt=f"Light application UI showing {label.lower()}, consistent class-colored boxes, active IN/OUT gate geometry and prefix counters {count['IN']} IN, {count['OUT']} OUT. This is a re-render of saved observations, not live inference."
            self.register(path,'VIS02',cap,alt,['packaged R1 tracks/events',f'inputs/{clip}.mp4'],[ORIGINS[clip]],
                {'clip_id':clip,'source_frame':frame,'source_time_s':frame/30,'counts_at_frame':count})
            image=Image.open(path).convert('RGB')
            card=Image.new('RGB',(720,700),BG);draw=ImageDraw.Draw(card)
            draw.rounded_rectangle((10,10,710,690),radius=20,fill='white')
            draw.text((26,26),label,font=get_font(36,True),fill=INK)
            draw.text((27,78),f'{clip} · R1 · frame {frame} · {frame/30:.2f} s',font=get_font(25),fill=MUTED)
            view=image.crop((28,194,1452,995)).resize((688,387),Image.Resampling.LANCZOS)
            card.paste(view,(16,126))
            draw.text((30,533),f"IN  {count['IN']}",font=get_font(46,True),fill=INK)
            draw.text((350,533),f"OUT  {count['OUT']}",font=get_font(46,True),fill=INK)
            draw.text((30,606),'Counts at this frame; source prefix included.',font=get_font(24),fill=MUTED)
            draw.text((30,643),'Recorded observations · no new inference',font=get_font(24),fill=MUTED)
            mobile=self.out/f'{clip.lower()}_scene_card.png';card.save(mobile)
            self.register(mobile,'VIS02',cap+' Mobile card crops the existing video viewport and restates its verified counters.',alt,
                [path.name,path.with_suffix('.png.json').name],[ORIGINS[clip]],{'mobile_summary':True,'counts_at_frame':count})
            if clip=='TEST01':
                hero=self.out/'readme_hero.png';shutil.copy2(path,hero)
                self.register(hero,'VIS01',cap,alt,[path.name],[ORIGINS[clip]],{'source_frame':frame,'counts_at_frame':count})

    def architecture(self):
        fig=plt.figure(figsize=(7.2,12.3));ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
        ax.text(.06,.965,'One observation stream',fontsize=26,weight='bold',va='top')
        ax.text(.06,.923,'Existing models · project counting · saved UI',fontsize=16,color=MUTED,va='top')
        nodes=[(.84,'Prepared source frame','Exact video; source coordinates',BLUE),
               (.70,'YOLO + selected tracker','Upstream detection or segmentation',BLUE),
               (.56,'Results adapter','Project: aligned boxes, IDs and classes',TEAL),
               (.42,'Finite-gate counter','Project: box-center crossing events',TEAL),
               (.28,'Stored observations + events','Tracks; counts; optional mask polygons',VIOLET),
               (.14,'Replay or offline UI','Verified saved results; PNG / MP4',AMBER)]
        for y,title,body,color in nodes:
            ax.add_patch(FancyBboxPatch((.075,y-.045),.81,.09,boxstyle='round,pad=0.009,rounding_size=0.014',facecolor='white',edgecolor=color,linewidth=2))
            ax.text(.105,y+.012,title,fontsize=21,weight='bold',va='center')
            ax.text(.105,y-.019,body,fontsize=15,color=MUTED,va='center')
        for (y,*_), (next_y,*__) in zip(nodes,nodes[1:]):
            ax.add_patch(FancyArrowPatch((.48,y-.057),(.48,next_y+.052),arrowstyle='-|>',mutation_scale=18,color=INK,lw=1.6))
        ax.plot([.90,.945,.945,.90],[.56,.56,.28,.28],color=VIOLET,lw=2,ls='--')
        ax.text(.920,.42,'Optional masks',fontsize=12,color=VIOLET,ha='center',va='center',rotation=90,backgroundcolor=BG)
        ax.text(.06,.035,'Masks bypass the counter. Replay reuses its box-center rule.',fontsize=14,color=MUTED)
        self.figure(fig,'architecture','VIS04','From source frame to reproducible saved-result inspection.',
            'A vertical six-stage flow: exact video, upstream YOLO/tracker, project Results adapter, finite-gate box-center counter, saved observations/events, replay or offline UI. A dashed mask path bypasses the counter.',
            ['src/vehicle_counting/adapter.py','src/vehicle_counting/counter.py','src/vehicle_counting/replay.py'])

    def counting_rule(self):
        config={'width':160,'height':100,'fps':30,'one_stream_per_track':True,'gates':[{'gate_id':'EXAMPLE_IN',
            'line_points':[[30,50],[110,50]],'direction_map':{'negative_to_positive':'IN'},
            'eligibility_polygons':{'IN':[[[20,40],[120,40],[120,60],[20,60]]]}}]}
        cases=[('Accepted crossing',(70,24),(70,76),True,'Strict side change; intersection inside gate.'),
            ('Outside the endpoints',(140,24),(140,76),False,'Crosses the extension, not the finite gate.'),
            ('Line contact only',(70,24),(70,50),False,'Reaching the line is not a strict crossing.'),
            ('Wrong configured direction',(70,76),(70,24),False,'Positive → negative is not this gate\'s IN flow.')]
        fig=plt.figure(figsize=(7.2,14.2));fig.text(.06,.97,'What produces an event?',fontsize=25,weight='bold',va='top')
        fig.text(.06,.935,'Schematic gate: configured − → + means IN',fontsize=17,color=MUTED)
        checks=[]
        for n,(title,p0,p1,accepted,note) in enumerate(cases):
            y=.72-n*.215
            ax=fig.add_axes([.12,y,.79,.135]);ax.set(xlim=(0,160),ylim=(100,0));ax.axis('off')
            ax.add_patch(Rectangle((20,40),100,20,color='#E7F1EE'))
            ax.plot([0,160],[50,50],ls=':',color=REFERENCE,lw=1)
            ax.plot([30,110],[50,50],color=TEAL,lw=4,marker='o',markersize=5)
            ax.add_patch(FancyArrowPatch(p0,p1,arrowstyle='-|>',mutation_scale=20,color=INK,lw=2))
            ax.plot(*p0,'o',color=BLUE,markersize=9);ax.plot(*p1,'s',color=AMBER,markersize=9)
            ax.text(p0[0]+6,p0[1]-4,'t0',fontsize=17);ax.text(p1[0]+6,p1[1]+7,'t1',fontsize=17)
            fig.text(.06,y+.165,('✓ ' if accepted else '× ')+title,fontsize=20,weight='bold',color=INK)
            fig.text(.06,y-.017,note,fontsize=15,color=MUTED)
            counter=BidirectionalCounter(config)
            counter.update(0,[Observation(1,p0)]);counter.update(1,[Observation(1,p1)])
            assert bool(counter.events)==accepted
            checks.append({'case':title,'expected_event':accepted,'actual_events':len(counter.events),'rejections':counter.rejections})
        fig.text(.06,.027,'Illustrative coordinates. Actual gate signs\nand regions are clip-specific.',fontsize=14,color=MUTED)
        write(self.out/'counting_rule_checks.json',{'schematic_only':True,'same_frozen_counter':True,'cases':checks})
        self.figure(fig,'counting_rule','VIS05','Four finite-gate decisions verified using the unchanged counter.',
            'Four schematic trajectories: accepted directed crossing, rejected crossing beyond the gate endpoints, rejected line contact without side change, and rejected reverse direction. Eligibility band and t0/t1 centers are visible.',
            ['src/vehicle_counting/counter.py','counting_rule_checks.json'])

    def count_chart(self):
        values=rows('T01_Count_By_Clip.csv')
        fig=plt.figure(figsize=(7.2,10.8))
        fig.text(.07,.968,'Where counts differ',fontsize=26,weight='bold',va='top')
        fig.text(.07,.917,'Detection · three clips · confirmed reference 139',fontsize=15,color=MUTED)
        colors=[REFERENCE,TEAL,VIOLET];labels=['Reference','ByteTrack','BoT-SORT']
        handles=[];plot_rows=[]
        for i,clip in enumerate(['TEST01','TEST02','TEST03']):
            subset=[r for r in values if r['clip_id']==clip and r['model_task']=='detect']
            byte=next(r for r in subset if r['tracker']=='bytetrack');bot=next(r for r in subset if r['tracker']=='botsort')
            ax=fig.add_axes([.21,.635-.255*i,.72,.17])
            for j,(label,color) in enumerate(zip(labels,colors)):
                counts=[int(byte[d+'_reference']) if j==0 else int((byte if j==1 else bot)[d+'_prediction']) for d in ['IN','OUT']]
                bars=ax.barh(np.arange(2)+(j-1)*.23,counts,height=.20,color=color)
                if i==0:handles.append(bars[0])
                for bar,value in zip(bars,counts):
                    ax.text(value+.65,bar.get_y()+bar.get_height()/2,str(value),va='center',fontsize=17,weight='bold')
                plot_rows.append({'clip_id':clip,'series':label,'IN':counts[0],'OUT':counts[1]})
            ax.set(yticks=[0,1],yticklabels=['IN','OUT'],xlim=(0,58),xticks=[0,20,40]);ax.invert_yaxis()
            ax.tick_params(axis='y',length=0,labelsize=20);ax.tick_params(axis='x',labelsize=14)
            ax.grid(axis='x',color=GRID,alpha=.6);ax.set_axisbelow(True)
            ax.set_title(clip,loc='left',fontsize=20,weight='bold',pad=10)
            if i==2:ax.set_xlabel('Vehicle count',fontsize=17)
        fig.legend(handles,labels,loc='upper left',bbox_to_anchor=(.055,.89),ncol=3,frameon=False,fontsize=13)
        fig.text(.07,.048,'R1 after repeat equality checks. Aggregate agreement',fontsize=14,color=MUTED)
        fig.text(.07,.022,'does not establish event-level or class accuracy.',fontsize=14,color=MUTED)
        write(self.out/'count_by_clip_plot_data.json',plot_rows)
        self.figure(fig,'count_by_clip','VIS06','Detection-only counts by clip and direction, compared with the confirmed reference.',
            'Three clip panels show reference, ByteTrack and BoT-SORT counts. TEST01: all 4 IN/4 OUT. TEST02: reference 23/17, both predictions 23/16. TEST03: reference 45/46, ByteTrack 45/40, BoT-SORT 44/41.',
            ['data/T01_Count_By_Clip.csv','count_by_clip_plot_data.json'])

    def matched_chart(self):
        data=[r for r in rows('T03_Matched_Segmentation.csv') if r['tracker']=='bytetrack']
        fig=plt.figure(figsize=(7.2,7.6));ax=fig.add_axes([.17,.23,.77,.51])
        fig.text(.07,.957,'Higher count error with\nthe segmentation model',fontsize=25,weight='bold',va='top')
        fig.text(.07,.807,'TEST01 + TEST03 · ByteTrack · same box-center rule',fontsize=14,color=MUTED)
        handles=[]
        for j,(scenario,label,color) in enumerate([('confirmed_only','Confirmed · n=99',TEAL),('K3_included','K3 included · n=100',AMBER)]):
            selected=[next(r for r in data if r['scenario']==scenario and r['model_task']==task) for task in ['detect','segment']]
            values=[float(r['WAPE_pct']) for r in selected]
            bars=ax.bar(np.arange(2)+(j-.5)*.34,values,width=.30,color=color)
            handles.append(bars[0])
            for bar,value in zip(bars,values):ax.text(bar.get_x()+bar.get_width()/2,value+.35,f'{value:.2f}%',ha='center',fontsize=16,weight='bold')
        ax.set(xticks=[0,1],xticklabels=['YOLO26n\ndetection','YOLO26n-seg\nsegmentation'],ylim=(0,17),yticks=[0,5,10,15])
        ax.set_ylabel('WAPE (%)',fontsize=19);ax.tick_params(axis='x',length=0,labelsize=17)
        ax.grid(axis='y',color=GRID);ax.set_axisbelow(True)
        fig.legend(handles,['Confirmed · n=99','K3 included · n=100'],loc='upper left',bbox_to_anchor=(.13,.135),frameon=False,fontsize=14,ncol=1)
        fig.text(.07,.021,'Different checkpoints; limited, non-independent reference.',fontsize=14,color=MUTED)
        self.figure(fig,'matched_segmentation','VIS07','Matched two-clip WAPE under confirmed-only and K3-included references.',
            'For TEST01 and TEST03 with ByteTrack, detection WAPE is 6.06% against 99 confirmed vehicles and 7.00% when K3 raises the reference to 100. Segmentation is 13.13% and 14.00%, respectively. Both use box centers and different weights.',
            ['data/T03_Matched_Segmentation.csv'])

    def runtime_chart(self):
        data=rows('T04_Runtime.csv');order={'bytetrack':0,'botsort':1}
        data=sorted(data,key=lambda r:(r['clip_id'],r['model_task']=='segment',order[r['tracker']]))
        fig=plt.figure(figsize=(7.2,15.8))
        fig.text(.06,.975,'Speed depends on\nwhat the timer includes',fontsize=25,weight='bold',va='top')
        fig.text(.06,.915,'Mean FPS ± sample SD · three repeats · one T4',fontsize=15,color=MUTED)
        fig.text(.06,.889,'01/02/03 = clips · det/seg = task · Byte/BoT = tracker',fontsize=11,color=MUTED)
        for i,(metric,title,color) in enumerate([('pipeline','Pipeline',TEAL),('loop','I/O loop',BLUE),('delivery','H.264 delivery',AMBER)]):
            ax=fig.add_axes([.41,.65-i*.27,.53,.205]);v=np.array([float(r[f'{metric}_fps_mean']) for r in data]);sd=np.array([float(r[f'{metric}_fps_sample_sd']) for r in data])
            ax.barh(range(len(data)),v,xerr=sd,color=color,height=.65,error_kw={'ecolor':INK,'capsize':2,'elinewidth':1})
            labels=[f"{r['clip_id'][-2:]} · {'seg' if r['model_task']=='segment' else 'det'} · {'Byte' if r['tracker']=='bytetrack' else 'BoT'}" for r in data]
            ax.set(yticks=range(len(data)),yticklabels=labels,xlim=(0,64),xticks=[0,20,40,60]);ax.invert_yaxis()
            ax.tick_params(axis='y',length=0,labelsize=14);ax.tick_params(axis='x',labelsize=14)
            for n,value in enumerate(v):ax.text(value+sd[n]+1.2,n,f'{value:.1f}',fontsize=13,va='center')
            ax.set_title(title,loc='left',fontsize=22,weight='bold',pad=12);ax.grid(axis='x',color=GRID,alpha=.5);ax.set_axisbelow(True)
            if i==2:ax.set_xlabel('Frames / elapsed second',fontsize=16)
        fig.text(.06,.052,'Pipeline: model.track + adapter + count + basic view.',fontsize=14,color=MUTED)
        fig.text(.06,.033,'Loop adds I/O and mask export; delivery adds encoding.',fontsize=14,color=MUTED)
        fig.text(.06,.014,'Source resolution/tensor shapes differ. Playback is separate.',fontsize=14,color=MUTED)
        self.figure(fig,'runtime_boundaries','VIS08','Three timer boundaries for the same eight frozen conditions.',
            'Three horizontal-bar panels show mean pipeline, loop and delivered-output FPS with sample-SD error bars across three repeats in one T4 session. Different clip resolutions and actual tensor shapes are retained. Delivery includes H.264 encoding; later polished UI and 30 FPS playback are separate.',
            ['data/T04_Runtime.csv'])

    def night_case(self):
        detection=self.bundle.select('TEST03','detect','bytetrack')[0]
        segmentation=self.bundle.select('TEST03','segment','bytetrack')[0]
        track_rows={task:list(self.bundle.rows(spec)) for task,spec in [('detect',detection),('segment',segmentation)]}
        event=next(e for e in self.bundle.events(detection) if e['track_id']==8 and e['direction']=='IN')
        assert event['frame_before']==43 and event['frame_after']==44
        first=next(row for row in track_rows['segment'] if 28 in row['ids'])
        assert first['frame']==49
        position=first['ids'].index(28);box=first['boxes_xyxy'][position]
        center=[(box[0]+box[2])/2,(box[1]+box[3])/2]
        assert abs(center[1]-795.7528381347656)<1e-8
        assert not any(e['track_id']==28 for e in self.bundle.events(segmentation))
        source=self.assets/'inputs/TEST03.mp4'
        card=Image.new('RGB',(900,2250),BG);draw=ImageDraw.Draw(card)
        draw.text((24,24),'A track can start too late',font=get_font(38,True),fill=INK)
        draw.text((26,80),'N05 · night scene · ByteTrack · R1',font=get_font(27),fill=MUTED)
        panel_specs=[('detect',detection,44,132,'Detection: observed crossing','ID 8 · frame 43 to 44 · IN event'),
                     ('segment',segmentation,49,1140,'Segmentation: first ID observation','ID 28 · center y=795.75; gate y=760')]
        for task,spec,frame,top,title,footer in panel_specs:
            draw.rounded_rectangle((15,top,885,top+986),radius=18,fill='white')
            draw.text((30,top+18),title,font=get_font(31,True),fill=INK)
            draw.text((30,top+66),f'Zero-based frame {frame} · {frame/30:.2f} s',font=get_font(27),fill=MUTED)
            run=ui.Run(self.bundle,spec,source,self.assets/'masks/TEST03_mask_geometry.jsonl.gz' if task=='segment' else None)
            for n in range(frame+1):run.advance(n)
            capture=cv2.VideoCapture(str(source));capture.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,raw=capture.read();capture.release()
            assert ok
            annotated,_=ui.annotated_image(raw,run,frame,1920,1080)
            # Crop the same native-pixel region in both methods; overlays are preserved.
            cropped=annotated[567:994,802:1257]
            photo=Image.fromarray(cv2.cvtColor(cropped,cv2.COLOR_BGR2RGB)).resize((848,796),Image.Resampling.LANCZOS)
            card.paste(photo,(26,top+116))
            draw.text((30,top+930),footer,font=get_font(28),fill=INK)
        draw.text((26,2154),'Different source frames; qualitative comparison.',font=get_font(27),fill=INK)
        draw.text((26,2195),'Visual association is not identity ground truth.',font=get_font(27),fill=MUTED)
        path=self.out/'night_failure_n05.png';card.save(path)
        evidence={'case_id':'N05_IN_BYTE_8','clip_id':'TEST03','detection_event':event,
            'segmentation_track_first_frame':49,'segmentation_track_id':28,'segmentation_first_center':center,
            'gate_y':760,'segmentation_track_has_event':False,'crop_source_xyxy':[802,567,1257,994],
            'displayed_source_frames':[44,49],'displayed_source_times_s':[44/30,49/30],
            'same_frame_comparison':False,'independent_identity_ground_truth':False,'exhaustive_FN_assignment':False,
            'model_checkpoints_differ':True,'counting_anchor':'bbox center','new_inference':False}
        write(self.out/'night_failure_n05_evidence.json',evidence)
        self.register(path,'VIS09','N05: detection ID 8 crosses at f44 (1.47 s); segmentation ID 28 first appears at f49 (1.63 s), already beyond the IN gate. These are different source frames.',
            'Two vertically stacked crops from the same night-camera region. Top: detection box/ID 8 at its frame-44 IN event. Bottom: segmentation ID 28 first observed at frame 49 with center y 795.75 beyond gate y 760. Polygons do not change box-center counting. Visual association is not independent identity truth.',
            ['packaged TEST03 R1 tracks/events','masks/TEST03_mask_geometry.jsonl.gz','night_failure_n05_evidence.json'],['NIGHT'])

    def demo(self):
        executable=resolve_ffmpeg(self.args.ffmpeg)
        work=self.out/'render_work';work.mkdir()
        selections=[('TEST01',540,659),('TEST02',240,359),('TEST03',330,449)]
        segments=[];timeline=[];master_frame=0
        for clip,start,end in selections:
            spec=self.bundle.select(clip)[0];path=work/(clip+'.mp4')
            render(self.bundle,[spec],self.assets/f'inputs/{clip}.mp4',path,start_frame=start,end_frame=end,
                ffmpeg=executable,regular_font=self.args.font_regular,bold_font=self.args.font_bold)
            sidecar=read(path.with_suffix('.mp4.json'))
            capture=cv2.VideoCapture(str(path));hashes=[]
            while True:
                ok,frame=capture.read()
                if not ok:break
                hashes.append(hashlib.sha256(frame.tobytes()).hexdigest())
            capture.release()
            assert len(hashes)==120
            segments.append({'clip_id':clip,'source_start_frame':start,'source_end_frame_inclusive':end,
                'master_frame_range_inclusive':[master_frame,master_frame+119],
                'source_time_interval_s':[start/30,(end+1)/30],'run_id':spec['run_id'],
                'encoded_segment_sha256':sha(path),'source_hashes':sidecar['source_hashes'],
                'start_counts':sidecar['states'][0]['runs'][spec['run_id']],
                'end_counts':sidecar['counts_at_end'][spec['run_id']]})
            for i,state in enumerate(sidecar['states']):
                timeline.append({'master_frame':master_frame+i,'clip_id':clip,'source_frame':state['source_frame'],
                    'counts':{key:state['runs'][spec['run_id']][key] for key in ['IN','OUT']},'decoded_frame_sha256':hashes[i]})
            master_frame+=120
        concat=work/'concat.txt';concat.write_text('\n'.join("file '"+clip+".mp4'" for clip,_,_ in selections)+'\n',encoding='utf-8')
        destination=self.out/'demo_preview.mp4'
        subprocess.run([str(executable),'-hide_banner','-loglevel','error','-n','-f','concat','-safe','1','-i',str(concat),
            '-c','copy','-an','-map_metadata','-1','-movflags','+faststart',str(destination)],check=True)
        capture=cv2.VideoCapture(str(destination));n=0;fps=capture.get(cv2.CAP_PROP_FPS)
        while True:
            ok,frame=capture.read()
            if not ok:break
            assert frame.shape[:2]==(1080,1920)
            assert hashlib.sha256(frame.tobytes()).hexdigest()==timeline[n]['decoded_frame_sha256']
            n+=1
        capture.release();assert n==360 and fps==30
        # Only remove this newly created, verified, bounded scratch directory.
        target=work.resolve();assert target.is_relative_to(self.out) and target.name=='render_work' and target!=self.out
        shutil.rmtree(target)
        write(self.out/'demo_preview_timeline.json',{'frames':360,'duration_s':12,'playback_fps':30,'audio':False,
            'segments':segments,'states':timeline,'all_decoded_frames_match_source_segments':True,
            'new_inference':False,'benchmark_measurement':False,'frame_dropping_or_speed_change':False})
        self.register(destination,'VIS03','Twelve-second saved-result montage: four seconds each of TEST01, TEST02 and TEST03, with source-prefix counters and 30 FPS playback. No new inference or throughput measurement.',
            'A silent three-scene montage with hard cuts at 4 and 8 seconds. Each light UI identifies its source clip, source time, active IN/OUT gates, vehicle boxes and saved count state. Counts belong to each scene and must not be added across the cut.',
            ['demo_preview_timeline.json','packaged R1 tracks/events'],['HARRAS','GOTHENBURG','NIGHT'],
            {'duration_s':12,'frames':360,'playback_fps':30,'audio':False,'adaptation_license':'CC-BY-SA-3.0; retain all component credits.'})

    def finish(self):
        write(self.out/'figure_layout_checks.json',{'canvas_text_checks':self.layout_checks,'not_a_screen_reader_or_WCAG_conformance_certification':True})
        write(self.out/'asset_registry.json',{'version':'GH04_VISUAL_ASSETS_V1','date':'2026-12-12',
            'source_execution':'20261210_153541_178be1','counting_anchor':'bbox center in both model tasks',
            'new_inference':False,'published':False,'assets':self.registry})
        print(json.dumps({'assets':len(self.registry),'output_directory':str(self.out),
            'figures_with_text_outside_canvas':[r for r in self.layout_checks if r['canvas_text_outside']],
            'new_inference':False,'demo_included':self.args.include_demo}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets-root',type=Path,required=True,help='Verified exact videos and optional mask logs, using the registered logical paths.')
    parser.add_argument('--output-root',type=Path,required=True,help='New directory for regenerated figures.')
    parser.add_argument('--include-demo',action='store_true',help='Explicitly render the 12-second saved-result montage; no inference.')
    parser.add_argument('--ffmpeg',type=Path)
    parser.add_argument('--font-regular',type=Path)
    parser.add_argument('--font-bold',type=Path)
    args=parser.parse_args();builder=Builder(args)
    builder.stills();builder.architecture();builder.counting_rule();builder.count_chart();builder.matched_chart();builder.runtime_chart();builder.night_case()
    if args.include_demo:builder.demo()
    builder.finish()


if __name__=='__main__':main()
