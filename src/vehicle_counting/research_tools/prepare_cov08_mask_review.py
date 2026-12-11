# GH.02: workspace globals are configured by vehicle_counting.support before execution.
# Historical Turkish output templates are retained as analytical source, not current public docs.
"""Prepare paired source/mask evidence for the COV.08 role decision.

Samples and crops are specified before review. No inference or new labels.
"""
import gzip
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from vehicle_counting.rendering.fonts import get_font

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'COV08_Decision_V1'
CORE=HERE/'COV04_GPU_Validation/verified_core'
DATA=HERE/'COV05_Audit/downloaded_results'
CASES=[
 {'id':'M01_CITY_VEHICLES','clip':'TEST01','frames':[440,450,460],
  'crop':[400,570,1640,960],'title':'Şehir: ayrı araçların görünür sınırları'},
 {'id':'M02_CITY_BUS','clip':'TEST01','frames':[870,885,899],
  'crop':[250,575,1000,1080],'title':'Şehir: yaklaşan otobüs ve kısmi örtüşme'},
 {'id':'M03_NIGHT_NEAR','clip':'TEST03','frames':[449,450,451],
  'crop':[600,600,1250,1080],'title':'Gece: yakın araçlar ve parlak farlar'},
 {'id':'M04_NIGHT_OVERLAP','clip':'TEST03','frames':[342,351,360],
  'crop':[1020,430,1492,778],'title':'Gece: komşu araçlar ve track sonlanması'},
 {'id':'M05_NIGHT_MISSING','clip':'TEST03','frames':[98,107,116],
  'crop':[992,567,1507,986],'title':'Gece: görünür araç için dönen gözlem eksikliği'},
 {'id':'M06_NIGHT_END','clip':'TEST03','frames':[882,890,899],
  'crop':[1090,410,1920,780],'title':'Gece: klip sonu, komşu araçlar ve K3 sınırı'}]


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ft(size):return get_font(size)
def put(d,xy,value,size=20,color='#203149'):d.text(xy,value,font=ft(size),fill=color)


