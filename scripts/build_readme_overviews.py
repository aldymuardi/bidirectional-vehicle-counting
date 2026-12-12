"""Rebuild the two README overview figures from archived, verified CSV rows.

Install the analysis extra, then use a new output directory:
python scripts/build_readme_overviews.py --output-root regenerated_readme
This helper does not execute a detector, tracker, counter, or GPU workload.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'docs/visuals'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-root',type=Path,required=True)
args=parser.parse_args()
BASE=args.output_root.expanduser().resolve()
BASE.mkdir(parents=True,exist_ok=False)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def table(name):
    with (ASSETS/'data'/name).open(encoding='utf-8-sig',newline='') as handle:
        return list(csv.DictReader(handle))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image

# Soft analytics theme. Text stays dark; pastel fills have darker outlines.
BG='#F5F7FB';INK='#25344D';MUTED='#66758C';GRID='#E8EDF4';BORDER='#E4EAF2'
TEAL='#58A99D';TEAL_EDGE='#3E8279';REFERENCE='#A9BBD3';REFERENCE_EDGE='#7D93B0'
VIOLET='#A8A9D7';VIOLET_EDGE='#7E80B6';SAND='#DCC092';SAND_EDGE='#AF8953'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':14,'text.color':INK,
    'axes.labelcolor':MUTED,'xtick.color':MUTED,'ytick.color':INK,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.spines.bottom':False,'axes.edgecolor':BORDER,'svg.fonttype':'none',
    'svg.hashsalt':'readme-soft-analytics-v2','figure.facecolor':BG,
    'axes.facecolor':'none','savefig.facecolor':BG})


def card(fig,x,y,width,height,fill='white',edge=BORDER,radius=.018):
    panel=FancyBboxPatch((x,y),width,height,
        boxstyle=f'round,pad=0,rounding_size={radius}',
        transform=fig.transFigure,facecolor=fill,edgecolor=edge,
        linewidth=.8,zorder=-10)
    fig.patches.append(panel)


def metric(fig,x,label,value,fill,accent):
    card(fig,x,.755,.282,.114,fill=fill,edge=fill,radius=.014)
    fig.text(x+.019,.839,label,fontsize=12.5,color=MUTED,weight='bold',va='center')
    fig.text(x+.019,.789,value,fontsize=27,color=accent,weight='bold',va='center')

all_counts=table('T01_Count_By_Clip.csv');all_runtime=table('T04_Runtime.csv')
clips=['TEST01','TEST02','TEST03']
counts=[next(r for r in all_counts if r['clip_id']==c and r['model_task']=='detect' and r['tracker']=='bytetrack') for c in clips]
runtime=[next(r for r in all_runtime if r['clip_id']==c and r['model_task']=='detect' and r['tracker']=='bytetrack') for c in clips]
reference=sum(int(r['IN_reference'])+int(r['OUT_reference']) for r in counts)
prediction=sum(int(r['IN_prediction'])+int(r['OUT_prediction']) for r in counts)
error=sum(abs(int(r[d+'_prediction'])-int(r[d+'_reference'])) for r in counts for d in ['IN','OUT'])
assert (reference,prediction,error)==(139,132,7)
records=[];layouts=[]
def save(fig,name,title,description,sources):
    fig.canvas.draw();renderer=fig.canvas.get_renderer();outside=[]
    for item in fig.findobj(matplotlib.text.Text):
        if not item.get_visible() or not item.get_text():continue
        box=item.get_window_extent(renderer)
        if box.x0 < -1 or box.y0 < -1 or box.x1 > fig.bbox.width+1 or box.y1 > fig.bbox.height+1:
            if item in [t for ax in fig.axes for t in ax.get_xticklabels()+ax.get_yticklabels()]:continue
            outside.append(item.get_text())
    assert not outside,(name,outside)
    layouts.append({'figure':name,'text_outside_canvas':outside})
    for ext in ['png','svg']:
        path=BASE/(name+'.'+ext)
        assert path.name.startswith('readme_'),path
        fig.savefig(path,dpi=180,metadata={'Date':None} if ext=='svg' else None)
        if ext=='svg':
            ET.register_namespace('','http://www.w3.org/2000/svg')
            tree=ET.parse(path);root=tree.getroot();root.set('role','img');root.set('aria-labelledby',name+'-title '+name+'-desc')
            t=ET.Element('{http://www.w3.org/2000/svg}title',id=name+'-title');t.text=title
            d=ET.Element('{http://www.w3.org/2000/svg}desc',id=name+'-desc');d.text=description
            root.insert(0,t);root.insert(1,d);tree.write(path,encoding='utf-8',xml_declaration=True)
        records.append({'id':name.upper(),'file':path.name,'bytes':path.stat().st_size,'sha256':digest(path),'caption_EN':title,'alt_text_EN':description,'sources':sources,'media_source_ids':[],'publication_status':'main_branch_presentation_update','style_version':'SOFT_ANALYTICS_V2','new_inference':False,'license_status':'Project-authored figure: AGPL-3.0-only; factual values are subject to DATA_NOTICE.md.'})
    plt.close(fig)

fig=plt.figure(figsize=(8.4,7.6))
fig.text(.055,.958,'COUNTING PERFORMANCE',fontsize=10.5,color=TEAL_EDGE,weight='bold')
fig.text(.055,.909,'Vehicle counts at a glance',fontsize=24,weight='bold')
fig.text(.055,.882,'YOLO26n + ByteTrack  ·  confirmed counting reference',fontsize=12.5,color=MUTED)
metric(fig,.055,'REFERENCE CROSSINGS',str(reference),'#EDF2FA','#536D94')
metric(fig,.359,'PREDICTED CROSSINGS',str(prediction),'#EAF5F1',TEAL_EDGE)
metric(fig,.663,'COUNT ERROR · WAPE',f'{error/reference*100:.2f}%','#F0EFF9','#7777A8')
legend=[Patch(facecolor=REFERENCE,edgecolor=REFERENCE_EDGE,linewidth=.8,label='Reference'),
    Patch(facecolor=TEAL,edgecolor=TEAL_EDGE,linewidth=.8,label='Prediction')]
fig.legend(handles=legend,loc='center left',bbox_to_anchor=(.055,.709),frameon=False,
    ncol=2,fontsize=12.5,handlelength=1.3,columnspacing=2.1)
card(fig,.045,.385,.91,.282)
card(fig,.045,.075,.91,.282)
axes=[fig.add_axes([.125,.433,.79,.174]),fig.add_axes([.125,.123,.79,.174])]
x=np.arange(3);width=.24
for ax,direction,header_y in zip(axes,['IN','OUT'],[.637,.327]):
    fig.text(.077,header_y,direction+' crossings',fontsize=15.5,weight='bold',va='center')
    actual=[int(r[direction+'_reference']) for r in counts]
    predicted=[int(r[direction+'_prediction']) for r in counts]
    ax.set_axisbelow(True);ax.yaxis.grid(True,color=GRID,linewidth=.7)
    a=ax.bar(x-width/2,actual,width,color=REFERENCE,edgecolor=REFERENCE_EDGE,linewidth=.6)
    b=ax.bar(x+width/2,predicted,width,color=TEAL,edgecolor=TEAL_EDGE,linewidth=.6)
    ax.bar_label(a,padding=4,fontsize=14.5,color=INK)
    ax.bar_label(b,padding=4,fontsize=14.5,color=INK)
    ax.set_ylim(0,56);ax.set_yticks([0,20,40]);ax.tick_params(axis='both',length=0,pad=7,labelsize=11.5)
    ax.set_xticks(x,clips,fontsize=13)
    ax.set_xlim(-.5,2.5)
fig.text(.055,.031,'Three 30-second clips  ·  reference uncertainty and K3 sensitivity described below',
    fontsize=10.1,color=MUTED)
count_description='Detection + ByteTrack only, three 30-second clips. IN reference/prediction: TEST01 4/4, TEST02 23/23, TEST03 45/45. OUT: TEST01 4/4, TEST02 17/16, TEST03 46/40. Confirmed total 139 reference versus 132 predicted; absolute count error 7, WAPE 5.04%. K3 alternative changes the reference to 140 and WAPE to 5.71%. Reference is limited and not independent annotation.'
save(fig,'readme_counting_overview_v2','Counting by direction: main application',count_description,['data/T01_Count_By_Clip.csv','readme_results_data.json'])

fig=plt.figure(figsize=(8.4,6.8))
fig.text(.055,.952,'PERFORMANCE OVERVIEW',fontsize=10.5,color=TEAL_EDGE,weight='bold')
fig.text(.055,.898,'From pipeline to delivered video',fontsize=23,weight='bold')
fig.text(.055,.863,'YOLO26n + ByteTrack  ·  Tesla T4  ·  3 repeats per clip',fontsize=12.5,color=MUTED)
series=[('Pipeline','pipeline',TEAL,TEAL_EDGE),('I/O loop','loop',VIOLET,VIOLET_EDGE),
    ('Delivered output','delivery',SAND,SAND_EDGE)]
legend=[Patch(facecolor=color,edgecolor=edge,linewidth=.8,label=label) for label,_,color,edge in series]
fig.legend(handles=legend,loc='center left',bbox_to_anchor=(.055,.800),frameon=False,
    ncol=3,fontsize=11.8,handlelength=1.2,columnspacing=1.5)
card(fig,.045,.085,.91,.645)
fig.text(.075,.700,'Mean frames per second',fontsize=12,color=MUTED)
fig.text(.925,.700,'Error bars: sample SD',fontsize=10.5,color=MUTED,ha='right')
ax=fig.add_axes([.195,.190,.725,.465])
y=np.arange(3);height=.165;maximum=0
for offset,(label,prefix,color,edge) in zip([-.21,0,.21],series):
    values=np.array([float(r[prefix+'_fps_mean']) for r in runtime])
    std=np.array([float(r[prefix+'_fps_sample_sd']) for r in runtime])
    maximum=max(maximum,float(max(values+std)))
    ax.barh(y+offset,values,height,color=color,edgecolor=edge,linewidth=.55,label=label,
        xerr=std,error_kw={'ecolor':INK,'capsize':2,'elinewidth':.85,'capthick':.85})
    for yi,value,sd in zip(y+offset,values,std):
        ax.text(value+sd+.70,yi,f'{value:.1f}',va='center',fontsize=13,color=INK,weight='medium')
ax.set_ylim(2.50,-.50)
ax.set_yticks(y,clips,fontsize=13)
ax.set_xlim(0,max(60,float(np.ceil((maximum+6)/10)*10)))
ax.set_xticks(np.arange(0,ax.get_xlim()[1]+1,20))
ax.set_xlabel('Frames per second',fontsize=12.5,labelpad=12)
ax.tick_params(axis='both',length=0,pad=10,labelsize=11.5)
ax.set_axisbelow(True);ax.xaxis.grid(True,color=GRID,linewidth=.7)
fig.text(.055,.049,'Archived measurements  ·  later light-UI rendering and GIF playback are separate',
    fontsize=10.1,color=MUTED)
runtime_description='Detection + ByteTrack on TEST01, TEST02 and TEST03. Bars show mean FPS and sample SD across three repeats in one T4 session. Pipeline includes model.track, adaptation, counting and basic view; I/O loop adds recorded I/O/export; delivered output also includes H.264 encoding. Later light-UI rendering and 30 FPS playback are separate. Different source resolutions and tensor shapes are retained in the data.'
save(fig,'readme_runtime_overview_v2','Recorded runtime of the main application',runtime_description,['data/T04_Runtime.csv','readme_results_data.json'])
write(BASE/'readme_results_data.json',{'scope':'README overview: detection + ByteTrack on TEST01/TEST02/TEST03 only. Segmentation/tracker comparisons remain in the full gallery.','source_files':{name:digest(ASSETS/'data'/name) for name in ['T01_Count_By_Clip.csv','T04_Runtime.csv']},'count_rows':counts,'runtime_rows':runtime,'confirmed_reference_total':reference,'predicted_total':prediction,'sum_absolute_count_error':error,'WAPE_pct':error/reference*100,'K3_alternative_reference_total':140,'K3_alternative_WAPE_pct':8/140*100,'new_inference':False})
write(BASE/'Overview_Figure_Records.json',records)
write(BASE/'Figure_Layout_Checks.json',layouts)
for name in ['readme_counting_overview_v2','readme_runtime_overview_v2']:
    with Image.open(BASE/(name+'.png')) as image:
        copy=image.copy();copy.thumbnail((420,1200));copy.save(BASE/(name+'_mobile.png'))
print(json.dumps({'new_chart_files':len(records),'counting_WAPE':error/reference*100,'all_source_rows_exact':True,'layout_checks_passed':len(layouts)}))
