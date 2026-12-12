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
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image

BG='#F2F5F9';INK='#203149';MUTED='#536274';GRID='#DCE4ED'
TEAL='#168F83';REFERENCE='#8695AA';BLUE='#3876A2';AMBER='#C28524'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':14,'text.color':INK,
    'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':MUTED,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.edgecolor':GRID,'svg.fonttype':'none','figure.facecolor':BG,
    'axes.facecolor':'white','savefig.facecolor':BG})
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
        records.append({'id':name.upper(),'file':path.name,'bytes':path.stat().st_size,'sha256':digest(path),'caption_EN':title,'alt_text_EN':description,'sources':sources,'media_source_ids':[],'publication_status':'main_branch_presentation_update','new_inference':False,'license_status':'Project-authored figure: AGPL-3.0-only; factual values are subject to DATA_NOTICE.md.'})
    plt.close(fig)

fig,axes=plt.subplots(2,1,figsize=(7.8,6.7),sharex=True,gridspec_kw={'hspace':.38})
fig.subplots_adjust(left=.10,right=.97,top=.70,bottom=.10)
fig.text(.06,.955,'Counting across three traffic clips',fontsize=21,weight='bold',va='top')
fig.text(.06,.895,'139 reference  ·  132 predicted  ·  5.04% WAPE',fontsize=16,color=TEAL,weight='bold',va='top')
x=np.arange(3);width=.28
for ax,direction in zip(axes,['IN','OUT']):
    actual=[int(r[direction+'_reference']) for r in counts]
    predicted=[int(r[direction+'_prediction']) for r in counts]
    ax.set_axisbelow(True);ax.yaxis.grid(True,color=GRID,linewidth=.7);ax.spines['bottom'].set_visible(False)
    a=ax.bar(x-width/2,actual,width,color=REFERENCE,label='Reference')
    b=ax.bar(x+width/2,predicted,width,color=TEAL,label='YOLO26n + ByteTrack')
    ax.bar_label(a,padding=3,fontsize=15,color=INK);ax.bar_label(b,padding=3,fontsize=15,color=INK)
    ax.set_ylim(0,56);ax.set_yticks([0,20,40]);ax.tick_params(axis='both',length=0)
    ax.set_title(direction+' crossings',loc='left',fontsize=16,weight='bold',pad=12)
    ax.set_xticks(x,clips,fontsize=15)
    ax.tick_params(labelbottom=True)
handles,labels=axes[0].get_legend_handles_labels()
fig.legend(handles,labels,loc='upper left',bbox_to_anchor=(.055,.855),frameon=False,ncol=2,fontsize=13)
count_description='Detection + ByteTrack only, three 30-second clips. IN reference/prediction: TEST01 4/4, TEST02 23/23, TEST03 45/45. OUT: TEST01 4/4, TEST02 17/16, TEST03 46/40. Confirmed total 139 reference versus 132 predicted; absolute count error 7, WAPE 5.04%. K3 alternative changes the reference to 140 and WAPE to 5.71%. Reference is limited and not independent annotation.'
save(fig,'readme_counting_overview','Counting by direction: main application',count_description,['data/T01_Count_By_Clip.csv','readme_results_data.json'])

fig,ax=plt.subplots(figsize=(7.8,5.5))
fig.subplots_adjust(left=.19,right=.94,top=.73,bottom=.16)
fig.text(.06,.955,'Execution speed by measurement boundary',fontsize=20,weight='bold',va='top')
fig.text(.06,.89,'YOLO26n + ByteTrack  ·  one Tesla T4 session',fontsize=15,color=MUTED,va='top')
y=np.arange(3);height=.21;maximum=0
for offset,(label,prefix,color) in zip([-.23,0,.23],[('Pipeline','pipeline',TEAL),('I/O loop','loop',BLUE),('Delivered output','delivery',AMBER)]):
    values=np.array([float(r[prefix+'_fps_mean']) for r in runtime]);std=np.array([float(r[prefix+'_fps_sample_sd']) for r in runtime])
    maximum=max(maximum,float(max(values+std)))
    bars=ax.barh(y+offset,values,height,color=color,label=label,xerr=std,error_kw={'ecolor':INK,'capsize':2,'elinewidth':1})
    for yi,value,sd in zip(y+offset,values,std):ax.text(value+sd+.45,yi,f'{value:.1f}',va='center',fontsize=13,color=INK)
ax.set_yticks(y,clips,fontsize=15);ax.invert_yaxis();ax.set_xlim(0,maximum*1.20)
ax.set_xlabel('Frames per second',fontsize=15,labelpad=10);ax.tick_params(axis='both',length=0)
ax.set_axisbelow(True);ax.xaxis.grid(True,color=GRID,linewidth=.7);ax.spines['bottom'].set_visible(False)
fig.legend(*ax.get_legend_handles_labels(),loc='upper left',bbox_to_anchor=(.055,.845),frameon=False,ncol=3,fontsize=12.5,columnspacing=1.2,handlelength=1.2)
runtime_description='Detection + ByteTrack on TEST01, TEST02 and TEST03. Bars show mean FPS and sample SD across three repeats in one T4 session. Pipeline includes model.track, adaptation, counting and basic view; I/O loop adds recorded I/O/export; delivered output also includes H.264 encoding. Later light-UI rendering and 30 FPS playback are separate. Different source resolutions and tensor shapes are retained in the data.'
save(fig,'readme_runtime_overview','Recorded runtime of the main application',runtime_description,['data/T04_Runtime.csv','readme_results_data.json'])
write(BASE/'readme_results_data.json',{'scope':'README overview: detection + ByteTrack on TEST01/TEST02/TEST03 only. Segmentation/tracker comparisons remain in the full gallery.','source_files':{name:digest(ASSETS/'data'/name) for name in ['T01_Count_By_Clip.csv','T04_Runtime.csv']},'count_rows':counts,'runtime_rows':runtime,'confirmed_reference_total':reference,'predicted_total':prediction,'sum_absolute_count_error':error,'WAPE_pct':error/reference*100,'K3_alternative_reference_total':140,'K3_alternative_WAPE_pct':8/140*100,'new_inference':False})
write(BASE/'Overview_Figure_Records.json',records)
write(BASE/'Figure_Layout_Checks.json',layouts)
for name in ['readme_counting_overview','readme_runtime_overview']:
    with Image.open(BASE/(name+'.png')) as image:
        copy=image.copy();copy.thumbnail((420,1200));copy.save(BASE/(name+'_mobile.png'))
print(json.dumps({'new_chart_files':len(records),'counting_WAPE':error/reference*100,'all_source_rows_exact':True,'layout_checks_passed':len(layouts)}))