def fit(source,width,height):
    image=Image.fromarray(cv2.cvtColor(source,cv2.COLOR_BGR2RGB))
    scale=min(width/image.width,height/image.height)
    image=image.resize((round(image.width*scale),round(image.height*scale)),Image.Resampling.LANCZOS)
    canvas=Image.new('RGB',(width,height),'#F3F6FA')
    canvas.paste(image,((width-image.width)//2,(height-image.height)//2))
    return canvas


def main():
    (OUT/'mask_review').mkdir(parents=True,exist_ok=True)
    palette=read(HERE/'Class_Color_Palette_V1.json')['classes']
    colors={int(k):tuple(reversed(bytes.fromhex(v['hex'][1:]))) for k,v in palette.items()}
    provenance={};all_records=[]
    for clip in ['TEST01','TEST03']:
        run=f'BIDIR_{clip}_segment_bytetrack_R1';folder=CORE/'results'/run
        summary=read(folder/'summary.json');checks=read(folder/'checksums.json')
        mask_path=DATA/run/'mask_geometry.jsonl.gz';track_path=DATA/run/'tracked_boxes.jsonl'
        video=ROOT/f'outputs/Odev3_P3_Data/clips/{clip}.mp4'
        assert sha(mask_path)==checks[mask_path.name] and sha(track_path)==checks[track_path.name]
        assert sha(video)==summary['input_sha256']
        for p in [mask_path,track_path,video,folder/'summary.json',folder/'checksums.json']:
            provenance[p.relative_to(ROOT).as_posix()]=sha(p)
        with gzip.open(mask_path,'rt') as handle:masks=[json.loads(line) for line in handle]
        tracks=[json.loads(line) for line in track_path.read_text().splitlines()]
        selected=[c for c in CASES if c['clip']==clip]
        wanted={i for c in selected for i in c['frames']};raws={}
        cap=cv2.VideoCapture(str(video));assert cap.isOpened()
        for index in range(max(wanted)+1):
            ok,frame=cap.read();assert ok
            if index in wanted:raws[index]=frame.copy()
        cap.release()
        for case in selected:
            x0,y0,x1,y1=case['crop'];overlays={};objects={}
            for i in case['frames']:
                row=tracks[i];mask=masks[i];assert row['frame']==mask['frame']==i
                assert len(row['ids'])==len(mask['objects'])
                raw=raws[i];image=raw.copy();layer=raw.copy();near=[]
                for j,obj in enumerate(mask['objects']):
                    assert obj['track_id']==row['ids'][j] and obj['class_id']==row['classes'][j]
                    assert obj['object_index']==j and obj['box_xyxy']==row['boxes_xyxy'][j]
                    polygon=np.rint(obj['polygon_xy']).astype(np.int32)
                    cv2.fillPoly(layer,[polygon],colors[obj['class_id']],lineType=cv2.LINE_AA)
                    bx0,by0,bx1,by1=obj['box_xyxy']
                    if bx1>=x0 and bx0<=x1 and by1>=y0 and by0<=y1:
                        near.append({'track_id':obj['track_id'],'class_id':obj['class_id'],
                                     'polygon_vertices':len(polygon),'confidence':obj['confidence']})
                cv2.addWeighted(layer,.32,image,.68,0,dst=image)
                for obj in mask['objects']:
                    polygon=np.rint(obj['polygon_xy']).astype(np.int32)
                    cv2.polylines(image,[polygon],True,colors[obj['class_id']],2,cv2.LINE_AA)
                    a,b,c,d=map(round,obj['box_xyxy']);cv2.rectangle(image,(a,b),(c,d),(220,225,232),1)
                    cv2.putText(image,f"#{obj['track_id']}",(a,max(14,b-7)),cv2.FONT_HERSHEY_SIMPLEX,.48,
                                colors[obj['class_id']],1,cv2.LINE_AA)
                overlays[i]=image[y0:y1,x0:x1];objects[str(i)]=near
            middle=case['frames'][1]
            board=Image.new('RGB',(1664,940),'white');d=ImageDraw.Draw(board)
            put(d,(24,12),case['id']+'  |  '+case['title'],25)
            put(d,(24,49),f'{run}  ·  ana kare {middle} ({middle/30:.2f} sn)  ·  kaynak parlaklığı korunur',17,'#65758A')
            put(d,(24,84),'Ham kaynak',20);put(d,(850,84),'Kayıtlı poligon + kutu/ID',20)
            board.paste(fit(raws[middle][y0:y1,x0:x1],800,420),(24,120))
            board.paste(fit(overlays[middle],800,420),(850,120))
            put(d,(24,553),'Zamansal örnekler · aynı kırpma, kaydedilmiş gözlemler',20)
            for x,i in zip([24,575,1126],case['frames']):
                put(d,(x,592),f'Kare {i}  ·  {i/30:.2f} sn',17)
                board.paste(fit(overlays[i],520,270),(x,625))
            put(d,(24,907),'Nitel görsel inceleme: piksel ground truth, maske IoU veya bağımsız anotasyon değildir.',16,'#65758A')
            path=OUT/'mask_review'/(case['id']+'.jpg');board.save(path,quality=94)
            all_records.append(case|{'run_id':run,'board':path.relative_to(OUT).as_posix(),
                                      'board_sha256':sha(path),'visible_returned_objects_intersecting_crop':objects})
    source_files=['COV06_Analysis/segmentation_comparison.json','COV06_Analysis/bidirectional_count_analysis.json',
        'COV06_Analysis/bidirectional_runtime_analysis.json','COV06_Analysis/COV06_Analysis_Audit.json',
        'COV05_Audit/COV05_Audit_Summary.json','COV05_Audit/Visual_Case_Review_Ledger.json',
        'COV05_Audit/bidirectional_integrity_audit.json','COV07_Light_UI_V1/COV07_Presentation_Audit.json',
        'COV07_Light_UI_V1/COV07_Visual_Review.json','COV07_Drive_Upload_Receipt.json']
    for relative in source_files:
        path=HERE/relative;provenance[path.relative_to(ROOT).as_posix()]=sha(path)
    (OUT/'Mask_Review_Sampling.json').write_text(json.dumps({'version':'COV08_MASK_REVIEW_SAMPLING_V1',
        'selection_policy':'Fixed city/night examples plus COV05 failure windows; R1 fixed, not best-repeat selection.',
        'cases':all_records,'unique_source_frame_positions':sum(len(c['frames']) for c in CASES),
        'mask_ground_truth_available':False,'new_inference':False,'source_brightness_modified':False,
        'repeated_outputs_not_independent_scenes':True},indent=2)+'\n',encoding='utf-8')
    (OUT/'Source_Provenance.json').write_text(json.dumps({'files':provenance},indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'review_boards':len(all_records),'source_frame_positions':18,'source_files_hashed':len(provenance)},indent=2))


if __name__=='__main__':main()
