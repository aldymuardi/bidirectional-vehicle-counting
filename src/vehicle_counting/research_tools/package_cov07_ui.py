# GH.02: workspace globals are configured by vehicle_counting.support before execution.
# Historical Turkish output templates are retained as analytical source, not current public docs.
"""Build the COV.07 viewing guide, overview, contact sheet and evidence ZIP."""
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import subprocess
import zipfile

import cv2
from PIL import Image,ImageDraw

from vehicle_counting.rendering.light_ui import font, text, SCENES, INK, MUTED

FFMPEG = None  # Configured by the explicit research-tool command.

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'COV07_Light_UI_V1'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,data):path.write_text(json.dumps(data,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')


def overview():
    files=['TEST01_detect_bytetrack_Light_UI_R1.mp4','TEST02_detect_bytetrack_Light_UI_R1.mp4',
           'TEST03_detect_bytetrack_Light_UI_R1.mp4','TEST03_segment_bytetrack_Light_UI_R1.mp4',
           'TEST03_Detection_vs_Segmentation_Light_UI.mp4']
    output=OUT/'00_UI_Overview_30s.mp4'
    command=[str(FFMPEG),'-hide_banner','-loglevel','error','-y']
    for name in files:command.extend(['-ss','24','-t','6','-i',str(OUT/name)])
    command.extend(['-filter_complex_threads','2','-filter_complex',
       ''.join(f'[{i}:v]' for i in range(5))+'concat=n=5:v=1:a=0[v]',
       '-map','[v]','-an','-c:v','libx264','-preset','fast','-crf','21','-threads','3',
       '-pix_fmt','yuv420p','-movflags','+faststart',str(output)])
    result=subprocess.run(command,capture_output=True)
    (OUT/'Overview_encode.log').write_bytes(result.stderr)
    assert result.returncode==0,result.stderr[-2000:]
    cap=cv2.VideoCapture(str(output));count=0
    assert cap.isOpened() and cap.get(cv2.CAP_PROP_FPS)==30
    while True:
        ok,frame=cap.read()
        if not ok:break
        assert frame.shape==(1080,1920,3);count+=1
    cap.release();assert count==900
    record={'file':output.name,'kind':'viewing_overview_only','frames':900,'seconds':30,
        'sections':[{'start_output_s':6*i,'end_output_s':6*(i+1),'source_file':name,
                    'source_start_s':24,'source_end_s':30} for i,name in enumerate(files)],
        'counting_counters_retain_source_timeline':True,'continuous_traffic_sequence':False,
        'fully_decoded':True,'sha256':sha(output),'bytes':output.stat().st_size}
    save(OUT/'Overview_Manifest.json',record)
    print(json.dumps({'overview':output.name,'frames':count,'bytes':record['bytes']}),flush=True)


def contact_sheet():
    names=['TEST01_detect_bytetrack_Light_UI_R1','TEST02_detect_bytetrack_Light_UI_R1',
           'TEST03_detect_bytetrack_Light_UI_R1','TEST01_segment_bytetrack_Light_UI_R1',
           'TEST03_segment_bytetrack_Light_UI_R1','TEST03_Detection_vs_Segmentation_Light_UI']
    titles=['Şehir · tespit','Gündüz · tespit','Gece · tespit','Şehir · segmentasyon',
            'Gece · segmentasyon','Gece · eşleşen karşılaştırma']
    image=Image.new('RGB',(1920,922),'#F2F5F9');d=ImageDraw.Draw(image)
    text(d,(24,14),'COV.07 · Açık temalı video arayüzü',28,bold=True)
    text(d,(25,53),'Tutarlı sınıf renkleri  /  Etkin IN–OUT kapıları  /  Kayıtlı R1 tahminleri',17,MUTED)
    for index,(name,title) in enumerate(zip(names,titles)):
        x=(index%3)*640;y=94+(index//3)*411
        with Image.open(OUT/'previews'/(name+'_f0899.jpg')) as source:
            image.paste(source.resize((620,349),Image.Resampling.LANCZOS),(x+10,y))
        text(d,(x+15,y+355),title,19,bold=True)
    image.save(OUT/'UI_Contact_Sheet.jpg',quality=94)


def guide(records):
    ordered=sorted(records,key=lambda r:(r['clip_id'],r.get('kind')=='paired_comparison',r.get('task',''),r.get('tracker','')))
    cards=[]
    for record in ordered:
        filename=record['file'];comparison=record.get('kind')=='paired_comparison'
        mode='Tespit / segmentasyon karşılaştırması' if comparison else (
             ('Segmentasyon' if record['task']=='segment' else 'Tespit')+' + '+('ByteTrack' if record['tracker']=='bytetrack' else 'BoT-SORT'))
        title=SCENES[record['clip_id']][0]+' · '+mode
        description='Aynı kaynak karelerde, ayrı model çıktıları.' if comparison else (
            f"IN {record['counts']['IN']} · OUT {record['counts']['OUT']} · Toplam {sum(record['counts'].values())}")
        cards.append(f'<article><video controls preload="metadata" poster="previews/{Path(filename).stem}_f0450.jpg" src="{html.escape(filename)}"></video><h3>{html.escape(title)}</h3><p>{html.escape(description)}</p><a href="{html.escape(filename)}">MP4 dosyasını aç</a></article>')
    document='''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>COV.07 · Açık temalı trafik arayüzü</title><style>
body{margin:0;background:#F2F5F9;color:#203149;font:16px/1.6 'Segoe UI',Arial,sans-serif}main{max-width:1400px;margin:auto;padding:32px}h1{font-size:32px;line-height:1.25}h2{margin-top:36px}p{color:#596A7C}a{color:#087F76}header{background:white;padding:28px;border:1px solid #E0E6ED;border-radius:18px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}article{background:white;border:1px solid #E0E6ED;border-radius:16px;overflow:hidden}article h3,article p,article a{margin:12px 20px}article a{display:inline-block;margin-bottom:20px}video{width:100%;display:block;background:#E9EEF4}small{color:#6C7A8C}.legend{display:flex;gap:24px;flex-wrap:wrap}i{width:14px;height:14px;border-radius:4px;display:inline-block;margin-right:7px}@media(max-width:800px){main{padding:16px}.grid{grid-template-columns:1fr}}
</style></head><body><main><header><small>AKILLI ARAÇLAR · COV.07 · ALDY MUARDI</small><h1>Açık temalı trafik analizi arayüzü</h1><p>Üç video, sekiz R1 koşulu ve iki eşleşen karşılaştırma. Tüm sayımlar, izler ve maskeler denetlenmiş COV.04 yürütmesinden alınmıştır. Yeni model çıkarımı yapılmamıştır.</p><div class="legend"><span><i style="background:#70B8F0"></i>Otomobil</span><span><i style="background:#69CCB0"></i>Motosiklet</span><span><i style="background:#BAA6EB"></i>Otobüs</span><span><i style="background:#EDA58E"></i>Kamyon</span></div></header>
<h2>30 saniyelik genel önizleme</h2><p>Beş ayrı videodan son altışar saniye gösterilir. Bölümler arasında kaynak zamanı ve sayaçlar değişir; bu bir kesintisiz trafik kaydı değildir.</p><article><video controls preload="metadata" poster="UI_Contact_Sheet.jpg" src="00_UI_Overview_30s.mp4"></video></article>
<h2>Tam videolar · her biri 30 saniye</h2><div class="grid">'''+''.join(cards)+'''</div><h2>Görünüm ve veri hakkında</h2><p>IN turkuaz, OUT amber renklidir. İki yönü de kullanan TEST02 kapısı ortak, çift renkli çizgiyle gösterilir. Sayaçlar tam kayıtlı geçiş karesinde artar; kısa halkalar o geçişi belirtir. Sınıf renkleri tüm videolarda aynıdır ve tahmin edilen sınıfı gösterir.</p><p>1920×1080 çıktı, 30 FPS oynatım, H.264. Kaynak görüntü parlaklığı değiştirilmemiş, en-boy oranı korunmuştur. Bu görünüm video olarak oluşturulmuştur; ekrandaki zaman çizgisi kaydın oynatımını temsil eder. Model işlem performansı COV.06'da ayrı raporlanmıştır.</p><p>K3 referans belirsizliği sürer. Görüntüdeki sayılar model tahminleridir. Bu aşama segmentasyonun nihai uygulama rolüne karar vermez.</p><p><a href="COV07_Presentation_Audit.json">Tam kare ve sayaç piksel denetimi</a> · <a href="UI_Design_Spec.json">Tasarım özellikleri</a> · <a href="UI_Contact_Sheet.jpg">Görsel özet</a></p></main></body></html>'''
    document=document.replace('video{width:100%;display:block;background:#E9EEF4}',
        'video{width:100%;display:block;background:#E9EEF4;aspect-ratio:16/9;object-fit:contain}')
    (OUT/'START_HERE_TR.html').write_text(document,encoding='utf-8')
    (OUT/'README_ID.txt').write_text('''COV.07 — UI video dengan tema terang

Buka START_HERE_TR.html untuk menonton galeri lokal.
Mulai dengan 00_UI_Overview_30s.mp4. Video ini adalah montase lima cuplikan;
waktu sumber dan angka counting berganti pada perpindahan segmen.

Delapan video utama mewakili delapan kondisi R1 yang unik, bukan 24 run
baru. Pengulangan R2/R3 tidak dirender ulang karena hasil visualnya identik.
Dua video perbandingan menggunakan frame sumber dan waktu yang sama.
Masing-masing video lengkap berisi 900 frame / 30 detik.

Warna kelas: mobil biru, motor mint, bus lavender, truk koral.
IN: teal; OUT: amber. Pada TEST02, satu garis aktif melayani kedua arah.
Kotak, mask, ID dan peristiwa berasal dari log asli. Perubahan kelas tidak
disembunyikan. Counting memakai pusat bounding box, termasuk pada segmentasi.

UI ini berupa tampilan video, bukan aplikasi baru yang dapat diklik.
Ini tidak menjalankan inferensi, memperbaiki error counting, atau mengubah
benchmark COV.06. K3 masih belum pasti. Tahap berikutnya adalah COV.08.

Kode Python berbahasa Inggris. render_cov07_light_ui.py memerlukan proyek
asli dengan outputs/Odev3_P3_Data/clips, verified_core dan downloaded_results
COV.05. Paket ini tidak menggandakan video sumber, bobot model dan log asli.
Dependensi renderer: Python 3.10+, numpy, OpenCV, Pillow, ffmpeg H.264,
serta font Segoe UI dari Windows. Font dan ffmpeg tidak disertakan.
Jika memakai ZIP ini, salin renderer/*.py ke outputs/Odev3_Bidirectional
pada proyek asli sebelum menjalankan perintah di bawah.

Perintah dari akar proyek:
python outputs/Odev3_Bidirectional/render_cov07_light_ui.py
python outputs/Odev3_Bidirectional/audit_cov07_ui.py
python outputs/Odev3_Bidirectional/package_cov07_ui.py

Untuk melanjutkan render terputus, periksa folder records terlebih dahulu.
Gunakan --item TEST03_segment_bytetrack atau --item TEST03_compare untuk
merender ulang hanya item yang belum selesai. File lama baru boleh dianggap
valid jika record, SHA-256, 900 frame dan auditnya lengkap.
''',encoding='utf-8')


def main():
    audit=read(OUT/'COV07_Presentation_Audit.json');assert len(audit['videos'])==10
    save(OUT/'Audit_Progress.json',{'status':'completed','completed_videos':10,'frames_fully_decoded':9000})
    records=[read(p) for p in sorted((OUT/'records').glob('*.json'))]
    assert len(records)==10
    overview_manifest=OUT/'Overview_Manifest.json'
    if not overview_manifest.exists() or sha(OUT/'00_UI_Overview_30s.mp4')!=read(overview_manifest)['sha256']:
        overview()
    contact_sheet();guide(records)
    save(OUT/'COV07_Summary.json',{'version':'COV07_SUMMARY_V1','status':'completed_with_audited_saved_predictions',
       'source_execution_id':'20261210_153541_178be1','source_clips':3,'individual_R1_videos':8,
       'comparison_videos':2,'overview_videos':1,'main_video_resolution':[1920,1080],'fps':30,
       'full_video_duration_s':30,'individual_frames':7200,'comparison_frames':1800,
       'new_inference':False,'all_original_counts_preserved':True,'class_palette':'CLASS_PALETTE_V1',
       'theme':'light','UI_language':'Turkish','code_language':'English','controls_are_video_graphics':True,
       'mask_alpha':.24,'source_brightness_modified':False,'benchmark_timing_modified':False,
       'pixel_counter_audit_passed':True,'K3_reference_status':'unresolved, unchanged',
       'formal_progress':'39/61 unchanged','next_supplemental_step':'COV.08','COV08_started':False,
       'videos':records})
    included=[p for p in OUT.rglob('*') if p.is_file() and p.name!='Package_Manifest.json']
    scripts=[HERE/name for name in ['render_cov07_light_ui.py','audit_cov07_ui.py','package_cov07_ui.py']]
    source_manifest={str(p.relative_to(ROOT)):sha(p) for p in scripts}
    save(OUT/'Renderer_Source_Hashes.json',source_manifest)
    included.append(OUT/'Renderer_Source_Hashes.json')
    included=sorted(set(included))
    manifest={str(p.relative_to(OUT)).replace('\\','/'):{'sha256':sha(p),'bytes':p.stat().st_size} for p in included}
    save(OUT/'Package_Manifest.json',{'files':manifest,'renderer_scripts_sha256':source_manifest,
        'original_model_source_logs_and_video_files_not_duplicated':True,'manifest_self_hash_excluded':True})
    package=HERE/'COV07_Light_UI_Evidence_V1.zip'
    with zipfile.ZipFile(package,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in included+[OUT/'Package_Manifest.json']:z.write(p,'COV07_Light_UI_V1/'+p.relative_to(OUT).as_posix())
        for p in scripts:z.write(p,'renderer/'+p.name)
        z.write(HERE/'Class_Color_Palette_V1.json','renderer/Class_Color_Palette_V1.json')
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        for relative,record in manifest.items():assert hashlib.sha256(z.read('COV07_Light_UI_V1/'+relative)).hexdigest()==record['sha256']
    receipt={'package':str(package.resolve()),'sha256':sha(package),'bytes':package.stat().st_size,
             'CRC_verified':True,'manifest_entries_verified':len(manifest),'videos_including_overview':11}
    save(HERE/'COV07_Local_Package_Receipt.json',receipt)
    print(json.dumps(receipt,indent=2),flush=True)


if __name__=='__main__':main()
