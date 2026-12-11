# GH.02: workspace globals are configured by vehicle_counting.support before execution.
# Historical Turkish output templates are retained as analytical source, not current public docs.
"""Freeze an evidence-based COV.08 application role and Turkish decision note.

Uses audited COV.04-COV.07 evidence and a sampled COV.08 visual review.
No inference, parameter tuning, new ground truth or application rerendering.
"""
import csv
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import html
import json
import math
from pathlib import Path
import statistics

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'COV08_Decision_V1'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name,data):(OUT/name).write_text(json.dumps(data,indent=2,ensure_ascii=True,allow_nan=False)+'\n',encoding='utf-8')
def fmt(x):return f'{x:.2f}'.replace('.',',')


def csv_save(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf-8-sig') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def table(headers,rows):
    return '<div class="table"><table><thead><tr>'+''.join('<th>'+html.escape(str(x))+'</th>' for x in headers)+\
        '</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+\
        '</tbody></table></div>'


def main():
    provenance=read(OUT/'Source_Provenance.json')['files']
    for path,digest in provenance.items():assert sha(ROOT/path)==digest,path
    prior_audit=read(HERE/'COV06_Analysis/COV06_Analysis_Audit.json');assert prior_audit['passed']
    count=read(HERE/'COV06_Analysis/bidirectional_count_analysis.json')
    runtime=read(HERE/'COV06_Analysis/bidirectional_runtime_analysis.json')
    integrity=read(HERE/'COV05_Audit/bidirectional_integrity_audit.json')
    snapshot_path=OUT/'Decision_Framework_Snapshot.json'
    if snapshot_path.exists():
        assert read(snapshot_path)['source_plan_version']=='BIDIR_SEG_PLAN_V16'
    else:
        plan=read(HERE.parent/'Odev3_P5_Analysis/Segmentation_Pilot_Plan.json')
        assert plan['version']=='BIDIR_SEG_PLAN_V16' and plan['next_supplemental_step']=='COV.08'
        save('Decision_Framework_Snapshot.json',{'source_plan_version':plan['version'],
            'source_plan_sha256_at_review':sha(HERE.parent/'Odev3_P5_Analysis/Segmentation_Pilot_Plan.json'),
            'existing_framework':plan['decision_framework'],
            'decision_method':'Qualitative evidence-to-role judgement; no invented numerical quality scores or post hoc weighted ranking.',
            'scope_qualification':'Mechanical validity is assessed within frozen reviewed gates. Exhaustive physical road-user coverage is not asserted.'})
    # Reconcile matched counts independently with exact fractions.
    scopes=[r for r in count['scope_summaries'] if r['scope']=='matched_TEST01_TEST03']
    for s in scopes:
        cells=[r for r in count['primary_cells'] if r['scenario']==s['scenario'] and r['clip_id'] in ['TEST01','TEST03']
               and r['model_task']==s['model_task'] and r['tracker']==s['tracker']]
        numerator=sum(abs(r['predicted_count']-r['reference_count']) for r in cells)
        denominator=sum(r['reference_count'] for r in cells)
        assert len(cells)==4 and numerator==s['sum_absolute_error'] and denominator==s['reference_total']
        assert math.isclose(s['WAPE_pct'],float(Fraction(100*numerator,denominator)),abs_tol=1e-12)
    primary=[r for r in scopes if r['scenario']=='confirmed_only' and r['tracker']=='bytetrack']
    alternative=[r for r in scopes if r['scenario']=='K3_included' and r['tracker']=='bytetrack']
    det=next(r for r in primary if r['model_task']=='detect');seg=next(r for r in primary if r['model_task']=='segment')
    det_alt=next(r for r in alternative if r['model_task']=='detect');seg_alt=next(r for r in alternative if r['model_task']=='segment')
    assert (det['sum_absolute_error'],seg['sum_absolute_error'],det['reference_total'])==(6,13,99)
    assert (det_alt['sum_absolute_error'],seg_alt['sum_absolute_error'],det_alt['reference_total'])==(7,14,100)
    measures=[r for r in runtime['condition_summaries'] if r['tracker']=='bytetrack' and r['clip_id'] in ['TEST01','TEST03']]
    for r in measures:
        runs=[x for x in runtime['runs'] if all(x[k]==r[k] for k in ['clip_id','model_task','tracker'])]
        assert len(runs)==3
        assert math.isclose(r['pipeline_fps_mean'],statistics.mean(x['pipeline_fps'] for x in runs),abs_tol=1e-12)
        assert math.isclose(r['pipeline_fps_sample_sd'],statistics.stdev(x['pipeline_fps'] for x in runs),abs_tol=1e-12)
    pairs=[r for r in runtime['paired_summaries'] if r['comparison']=='segment_vs_detect']
    mask_runs=[r for r in integrity['runs'] if r['model_task']=='segment']
    assert len(mask_runs)==6
    for r in mask_runs:
        assert r['mask_audit']['degenerate_or_empty_polygons']==0
        assert r['mask_audit']['box_ID_class_score_row_alignment']=='passed'
        assert r['mask_audit']['pixel_accuracy_assessed'] is False
    assert sum(r['mask_audit']['object_frame_rows'] for r in mask_runs)==29997
    sampling=read(OUT/'Mask_Review_Sampling.json')
    assert len(sampling['cases'])==6 and sampling['unique_source_frame_positions']==18
    for case in sampling['cases']:assert sha(OUT/case['board'])==case['board_sha256']
    findings=[
        {'case_id':'M01_CITY_VEHICLES','finding_TR':'Ayrı görünen otomobillerde poligonlar aracın görünen gövdesi hakkında kutudan daha ayrıntılı bir sınır ipucu veriyor. Alt kenarlar basamaklı; görünür tüm araçlara her örnekte maske dönmüyor.',
         'supports':'visible_extent_illustration','limit':'No pixel accuracy or complete object coverage conclusion.'},
        {'case_id':'M02_CITY_BUS','finding_TR':'Yaklaşan otobüsün geniş ön yüzü ve yanındaki araçlar ayrı renkli alanlar olarak okunabiliyor. Tekerlek/alt gövde sınırı kaba; kısmi örtüşmede görünmeyen gövdeyi doğru tamamladığı söylenemez.',
         'supports':'educational_bus_vs_box_example','limit':'Only visible extents in selected frames; no amodal segmentation claim.'},
        {'case_id':'M03_NIGHT_NEAR','finding_TR':'449–451 örneklerinde ID 209, 261 ve 320 görünür kalıyor. Far çevresinde ve gövde sınırında kaba konturlar var. Bu kısa pencere tüm video için düşük titreşim veya kararlı maske kanıtı değildir.',
         'supports':'short_window_visual_continuity','limit':'No full-sequence temporal stability score or motion-compensated mask metric.'},
        {'case_id':'M04_NIGHT_OVERLAP','finding_TR':'351. karede ID 214 poligonu iki komşu aracın görüntü bölgelerine uzanıyor ve ID 190 ile örtüşüyor. 360. karede komşu araçların ayrı sınırlarını okumak güçleşiyor. Fiziksel kimlik aktarımı kesin etiketlenmedi.',
         'supports':'documented_adjacent_vehicle_ambiguity','limit':'Qualitative overlap ambiguity; no exhaustive instance matching.'},
        {'case_id':'M05_NIGHT_MISSING','finding_TR':'98, 107 ve 116. karelerde ham görüntüde görünen yaklaşan hedefe segmentasyon track/mask gözlemi dönmüyor. Bu, tek başına maske sınır hatası olarak sınıflandırılamaz; tespit ve izleyiciye kabul ayrımı loglarda yoktur.',
         'supports':'mask_does_not_recover_unreturned_vehicle','limit':'Consistent with COV05 N06; no new FN or detector-versus-tracker attribution.'},
        {'case_id':'M06_NIGHT_END','finding_TR':'Klip sonundaki komşu araçlar için ayrı ID 592/606 maskeleri görülüyor; düşük kontrast ve kaba sınırlar fiziksel gövde merkezini kesinleştirmiyor. K3 belirsizliği ve iki referans senaryosu korunur.',
         'supports':'retain_reference_uncertainty','limit':'Model contours are not ground-truth physical crossing evidence.'}]
    review={'version':'COV08_MASK_QUALITATIVE_REVIEW_V1','reviewer':'assistant with prior prediction exposure',
        'cases':findings,'source_positions_visually_reviewed':18,'all_six_boards_visually_reviewed':True,
        'mechanical_integrity':{'segmentation_runs':6,'frame_rows':5400,'object_frame_rows':29997,
            'empty_or_degenerate_polygons':0,'box_ID_class_alignment':'passed',
            'R1_object_frame_rows':9999,'object_frame_rows_are_not_unique_vehicles':True},
        'overall_role':'Useful for visual explanation and model comparison with explicit night/occlusion limits.',
        'mask_IoU':None,'mask_AP':None,'pixel_ground_truth_available':False,
        'independent_human_annotation':False,'full_video_temporal_mask_quality_assessed':False,
        'failure_examples_are_purposeful_not_a_prevalence_estimate':True,
        'mechanical_validity_is_not_pixel_accuracy':True}
    save('Mask_Quality_Review.json',review)
    uploads=read(HERE/'COV07_Drive_Upload_Receipt.json')['files']
    media={r['title']:r for r in uploads}
    def artifact(name):
        r=media[name];path=Path(r['local_path'])
        return {'file':name,'project_path':path.relative_to(ROOT).as_posix(),'url':r['url'],'sha256':sha(path)}
    primary_media=[artifact(f'{clip}_detect_bytetrack_Light_UI_R1.mp4') for clip in ['TEST01','TEST02','TEST03']]
    optional_media=[artifact(f'{clip}_segment_bytetrack_Light_UI_R1.mp4') for clip in ['TEST01','TEST03']]
    comparisons=[artifact(f'{clip}_Detection_vs_Segmentation_Light_UI.mp4') for clip in ['TEST01','TEST03']]
    policy={'version':'FINAL_APP_MODE_POLICY_V1','status':'role_selected_implementation_handoff',
        'default_mode':'detection_counting','default_model':'yolo26n.pt','default_tracker':'ByteTrack',
        'default_clips':['TEST01','TEST02','TEST03'],'segmentation_enabled_by_default':False,
        'segmentation_role':'optional_comparison_and_educational_visualization',
        'segmentation_model':'yolo26n-seg.pt','segmentation_tracker':'ByteTrack',
        'validated_segmentation_clips':['TEST01','TEST03'],'TEST02_segmentation_status':'not run; no inferred results',
        'same_bbox_center_counter_in_all_modes':True,'mask_centroid_counter_validated':False,
        'hybrid_or_fused_counter_validated':False,'combined_parallel_inference_enabled':False,
        'segmentation_counts_use_its_own_tracks_and_events':True,
        'cross_model_IDs_are_not_assumed_equivalent':True,'copy_detection_counts_onto_segmentation_output':False,
        'reference_K3_status':'unresolved; confirmed-only and K3-included scenarios retained',
        'color_palette':'CLASS_PALETTE_V1','presentation_theme':'COV07_LIGHT_UI_V1',
        'modes_are_selected_separately_not_a_new_measured_dual_model_pipeline':True,
        'primary_demo_artifacts':primary_media,'optional_segmentation_artifacts':optional_media,
        'matched_comparison_artifacts':comparisons,
        'deployment_scope':'Assignment offline/tutorial demonstration under the frozen reviewed clip/gate protocol.',
        'software_mode_switch_implemented_this_stage':False,'new_inference_this_stage':False}
    save('Final_App_Mode_Policy.json',policy)
    matrix=[
      {'criterion':'counting_matched_scope','finding':'Detection 6/99 vs segmentation 13/99 absolute differences; WAPE 6.06% vs 13.13%.','role_implication':'Detection is the default counting path.','evidence':'COV06 matched_TEST01_TEST03 confirmed-only'},
      {'criterion':'K3_sensitivity','finding':'Detection 7/100 vs segmentation 14/100; same ordering.','role_implication':'Role choice does not rely on settling K3.','evidence':'COV06 K3-included matched scope'},
      {'criterion':'visible_extent','finding':'Masks add readable shape information for separated cars and a bus.','role_implication':'Retain an optional educational comparison.','evidence':'COV08 M01-M03'},
      {'criterion':'night_overlap_and_missing_observations','finding':'Adjacent-vehicle mask ambiguity and an unreturned visible target are documented.','role_implication':'Do not make masks a trusted counting or reference substitute.','evidence':'COV08 M04-M06, COV05 N06/N10'},
      {'criterion':'pipeline_cost','finding':'Segment pipeline time increases 10.92% city and 8.24% night; allocated peak memory increases 19.08% and 34.04%.','role_implication':'Cost is manageable for an offline comparison; no counting benefit justifies default replacement.','evidence':'COV06 paired repeats, same T4'},
      {'criterion':'technical_validity','finding':'Six segmentation runs complete, aligned polygons and logs verified; pixel accuracy is unmeasured.','role_implication':'Keep usable segmentation evidence rather than classify it as a failed implementation.','evidence':'COV05/COV07 audits'},
      {'criterion':'coverage_and_generalization','finding':'Segmentation has only TEST01/TEST03 evidence; no TEST02 run or mask GT.','role_implication':'No universal superiority, all-scene coverage or mask accuracy claim.','evidence':'Frozen protocol and sampled review'}]
    decision={'version':'COV08_SEGMENTATION_DECISION_V1','decided_at_utc':datetime.now(timezone.utc).isoformat(),
        'status':'completed_role_selected_with_documented_limits','decision':'comparison_only',
        'primary_application':'YOLO26n detection + ByteTrack + frozen bidirectional bbox-center counter',
        'instance_segmentation_role':'Optional model comparison and educational visualization; not default counting.',
        'decision_basis':matrix,'matched_count_results':primary+alternative,
        'incremental_WAPE_percentage_points_confirmed':seg['WAPE_pct']-det['WAPE_pct'],
        'incremental_absolute_count_difference_confirmed':seg['sum_absolute_error']-det['sum_absolute_error'],
        'runtime_comparisons':pairs,'mask_quality_review':'Mask_Quality_Review.json',
        'selection_method':'Qualitative evidence-to-role; no arbitrary weighted scores or pixel-accuracy ranking.',
        'pipeline_cost_alone_is_not_a_failure':True,'different_checkpoints_limit_causal_attribution':True,
        'mask_centroid_or_hybrid_counter_tested':False,'K3_reference_uncertainty_changed':False,
        'no_new_inference_or_retuning':True,'COV04_to_COV07_metrics_and_videos_preserved':True,
        'reconsideration_requires':['Broader matched scene evaluation including an actually executed TEST02 segmentation condition.',
          'Independent pixel labels for claims about mask accuracy and carefully defined temporal evaluation.',
          'A newly frozen protocol if mask centroids, hybrid counting or thresholds are changed.'],
        'these_future_experiments_started':False,'next_supplemental_step':'COV.09','COV09_started':False,
        'formal_project_progress':'39/61 unchanged','application_policy':'Final_App_Mode_Policy.json'}
    save('segmentation_decision.json',decision)
    csv_save('Decision_Evidence_Matrix.csv',matrix)
    csv_save('Matched_Count_Comparison.csv',[{k:r[k] for k in ['scenario','model_task','tracker','reference_total',
        'IN_prediction_total','OUT_prediction_total','sum_absolute_error','WAPE_pct']} for r in primary+alternative])
    csv_save('Matched_Runtime_Comparison.csv',[{k:r[k] for k in ['clip_id','model_task','pipeline_fps_mean','pipeline_fps_sample_sd',
        'loop_fps_mean','delivery_fps_mean','GPU_peak_allocated_MiB_mean']} for r in measures])
    ct=table(['Referans senaryosu','Yöntem (ByteTrack)','IN / OUT','Σ|fark| / referans','WAPE (%)'],[
       ['Doğrulanmış' if r['scenario']=='confirmed_only' else 'K3 dahil','Tespit' if r['model_task']=='detect' else 'Segmentasyon',
        f"{r['IN_prediction_total']} / {r['OUT_prediction_total']}",f"{r['sum_absolute_error']} / {r['reference_total']}",fmt(r['WAPE_pct'])]
       for r in primary+alternative])
    rt=table(['Video','Yöntem','İşlem hattı FPS ± SS','I/O döngüsü FPS','H.264 dahil FPS','Allocated tepe (MiB)'],[
        [r['clip_id'],'Tespit' if r['model_task']=='detect' else 'Segmentasyon',
         fmt(r['pipeline_fps_mean'])+' ± '+fmt(r['pipeline_fps_sample_sd']),fmt(r['loop_fps_mean']),fmt(r['delivery_fps_mean']),fmt(r['GPU_peak_allocated_MiB_mean'])] for r in measures])
    evidence_rows=[['Sayım','Eşleşen kapsamda segmentasyonun WAPE değeri daha yüksek.','Ana sayım: tespit + ByteTrack.'],
        ['Görsel katkı','Maskeler görünür gövde sınırlarını anlatmaya yardımcı oluyor.','Örnekler ve karşılaştırma modu korunur.'],
        ['Gece/örtüşme','Komşu maskelerde belirsizlik ve döndürülmeyen gözlem var.','Maske, fiziksel geçiş referansı sayılmaz.'],
        ['Maliyet','İşlem süresi +%8,24 / +%10,92; bellek artışı ölçülmüş.','Çevrimdışı ek gösterim için kullanılabilir.'],
        ['Teknik geçerlilik','Çalıştırma, maske/ID eşleşmesi ve saklama doğrulanmış.','Başarısız uygulama olarak elenmez.'],
        ['Genellenebilirlik','İki segmentasyon sahnesi; piksel ground truth yok.','Tüm sahneler veya maske doğruluğu için üstünlük iddiası yapılmaz.']]
    board_sections=''.join(f'<section><h3>{html.escape(c["title"])}</h3><p>{html.escape(f["finding_TR"])}</p><img src="{c["board"]}" alt="{html.escape(c["id"])}"></section>' for c,f in zip(sampling['cases'],findings))
    links=''.join(f'<li><a href="{a["url"]}">{html.escape(a["file"])}</a></li>' for a in primary_media+optional_media+comparisons)
    report=f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>COV.08 · Segmentasyonun uygulamadaki rolü</title>
<style>body{{margin:0;background:#F2F5F9;color:#203149;font:16px/1.7 'Segoe UI',Arial,sans-serif}}main{{max-width:1210px;margin:30px auto;padding:40px;background:white;border-radius:18px}}h1{{font-size:33px;line-height:1.25}}h2{{font-size:25px;margin-top:38px;border-bottom:1px solid #DEE6EE;padding-bottom:8px}}h3{{font-size:21px}}.meta,small{{color:#68798B}}.decision{{border-left:5px solid #168F83;background:#EAF5F2;padding:18px 24px;font-size:19px}}.table{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{text-align:left;border-bottom:1px solid #DEE6EE;padding:12px;vertical-align:top}}th{{background:#EDF2F8}}img{{width:100%;height:auto;border:1px solid #E0E6ED;border-radius:10px}}a{{color:#087F76}}section{{margin:25px 0}}code{{background:#EFF3F7;padding:2px 5px}}li{{margin:8px 0}}@media(max-width:750px){{main{{margin:0;padding:20px}}h1{{font-size:27px}}}}</style></head><body><main>
<p class="meta">AKILLI ARAÇLAR · COV.08 · ALDY MUARDI</p><h1>Instance segmentasyonun nihai uygulamadaki rolü</h1>
<div class="decision"><strong>Karar: ana sayım modu YOLO26n + ByteTrack olarak seçildi.</strong> Instance segmentasyon, aynı kaynak görüntüler üzerinde model karşılaştırması ve eğitim amaçlı görselleştirme için isteğe bağlı ek mod olarak korunur.</div>
<p>Bu karar denetlenmiş <code>20261210_153541_178be1</code> yürütmesine, COV.06 sayım/süre analizine, COV.07 arayüz doğrulamasına ve bu aşamadaki altı maskeli görsel örneğe dayanır. Yeni model çalıştırılmamış, eşik, kapı veya referans değiştirilmemiştir. Mod rolü belirlenmiştir; bu aşamada yeni bir yazılım mod anahtarı uygulanmamıştır.</p>
<h2>1. Sayım: aynı iki video üzerinde karşılaştırma</h2>
<p>TEST01 ve TEST03 ortak kapsamdır. Doğrulanmış referans 49 IN + 50 OUT = 99 araçtır. Üç tekrarın sayımları eşit olduğundan sayımda sabit R1 kullanılır; üç tekrar üç ayrı sahne gibi toplanmaz.</p>{ct}
<p>Segmentasyonun mutlak farkı 13, tespitin farkı 6 araçtır. Aradaki WAPE farkı {fmt(seg['WAPE_pct']-det['WAPE_pct'])} yüzde puandır. TEST01'de iki yöntem de 4/4 sayar; fark gece videosunda belirginleşir: tespit 45 IN / 40 OUT, segmentasyon 39 IN / 39 OUT üretir. Net farklar, fiziksel geçişler için eksiksiz FN sayısı değildir.</p>
<p>K3 dahil edildiğinde referans 100 olur; sıralama değişmez. Böylece karar K3'ün kesinleştirilmesine bağlı değildir. Üç videoluk tespit sonucu %5,04 WAPE'dir; farklı kapsam nedeniyle segmentasyonun iki videoluk %13,13 değeriyle doğrudan aynı payda gibi karşılaştırılmaz. TEST02 segmentasyonu çalıştırılmamıştır.</p>
<p>BoT-SORT aynı üç videoda aynı toplam WAPE'yi üretmiş, IN/OUT hatasını farklı dağıtmış ve videoya göre daha yüksek işlem süresi gerektirmiştir. Bu kanıt kümesinde ana mod için ByteTrack seçilir; BoT-SORT sonuçları araştırma karşılaştırmasında saklanır. Bu seçim evrensel tracker üstünlüğü iddiası değildir.</p>
<h2>2. Maskeler ne kadar yararlı?</h2>
<p>Altı segmentasyon run'ındaki 5.400 maske kare kaydı ve 29.997 nesne-kare satırının mekanik denetimi geçmiştir. Boş/dejenere poligon bulunmamış, kutu–ID–sınıf eşleşmesi doğrulanmıştır. R1'in iki videosundaki 9.999 nesne-kare satırı benzersiz araç sayısı değildir. Tekrarlardaki aynı çıktılar bağımsız görsel kanıt olarak çoğaltılmaz.</p>
<p>Görsel nitelik için önceden seçilmiş altı kırpma ve 18 kaynak kare konumu incelenmiştir. Ayrı duran otomobillerde ve otobüste maskeler görünür gövdeyi anlatmak için yararlıdır. Gece konturları kaba olabilir; yakın komşu araçlarda ayrım belirsizleşebilir. Bir araç için track dönmediğinde maske de o eksik gözlemi tamamlamaz.</p>
<p>Piksel referans anotasyonu olmadığı için maske IoU, mask AP veya sayısal maske doğruluğu verilmez. Üç karelik süreklilik örneği bütün video için titreşim ölçümü değildir. Bu seçilmiş başarısızlık örnekleri hata yaygınlığı yüzdesi üretmek için kullanılmaz.</p>
{board_sections}
<h2>3. Zaman ve kaynak maliyeti</h2>{rt}
<p>FPS değerleri aynı T4 oturumundaki üç run ortalamasıdır; ± değeri örnek standart sapmadır. Segmentasyon işlem hattı süresini şehirde %10,92, gecede %8,24 artırır. Buna karşılık işlem hattı FPS düşüşü sırasıyla %9,81 ve %7,60'tır. Allocated tepe GPU belleği şehirde %19,08, gecede %34,04 artar; bu sayaç tüm GPU kullanımını göstermez.</p>
<p>Bu maliyet çevrimdışı bir karşılaştırmayı kullanılamaz yapacak bir teknik başarısızlık olarak değerlendirilmemiştir. Varsayılan değiştirmeyi destekleyen bir sayım kazancı görülmediği için ana sayım yolu tespit olarak kalır. İşlem hattı; model.track, sonuç çıkarma, sayaç ve temel çizimi içerir. I/O döngüsü maske aktarımı ve log/disk işlerini, son çıktı süresi ayrıca H.264 dönüşümünü içerir. Sonradan hazırlanan COV.07 arayüzünün maliyeti bu kontrollü benchmark'a dahil değildir.</p>
<p>30 FPS oynayan bir video gerçek zamanlı işlem kanıtı değildir. İki eşleşen videoda H.264 dahil değerler 30 FPS'nin altındadır. Sonuçlar üç sabit tekrarın betimsel özeti olup sahneler arası genellenebilirlik için güven aralığı veya anlamlılık testi değildir.</p>
<h2>4. Kararın uygulamaya yansıması</h2>{table(['Ölçüt','Kanıt','Uygulama rolü'],evidence_rows)}
<ul><li><strong>Varsayılan:</strong> üç videoda YOLO26n + ByteTrack; COV.07'nin açık teması ve aynı sınıf renkleri.</li>
<li><strong>İsteğe bağlı segmentasyon:</strong> TEST01 ve TEST03'te YOLO26n-seg + ByteTrack; kendi kaydedilmiş track ve sayım olaylarını gösterir.</li>
<li><strong>Eşleşen karşılaştırma:</strong> aynı kaynak kare, aynı zaman, iki ayrı model adı ve iki ayrı sayaç. Farklı modellerin ID numaraları aynı fiziksel kimlik kabul edilmez.</li>
<li><strong>Sayım çıpası:</strong> her iki modda kutu merkezidir. Maskenin merkeziyle sayım veya hibrit/fused sayaç denenmemiştir. Tespit sayıları segmentasyon görüntüsüne kopyalanmaz.</li>
<li><strong>Çalıştırma politikası:</strong> varsayılan yolda ikinci segmentasyon modeli arka planda çalıştırılmaz. Mevcut karşılaştırmalar kaydedilmiş çıktılardan hazırlanmıştır; yeni iki-model gerçek zamanlı pipeline ölçülmüş gibi sunulmaz.</li></ul>
<p>İki model farklı checkpoint kullanır. Sayım farkı yalnızca maskenin ekrana çizilmesinin etkisi olarak yorumlanamaz. Referansın aynı asistanın önceki tahminlere maruz kaldığı incelemesine dayanması, bağımsız tam anotasyon eksikliği ve sınırlı sahne çeşitliliği sürer. Fiziksel yol kullanıcılarının tümü veya bütün şeritler için eksiksiz kapsama garantisi verilmez; karar dondurulmuş ve incelenmiş klip/kapı kapsamına aittir.</p>
<h2>5. Seçilen gösterim dosyaları</h2><ul>{links}</ul>
<h2>6. Kanıt dosyaları ve izlenebilirlik</h2><ul><li><a href="segmentation_decision.json">Makine tarafından okunabilir karar</a> · <a href="Final_App_Mode_Policy.json">Nihai mod politikası</a></li><li><a href="Mask_Quality_Review.json">Nitel maske incelemesi</a> · <a href="Mask_Review_Sampling.json">Örnekleme ve kırpmalar</a></li><li><a href="Decision_Evidence_Matrix.csv">Kanıt–karar matrisi</a> · <a href="Matched_Count_Comparison.csv">Eşleşen sayımlar</a> · <a href="Matched_Runtime_Comparison.csv">Eşleşen süreler</a></li><li><a href="Decision_Validation.json">Karar tutarlılık kontrolü</a> · <a href="Source_Provenance.json">Girdi SHA-256 listesi</a></li></ul>
<p>Sonraki ek aşama COV.09'dur: seçilen rolü yazım ve teslim hazırlığına aktarmak. Bu aşama başlatılmamıştır. Resmî ilerleme 39/61 olarak korunur.</p></main></body></html>'''
    (OUT/'COV08_Decision_Report_TR.html').write_text(report,encoding='utf-8')
    (OUT/'READ_ME_ID.txt').write_text('''COV.08 — Keputusan peran instance segmentation

Keputusan: counting utama menggunakan YOLO26n + ByteTrack.
Instance segmentation dipertahankan sebagai mode pembanding dan demonstrasi
tambahan untuk TEST01/TEST03. Segmentasi tidak menjadi default counting.

Alasan: WAPE pada dua video yang sama 6,06% untuk deteksi dan 13,13% untuk
segmentasi. K3 tidak mengubah kesimpulan. Mask memberi informasi bentuk
yang berguna, tetapi ada ambiguitas saat kendaraan berdekatan pada malam
hari dan kendaraan terlihat yang tidak mendapat track/mask. Tidak tersedia
ground truth piksel, sehingga tidak ada klaim skor akurasi mask.

Waktu pipeline segmentasi bertambah 10,92% di kota dan 8,24% pada malam.
Ini masih berguna untuk demo offline, tetapi belum memberi manfaat counting
untuk mengganti default. Mask tetap memakai counter pusat bounding box.

Buka COV08_Decision_Report_TR.html. Enam papan mask ada di mask_review/.
Final_App_Mode_Policy.json menetapkan role dan menunjuk video COV.07 yang
benar; video/metric lama tidak diubah. Tidak ada inferensi atau tuning baru.
Pemilihan role ini belum mengimplementasikan tombol mode interaktif baru.

Kode Python dan komentar berbahasa Inggris. Laporan keputusan berbahasa
Turki. Untuk reproduksi, salin scripts/*.py ke outputs/Odev3_Bidirectional
di proyek asli dengan data COV.04-COV.07 yang sudah tersimpan.
Jalankan prepare_cov08_mask_review.py lalu decide_cov08_segmentation_role.py.
Lanjutkan dengan package_cov08_decision.py untuk memverifikasi dan mengemas.
Dependensi: Python 3.10+, numpy, OpenCV, Pillow, font Segoe UI Windows.
Data sumber besar dan font tidak digandakan dalam ZIP keputusan.

Tahap berikutnya COV.09; belum dijalankan. Progres resmi tetap 39/61.
''',encoding='utf-8')
    validation={'version':'COV08_DECISION_VALIDATION_V1','passed':True,
        'source_hashes_verified':len(provenance),'matched_WAPE_recomputed_with_exact_fractions':True,
        'run_level_FPS_mean_sample_SD_recomputed':True,'same_reference_and_clip_scope':True,
        'K3_scenarios_preserved':True,'mask_boards_reviewed':6,'mask_source_positions':18,
        'mask_metrics_not_fabricated':True,'mode_artifacts_exist_and_hashed':len(primary_media+optional_media+comparisons),
        'primary_default_detection_ByteTrack':True,'segmentation_comparison_only':True,
        'no_hybrid_or_mask_centroid_claim':True,'new_inference':False,'COV09_started':False}
    save('Decision_Validation.json',validation)
    print(json.dumps({'decision':decision['decision'],'primary':decision['primary_application'],
        'segmentation_role':decision['instance_segmentation_role'],'validation':validation},indent=2))


if __name__=='__main__':main()
