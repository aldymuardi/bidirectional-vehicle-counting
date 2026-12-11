# GH.02: workspace globals are configured by vehicle_counting.support before execution.
# Historical Turkish output templates are retained as analytical source, not current public docs.
"""Build Turkish COV.06 figures and an evidence-linked analysis report.

Presentation is derived from verified tables. No inference or source edits.
"""
from datetime import datetime, timedelta, timezone
import html
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE/'COV06_Analysis'
FIG = OUT/'figures'
NAVY, TEAL, BLUE, ORANGE = '#172C45', '#008F88', '#4473CF', '#D17B29'
CLIPS = {'TEST01':'TEST01 · şehir', 'TEST02':'TEST02 · gündüz', 'TEST03':'TEST03 · gece'}
METHODS = [('detect','bytetrack'),('detect','botsort'),('segment','bytetrack')]
NAMES = {('detect','bytetrack'):'Tespit + ByteTrack', ('detect','botsort'):'Tespit + BoT-SORT',
         ('segment','bytetrack'):'Segmentasyon + ByteTrack'}


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf-8'))


def fmt(value, digits=2):
    return f'{value:.{digits}f}'.replace('.',',')


def escape(value):
    return html.escape(str(value))


def table(headers, rows):
    return '<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+escape(h)+'</th>' for h in headers)+\
           '</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(c)+'</td>' for c in row)+'</tr>' for row in rows)+\
           '</tbody></table></div>'


def export(fig, name):
    for extension in ['png','svg']:
        fig.savefig(FIG/f'{name}.{extension}',dpi=180,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def picture(name, caption):
    return f'<figure><img src="figures/{name}.png" alt="{escape(caption)}"><figcaption>{escape(caption)} · <a href="figures/{name}.svg">SVG</a></figcaption></figure>'


def main():
    assert read('COV06_Analysis_Audit.json')['passed']
    FIG.mkdir(exist_ok=True)
    counts=read('bidirectional_count_analysis.json')
    runtime=read('bidirectional_runtime_analysis.json')
    groups=runtime['condition_summaries']
    scopes=counts['scope_summaries']
    clips=counts['clip_summaries']
    scenarios=['confirmed_only','K3_included']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'axes.labelcolor':NAVY,'text.color':NAVY,
                         'axes.titleweight':'bold','svg.fonttype':'none'})
    labels=[CLIPS[g['clip_id']]+'\n'+NAMES[(g['model_task'],g['tracker'])] for g in groups]

    # Signed count error by direction; negative values denote net undercount.
    fig,axes=plt.subplots(1,2,figsize=(13,7),layout='constrained',sharey=True)
    for ax,scenario,title in zip(axes,scenarios,['Doğrulanmış referans','K3 dahil alternatif referans']):
        matrix=[]
        for g in groups:
            r=next(r for r in clips if r['scenario']==scenario and all(r[k]==g[k] for k in ['clip_id','model_task','tracker']))
            matrix.append([r['IN_signed_error'],r['OUT_signed_error']])
        matrix=np.array(matrix)
        image=ax.imshow(matrix,cmap='RdBu',vmin=-8,vmax=8,aspect='auto')
        ax.set_xticks([0,1],['IN','OUT']); ax.set_yticks(range(8),labels,fontsize=9)
        ax.set_title(title,pad=13)
        for y in range(8):
            for x in range(2):
                n=int(matrix[y,x]); ax.text(x,y,f'{n:+d}' if n else '0',ha='center',va='center',
                                           color='white' if abs(n)>=5 else NAVY,fontsize=13,weight='bold')
    fig.colorbar(image,ax=axes,shrink=.75,label='Tahmin − referans (araç)')
    fig.suptitle('Yön bazında net sayım farkı · her koşul için sabit R1',fontsize=15)
    export(fig,'01_direction_errors')

    # Keep unequal scene denominators in separate panels.
    fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained',sharey=True)
    for ax,scope,methods,title in [
        (axes[0],'all_three_clips',METHODS[:2],'Üç video · referans 139 / 140'),
        (axes[1],'matched_TEST01_TEST03',METHODS,'Eşleşen TEST01 + TEST03 · referans 99 / 100')]:
        x=np.arange(len(methods)); width=.34
        for offset,scenario,color,label in [(-width/2,'confirmed_only',TEAL,'Doğrulanmış'),(width/2,'K3_included',ORANGE,'K3 dahil')]:
            values=[next(r['WAPE_pct'] for r in scopes if r['scope']==scope and r['scenario']==scenario
                         and (r['model_task'],r['tracker'])==method) for method in methods]
            bars=ax.bar(x+offset,values,width,color=color,label=label)
            ax.bar_label(bars,labels=[fmt(v)+'%' for v in values],padding=4,fontsize=10)
        ax.set_xticks(x,[NAMES[m].replace(' + ','\n') for m in methods],fontsize=10)
        ax.set_ylim(0,16); ax.set_title(title,fontsize=11); ax.grid(axis='y',alpha=.15); ax.set_axisbelow(True)
    axes[0].set_ylabel('WAPE (%) · düşük değer daha küçük sayım farkı')
    axes[1].legend(frameon=False,loc='upper left')
    fig.suptitle('K3 duyarlılığı · kapsamlar birbirinden ayrı karşılaştırılır',fontsize=15)
    export(fig,'02_scope_and_K3')

    fig,ax=plt.subplots(figsize=(13,7),layout='constrained')
    y=np.arange(8); height=.24
    for offset,measure,color,label in [(-height,'pipeline',BLUE,'İşlem hattı'),(0,'loop',TEAL,'I/O döngüsü'),(height,'delivery',ORANGE,'H.264 dahil çıktı')]:
        means=[g[measure+'_fps_mean'] for g in groups]
        errors=[g[measure+'_fps_sample_sd'] for g in groups]
        ax.barh(y+offset,means,height,xerr=errors,color=color,label=label,error_kw={'capsize':2,'linewidth':1})
    ax.axvline(30,color=NAVY,ls='--',lw=1,label='Kaynak oynatma hızı: 30 FPS')
    ax.set_yticks(y,labels,fontsize=9); ax.invert_yaxis(); ax.set_xlim(0,61)
    ax.set_xlabel('İşlenen kare/saniye · üç run ortalaması ± örnek standart sapma')
    ax.set_title('Aynı T4 oturumunda üç farklı zaman sınırı',fontsize=15,pad=15)
    ax.legend(loc='lower right',fontsize=9,frameon=False); ax.grid(axis='x',alpha=.12); ax.set_axisbelow(True)
    export(fig,'03_runtime_boundaries')

    fig,ax=plt.subplots(figsize=(13,6.5),layout='constrained')
    left=np.zeros(8)
    for measure,color,label in [('pipeline_s_mean',BLUE,'İşlem hattı'),('other_loop_s_mean',TEAL,'Döngüde kalan işler'),
                                ('h264_encoding_s_mean',ORANGE,'H.264 kodlama'),('delivery_overhead_s_mean','#ADB8C5','Geçiş ek süresi')]:
        values=np.array([g[measure] for g in groups]); ax.barh(y,values,left=left,color=color,label=label); left+=values
    for pos,total in enumerate(left):ax.text(total+2,pos,fmt(total,1)+' s',va='center',fontsize=9)
    ax.set_yticks(y,labels,fontsize=9); ax.invert_yaxis(); ax.set_xlim(0,max(left)*1.17)
    ax.set_xlabel('900 kare için geçen süre (s) · üç run ortalaması')
    ax.set_title('Çıktı süresinin bileşenleri · maske aktarımı döngünün içindedir',fontsize=14,pad=15)
    ax.legend(loc='lower right',fontsize=9,frameon=False); ax.grid(axis='x',alpha=.12); ax.set_axisbelow(True)
    export(fig,'04_time_components')

    primary_clips=[r for r in clips if r['scenario']=='confirmed_only']
    count_table=table(['Video','Yöntem','Referans IN / OUT','Tahmin IN / OUT','Fark IN / OUT','Σ|fark|','WAPE (%)'],[
        [CLIPS[r['clip_id']],NAMES[(r['model_task'],r['tracker'])],f"{r['IN_reference']} / {r['OUT_reference']}",
         f"{r['IN_prediction']} / {r['OUT_prediction']}",f"{r['IN_signed_error']:+d} / {r['OUT_signed_error']:+d}",r['sum_absolute_error'],fmt(r['WAPE_pct'])]
        for r in primary_clips])
    def scope_table(scope):
        return table(['Yöntem','Referans','Tahmin IN / OUT','Mutlak fark toplamı','WAPE (%)','MAE (araç/yön-hücresi)'],[
            [NAMES[(r['model_task'],r['tracker'])],r['reference_total'],f"{r['IN_prediction_total']} / {r['OUT_prediction_total']}",
             r['sum_absolute_error'],fmt(r['WAPE_pct']),fmt(r['MAE_per_clip_direction'])]
            for r in scopes if r['scope']==scope and r['scenario']=='confirmed_only'])
    sensitivity=read('K3_Sensitivity.json')['scenarios']
    sensitivity_table=table(['Kapsam','Yöntem','Referans: temel → K3','Σ|fark|: temel → K3','WAPE: temel → K3 (%)','Değişim (yüzde puan)'],[
        ['Üç video' if r['scope']=='all_three_clips' else 'TEST01 + TEST03',NAMES[(r['model_task'],r['tracker'])],
         f"{r['confirmed_reference_total']} → {r['K3_included_reference_total']}",
         f"{r['confirmed_absolute_error']} → {r['K3_included_absolute_error']}",
         f"{fmt(r['confirmed_WAPE_pct'])} → {fmt(r['K3_included_WAPE_pct'])}",fmt(r['WAPE_change_percentage_points'])] for r in sensitivity])
    def mean_sd(g,measure):return fmt(g[measure+'_mean'])+' ± '+fmt(g[measure+'_sample_sd'])
    speed_table=table(['Video','Yöntem','İşlem hattı FPS','Döngü FPS','H.264 dahil FPS','Çıktı süresi (s)','H.264 payı (%)'],[
        [CLIPS[g['clip_id']],NAMES[(g['model_task'],g['tracker'])],mean_sd(g,'pipeline_fps'),mean_sd(g,'loop_fps'),
         mean_sd(g,'delivery_fps'),mean_sd(g,'delivery_s'),fmt(g['h264_share_of_delivery_pct_mean'])] for g in groups])
    latency_table=table(['Video','Yöntem','Kare ortalaması (ms)','Kare medyanı (ms)','Kare p95 (ms)','İlk kare (ms)'],[
        [CLIPS[g['clip_id']],NAMES[(g['model_task'],g['tracker'])],*[mean_sd(g,k) for k in
         ['mean_frame_pipeline_ms','median_frame_pipeline_ms','p95_frame_pipeline_ms','first_frame_pipeline_ms']]] for g in groups])
    memory_table=table(['Video','Yöntem','Gerçek giriş tensörü','GPU allocated tepe (MiB)','GPU reserved tepe (MiB)','Maske aktarımı (s)'],[
        [CLIPS[g['clip_id']],NAMES[(g['model_task'],g['tracker'])],g['actual_input_tensor_shape'],
         mean_sd(g,'GPU_peak_allocated_MiB'),mean_sd(g,'GPU_peak_reserved_MiB'),mean_sd(g,'mask_export_s')] for g in groups])
    pairs=runtime['paired_summaries']
    pair_table=table(['Video','Karşılaştırma (aday / temel)','İşlem süresi oranı','Süre değişimi (%)','FPS değişimi (%)','Allocated bellek artışı (%)'],[
        [CLIPS[r['clip_id']],'BoT-SORT / ByteTrack' if r['comparison']=='botsort_vs_bytetrack' else 'Segmentasyon / tespit (ByteTrack)',
         mean_sd(r,'candidate_over_baseline_pipeline_time_ratio'),mean_sd(r,'candidate_pipeline_time_increase_pct'),
         mean_sd(r,'candidate_pipeline_fps_change_pct'),mean_sd(r,'candidate_GPU_allocated_increase_pct')] for r in pairs])
    ledger=read('bidirectional_error_cases.json')['cases']
    case_table=table(['Vaka','Video / kareler (0 tabanlı)','COV.05 görsel inceleme bulgusu'],[
        [r['case_id'],r['clip_id']+' / '+', '.join(map(str,r['frames'])),r['finding_TR']] for r in ledger])
    for case in ['D01_DAY_MOTORCYCLE','N03_END_BOUNDARY','N04_IN_718']:
        matches=[r for r in ledger if r['case_id']==case]
        if matches:
            src=HERE/'COV05_Audit'/matches[0]['file']
            if src.exists():
                (OUT/'case_previews').mkdir(exist_ok=True)
                shutil.copy2(src,OUT/'case_previews'/src.name)
    previews=''.join(f'<figure><img src="case_previews/{p.name}" alt="{escape(p.stem)}"><figcaption>COV.05 vaka kartı: {escape(p.stem)}. Yeni bir model çalıştırması değildir.</figcaption></figure>' for p in sorted((OUT/'case_previews').glob('*.jpg')))
    timestamp=datetime.now(timezone(timedelta(hours=3))).strftime('%d.%m.%Y %H:%M (Türkiye, UTC+3)')
    report=f'''<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>COV.06 · Sayım hatası, K3 duyarlılığı ve süre analizi</title>
<style>
:root{{--navy:{NAVY};--teal:{TEAL};--line:#DCE4EB;--muted:#54657A;--paper:#F3F6F9}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--navy);font:16px/1.65 'Segoe UI',Arial,sans-serif}}
main{{max-width:1250px;margin:35px auto;background:white;padding:44px 48px;border-radius:16px;box-shadow:0 4px 24px #172c450a}}
h1{{font-size:34px;line-height:1.23;max-width:950px;margin:10px 0 18px}}h2{{font-size:24px;margin:42px 0 13px;border-bottom:2px solid var(--line);padding-bottom:8px}}h3{{font-size:19px;margin:25px 0 8px}}
p{{max-width:1080px}}.eyebrow{{letter-spacing:.12em;color:var(--teal);font-weight:700;font-size:13px}}.meta,figcaption{{color:var(--muted);font-size:13px}}
.lead{{font-size:19px}}.note{{background:#EEF6F5;border-left:4px solid var(--teal);padding:15px 20px;margin:22px 0}}
.warning{{background:#FFF6E9;border-left-color:{ORANGE}}}.table-wrap{{overflow-x:auto;margin:18px 0 24px}}table{{border-collapse:collapse;width:100%;font-size:13px;line-height:1.5}}
th{{text-align:left;background:#EDF2F7;color:var(--navy);font-weight:650}}th,td{{padding:11px 12px;border-bottom:1px solid var(--line);vertical-align:top}}
tbody tr:nth-child(even){{background:#FAFBFD}}td:first-child{{font-weight:600}}figure{{margin:26px 0}}img{{display:block;width:100%;height:auto;border:1px solid var(--line);border-radius:8px}}figcaption{{margin-top:8px}}
code{{font-size:.9em;background:#F0F3F7;padding:2px 5px;word-break:break-word}}a{{color:#2264A8}}li{{margin:7px 0}}.formula{{padding:16px;background:#F3F6F9;font:15px/1.8 Consolas,monospace}}
nav{{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:14px 0;margin-top:28px}}nav a{{margin-right:18px;white-space:nowrap}}
@media(max-width:750px){{main{{margin:0;padding:24px 18px;border-radius:0}}h1{{font-size:27px}}}}
@media print{{body{{background:white}}main{{margin:0;padding:0;box-shadow:none}}nav{{display:none}}h2{{break-after:avoid}}figure, tr{{break-inside:avoid}}a{{color:inherit}}}}
</style></head><body><main>
<div class="eyebrow">AKILLI ARAÇLAR · COV.06 · ANALİZ V1</div>
<h1>Çift yönlü araç sayımında hata, K3 duyarlılığı ve işlem süresi</h1>
<p class="meta">Aldy Muardi · {timestamp}<br>Kaynak yürütme: <code>20261210_153541_178be1</code> · Protokol: <code>BIDIR_TEST_PROTOCOL_V1</code></p>
<p class="lead">Üç videoda her iki tespit izleyicisinin de toplam mutlak sayım farkı 7 araçtır; doğrulanmış 139 araç üzerinden WAPE %5,04'tür. Aynı toplam, IN ve OUT hatalarının aynı olduğu anlamına gelmez. Eşleşen iki videoda segmentasyonun sayım farkı tespit modellerinden daha yüksektir.</p>
<div class="note">COV.06, COV.05'te denetlenmiş 24 TEST run'ını analiz eder. Yeni çıkarım, model eğitimi, eşik ayarı veya referans değişikliği yapılmamıştır. 24 run; sekiz koşulun üçer tekrarıdır, 24 bağımsız trafik sahnesi değildir.</div>
<nav><a href="#design">Kapsam ve yöntem</a><a href="#count">Sayım</a><a href="#K3">K3</a><a href="#errors">Hata vakaları</a><a href="#runtime">Süre</a><a href="#limits">Sınırlar</a><a href="#evidence">Dosyalar</a></nav>
<h2 id="design">1. Kapsam ve karşılaştırma düzeni</h2>
<p>TEST01 şehir, TEST02 gündüz ve TEST03 gece sahnesidir. Her video 900 kare içerir. Tespit + ByteTrack ve tespit + BoT-SORT üç videoda; segmentasyon + ByteTrack ise yalnızca TEST01 ve TEST03'te çalıştırılmıştır. Üç CAL01 doğrulaması deney ölçütlerinden çıkarılmıştır. Önceki yarım kalan yürütmenin 21 TEST run'ı bu sonuçlara katılmamıştır.</p>
<p>Tespit modeli <code>yolo26n.pt</code>, segmentasyon modeli <code>yolo26n-seg.pt</code> kullanır. Her iki görevde de sayım çıpası sınırlayıcı kutunun merkezidir. Geçerli sonlu kapı üzerinde gözlenen yönlü taraf değişimi gerekir; ilk kez kapının ötesinde görülen bir track, geçmişteki geçişi varsayılarak sayılmaz. Maskeler sayım çıpasını değiştirmez. Modellerin checkpoint'leri farklı olduğundan sayım farkını yalnızca maske çizimine bağlamak doğru olmaz.</p>
<p>Koşullar aynı Tesla T4, aynı VM ve kesintisiz oturumda tamamlanmıştır. Ultralytics 8.4.227, PyTorch 2.14.1+cu130, FP32, görüntü boyutu 640, güven eşiği 0,10, IoU eşiği 0,50 ve hedef sınıflar car/motorcycle/bus/truck olarak kilitlidir. Her run yeni tracker/sayaç durumu ve beş predict-only ısınma adımıyla başlar. Sayım ve zaman yorumları bu ayarlara aittir.</p>
<p>Üç tekrarda sayımlar aynıdır. Bu nedenle sayım analizi önceden sabitlenen R1 üzerinden, video × yön hücresinde yapılmıştır. 2.700 farklı kaynak kare konumu vardır. Süre analizi ise 24 run'ın tamamını ve 21.600 ölçülen kareyi kullanır.</p>
<div class="formula">İmzalı fark = P − R<br>Mutlak fark = |P − R|<br>WAPE (%) = 100 × Σ|P − R| / ΣR<br>MAE = Σ|P − R| / (video × yön hücresi sayısı)</div>
<p class="meta">P: tahmin edilen sayı; R: referans sayı. WAPE, önce hücre farklarının mutlak değerlerini toplar. Yüzde paydası sıfır olsaydı sonuç tanımsız olarak gösterilirdi; mevcut hücrelerde sıfır referans yoktur. WAPE bir nesne tespit doğruluğu, mAP veya olay recall ölçütü değildir.</p>
<h2 id="count">2. Yön bazında sayım sonuçları</h2>
{count_table}
<p>TEST01'de bütün koşullar 4 IN ve 4 OUT üretmiştir. TEST02'de iki tespit izleyicisi de 23 IN ve 16 OUT saymış, referanstaki 17 OUT'a göre bir araçlık net eksik oluşmuştur. Gece videosu belirleyici farkı yaratır: ByteTrack 45/40, BoT-SORT 44/41, segmentasyon + ByteTrack 39/39 üretmiştir.</p>
{picture('01_direction_errors','İmzalı sayım farkı. Negatif değer net eksik sayımı gösterir; ayrı ayrı kaç gerçek geçişin kaçırıldığını göstermez.')}
<h3>Üç videoda tespit izleyicilerinin karşılaştırılması</h3>
{scope_table('all_three_clips')}
<p>Referans toplamı 72 IN ve 67 OUT'tur. ByteTrack'in IN farkı 0, OUT farkı −7; BoT-SORT'un IN farkı −1, OUT farkı −6'dır. Bu yüzden her ikisi %5,04 WAPE üretse de hata dağılımları farklıdır. BoT-SORT'un gece OUT toplamı bir araç daha yüksek, IN toplamı bir araç daha düşüktür; bundan her fiziksel araç için daha iyi takip sonucu çıkarılamaz.</p>
<h3>Segmentasyon için eşleşen TEST01 + TEST03 karşılaştırması</h3>
{scope_table('matched_TEST01_TEST03')}
<p>Bu iki videoda referans 49 IN ve 50 OUT, toplam 99 araçtır. Segmentasyonun 13 araçlık mutlak farkı, tespit koşullarındaki 6 araçlık farktan büyüktür. TEST02 segmentasyonu çalıştırılmadığından üç videoluk segmentasyon WAPE değeri üretilmemiştir. %13,13 ile üç videoluk %5,04 doğrudan aynı kapsamın karşılaştırması değildir; eşleşen karşılık %6,06'dır.</p>
<h2 id="K3">3. K3 referans belirsizliğine duyarlılık</h2>
<p>K3 (<code>BIDIR_TEST03_OUT_U03</code>), gece videosunun sonundaki koyu renkli araçtır. Fiziksel araç merkezi için geçişin klip bitmeden gerçekleştiği kesinleştirilememiştir. Birinci senaryo yalnız doğrulanmış geçişleri kullanır: TEST03 OUT = 46. İkinci senaryo K3'ü ekler: TEST03 OUT = 47. Tahminler ve model olayları iki senaryoda da aynıdır.</p>
{sensitivity_table}
{picture('02_scope_and_K3','Aynı kapsam içinde K3 dahil ve hariç WAPE. İki panelin referans sayıları farklıdır.')}
<p>K3 dahil edildiğinde her koşulun mutlak farkı bir artar; yöntemlerin sıralaması değişmez. Gece videosunda WAPE tespit için %6,59'dan %7,61'e; segmentasyon için %14,29'dan %15,22'ye çıkar. Bu iki senaryo bir olasılık hesabı veya güven aralığı değildir. K3'e %50 olasılık atanmaz ve iki referansın ortalaması alınmaz.</p>
<div class="note warning">COV.05'te tüm koşulların son bölümde iki kutu-merkezi OUT olayı ürettiği görülmüştür. Model kutusu merkezinin çizgiyi geçmesi, fiziksel gövde merkeziyle tanımlanmış K3 belirsizliğini çözmez. Kesinleşmemiş bir olay ile eksik sayımlar birbirini toplamda kısmen örtebilir; örneğin net −6 farkı otomatik olarak altı FN anlamına gelmez.</div>
<h2 id="errors">4. Sayım farkları hangi durumlarda oluştu?</h2>
<p>COV.05'te 13 hedef vaka için toplam 39 belirtilmiş kare konumu görsel olarak incelenmiştir. Aşağıdaki kayıtlar bu incelemenin bulgularını taşır; yeni, bağımsız bir insan anotasyonu veya tüm geçişlerin TP/FP/FN eşlemesi değildir. Geniş referans arama aralıkları kesin olay eşlemesi için kullanılmamıştır.</p>
{case_table}
<p>Vakalar üç pratik soruna işaret eder: kapı çevresinde döndürülmüş track bulunmaması, kimliğin geçiş boyunca korunmaması ve track'in kapının geçilmiş tarafında başlaması. Bir çizgiyi uzatmak, görünmeyen veya kesilen bir track için gözlenmiş geçiş oluşturmaz. Ham tespit adayları saklanmadığı için bazı vakalarda algılayıcının araç üretmemesi ile tracker'ın adayı kabul etmemesi ayrılamaz.</p>
{previews}
<h2 id="runtime">5. Zaman performansı</h2>
<h3>Üç sınır neden ayrı raporlanıyor?</h3>
<ol><li><strong>İşlem hattı:</strong> CUDA senkronizasyonuyla çevrelenen tek <code>model.track</code> çağrısı, sonuçların çıkarılması, tracker/sayaç ve aynı temel kutu/sayaç çizimi. Segmentasyonun yerel maske çözümlemesi içeridedir; ilk tracked karede tracker kurulumu da dahildir.</li>
<li><strong>I/O döngüsü:</strong> İlk kare okumadan EOF ve dosya kapatmaya kadar; işlem hattına ek olarak kare okuma, log, örnek oluşturma, disk yazımı ve kompakt maske aktarımını içerir. İlk karedeki ek tensor şekli kontrolü döngüye dahildir.</li>
<li><strong>H.264 dahil çıktı:</strong> Döngü ve ardından iki CPU thread'iyle libx264 medium/CRF23 dönüşümü. İçe aktarma, model yükleme, ısınma, hash hesapları, video doğrulaması ve Drive kopyası dışarıdadır.</li></ol>
<p>Maske aktarımı zaten döngü süresinin içindedir; ayrıca eklenerek çift sayılmaz. Sonradan yapılacak gelişmiş sunum arayüzü bu benchmark'ın dışındadır. Her run için FPS = 900 / ilgili toplam süre. Tabloda üç run FPS değerinin aritmetik ortalaması ve örnek standart sapması (n−1 paydalı, n=3) verilir. CSV ayrıca 2.700 / üç sürenin toplamı şeklinde havuzlanmış FPS içerir; bu iki özet birbirine karıştırılmamıştır.</p>
{speed_table}
{picture('03_runtime_boundaries','Hata çubukları üç run arasındaki örnek standart sapmadır; sahneler arası genellenebilirlik için güven aralığı değildir. Kesikli 30 FPS çizgisi yalnız kaynak oynatma hızını gösterir.')}
<p>ByteTrack tespit koşulları işlem hattında yaklaşık 34,5–52,1 FPS üretir. BoT-SORT'un aynı kareleri işleme süresi videoya göre ByteTrack'in 1,50–1,69 katıdır. Bunlar eşleşen video ve tekrar numaralarına göre hesaplanan süre oranlarının ortalamasıdır; farklı koşulların en iyi run'ları seçilmemiştir. BoT-SORT'ta sparseOptFlow etkin, ReID kapalıdır; süre farkı tüm bu tracker yapılandırmasına aittir.</p>
{pair_table}
<p>Segmentasyon işlem hattı süresini TEST01'de ortalama %10,92, TEST03'te %8,24 artırmıştır. Buna karşılık FPS değişimi sırasıyla −%9,81 ve −%7,60'tır. Sürenin yüzde artışı ile FPS'nin yüzde düşüşü ters oranlı olduğundan aynı yüzde değildir. Tekrar numarasına göre eşleştirme betimseldir; yürütme sırası rastgeleleştirilmiş nedensel bir deney veya anlamlılık testi olarak yorumlanmaz.</p>
{picture('04_time_components','Her koşul için 900 karenin çıktı süresi. Döngü dışındaki H.264 dönüşümü ayrı CPU maliyetidir.')}
<p>TEST01 ve TEST03 çıktıları 1920×1080, TEST02 ise 640×480'dir. Yüksek çözünürlüklü iki videoda H.264 kodlama, teslim edilen video süresinin büyük bölümünü oluşturur. Daha küçük TEST02 bu yüzden doğrudan daha kolay sahne veya yalnız model farkı olarak yorumlanamaz. Hiçbir koşul H.264 dahil son çıktı sınırında 30 FPS'ye ulaşmamıştır. 30 FPS oynayan bir MP4, uygulamanın gerçek zamanda işlendiğini kanıtlamaz.</p>
<h3>Kare gecikmesi ve bellek</h3>
{latency_table}
<p class="meta">Her hücre üç run istatistiğinin ortalaması ± örnek standart sapmasıdır. Örneğin p95 sütunu, üç ayrı run p95 değerinin özetidir; 2.700 karenin birleşik p95'i değildir. İlk kare, track predictor/tracker başlatma etkilerini taşıyabilir; ölçümden atılmamıştır.</p>
{memory_table}
<p>MiB = bayt / 1.048.576. GPU allocated/reserved değerleri PyTorch'un döngü sırasında sıfırlanmış tepe sayaçlarıdır; ekran kartının toplam bellek kullanımı değildir. Segmentasyon allocated tepe belleğini TEST01'de %19,08, TEST03'te %34,04 artırmıştır. Gerçek giriş tensörü en-boy oranına göre TEST01/03 için 1×3×384×640, TEST02 için 1×3×480×640'tır; yalnız <code>imgsz=640</code> demek bütün girişlerin 640×640 olduğu anlamına gelmez.</p>
<h2 id="limits">6. Yorum sınırları ve sonraki adım</h2>
<ul><li>Yalnız üç kaynak video ve iki segmentasyon sahnesi vardır. Üç tekrar yeni trafik senaryoları eklemez; süre standart sapması bu T4 oturumundaki tekrar değişkenliğini özetler.</li>
<li>Referans aynı asistanın iki geçişteki incelemesine dayanır; önceki tahminlere maruz kalma ve bağımsız tam anotasyon eksikliği sürer. K1, K2 ve K4 kullanıcı tarafından doğrulanmış; K3 belirsiz bırakılmıştır.</li>
<li>Araç sınıfı belirsizlikleri nedeniyle toplam IN/OUT incelenmiştir. Sınıf bazında başarı, olay precision/recall, mAP, MOTA, IDF1 ve maske IoU hesaplanmamıştır; gereken bağımsız etiketler yoktur.</li>
<li>Maske dosyalarının mekanik bütünlüğünün geçmesi, segmentasyonun piksel doğruluğunu göstermez. Segmentasyon farklı checkpoint kullanır ve sayaç hâlâ kutu merkezini izler.</li>
<li>Eski P4 sonuçlarının kapı kapsamı ve timer sınırları farklıdır. Eski sayım açığıyla yeni model kaçırmaları birleştirilmez; bu tablolardan eskiye göre yüzde iyileşme türetilmez.</li>
<li>İstatistiksel anlamlılık, hız garantisi, tüm yolları eksiksiz kapsama veya genel koşullarda üstünlük iddiası yoktur.</li></ul>
<p>Mevcut bulgular, tespit + ByteTrack'i düşük işlem maliyetli bir aday olarak destekler; BoT-SORT gece yönleri arasında farklı bir hata dağılımı göstermiştir. Segmentasyon bu koşullarda sayımı iyileştirmemiştir. Maskelerin sunum veya görsel analizdeki rolü, COV.07 arayüz gösterimi ve COV.08 karar aşamasında değerlendirilebilir. Bu analiz bir nihai model seçimi veya yeni eşik ayarı yapmaz.</p>
<h2 id="evidence">7. Kanıtlar ve yeniden üretim</h2>
<p>Bağımsız hesap kontrolü 80 girdi dosyasının SHA-256 değerini ve 21.600 kare zamanını doğrulamıştır. WAPE rasyonel kesirlerle, süre toplamları <code>math.fsum</code>, örnek standart sapmalar <code>statistics.stdev</code> ile yeniden hesaplanmıştır. Analiz girdileri değişmemiştir.</p>
<ul><li><a href="COV06_Analysis_Audit.json">Bağımsız hesap denetimi</a> · <a href="Methodology.json">Yöntem sınırları</a> · <a href="Source_Provenance.json">Girdi hash listesi</a></li>
<li><a href="Count_By_Clip.csv">Video bazında sayım</a> · <a href="Count_By_Scope.csv">Eşleşen kapsam tabloları</a> · <a href="K3_Sensitivity.csv">K3 senaryoları</a></li>
<li><a href="Runtime_Per_Run.csv">24 run süre verisi</a> · <a href="Runtime_By_Condition.csv">Sekiz koşul özeti</a> · <a href="Runtime_Paired_Summary.csv">Eşleştirilmiş süre oranları</a></li>
<li><a href="bidirectional_error_cases.json">13 görsel vaka kaydı</a> · <a href="segmentation_comparison.json">Segmentasyon karşılaştırması</a></li>
<li><a href="https://drive.google.com/drive/folders/18I_l9O3Bux4LEr84yNd9ykBYlft9cA3K">COV.04 tam yürütme kanıtları</a> · <a href="https://drive.google.com/drive/folders/1ZaG2SQyZq6sUAM9R3P0BW6pA0RChVyQ1">COV.05 video/track/maske denetimi</a></li></ul>
<p class="meta">Bu raporun yüzdeleri iki ondalıkla gösterilir; CSV/JSON dosyalarında tam hesap hassasiyeti saklanır. Bilimsel iddialar yalnız belirtilen referans, kapsam, donanım ve zaman sınırı için geçerlidir. Resmî proje ilerlemesi 39/61 olarak korunur; COV.06 ek çalışmadır.</p>
</main></body></html>'''
    (OUT/'COV06_Analysis_Report_TR.html').write_text(report,encoding='utf-8')
    guide='''COV.06 — Sayım hatası, K3 duyarlılığı ve süre analizi

Önce COV06_Analysis_Report_TR.html dosyasını bir tarayıcıda açın.
figures/ PNG ve SVG dosyalarını raporla aynı klasörde tutun.

Doğrulanmış sonuç: üç videoda iki tespit izleyicisi için WAPE %5,04.
K3 dahil: %5,71. Eşleşen iki videoda tespit %6,06; segmentasyon %13,13.
K3 dahil eşleşen sonuçlar: %7,00 ve %14,00. K3 belirsiz kalmaktadır.

Paket yalnız analiz ve gerekli küçük kaynak kanıtlarını içerir; tam videolar
COV.04 ve COV.05 Drive klasörlerinde korunmuştur. Hiçbir model çalıştırılmaz.

Yeniden üretim: ZIP'i tamamen açın. Python 3.10+ ile numpy ve matplotlib
yükleyin. Proje kökünde aşağıdaki dosyaları sırayla çalıştırın:
  python outputs/Odev3_Bidirectional/analyze_cov06_results.py
  python outputs/Odev3_Bidirectional/verify_cov06_analysis.py
  python outputs/Odev3_Bidirectional/present_cov06_analysis.py

Kaynak girdi hash'leri Source_Provenance.json içindedir. Yeniden üretim
yalnız türetilmiş analiz dosyalarını günceller. Bağımsız denetim
COV06_Analysis_Audit.json içinde belgelenmiştir.

CSV: UTF-8 BOM, virgül ayırıcı, sayılarda noktalı ondalık. Türkçe Excel'de
Veri > Metin/CSV seçeneğiyle içe aktarın; yerel ayar dönüşümünü kontrol edin.
Boş yüzde = sıfır referans nedeniyle tanımsız; sıfır hata anlamına gelmez.

Sayımda R1 kullanılır; R2/R3 aynı sayımları verdiği doğrulanmıştır.
Süre: üç run ortalaması ± örnek standart sapma, n=3. FP32 Tesla T4.
İşlem hattı, I/O döngüsü ve H.264 dahil çıktı süreleri birbirinden ayrıdır.
Üç CAL01 ve önceki eksik yürütme ölçütlerden çıkarılmıştır.

Sonraki ek aşama COV.07'dir. Bu paket COV.07'yi başlatmaz.
'''
    (OUT/'START_HERE_TR.txt').write_text(guide,encoding='utf-8')
    print(json.dumps({'report':'COV06_Analysis_Report_TR.html','scientific_figures':4,'formats':['png','svg'],
                      'case_previews':len(list((OUT/'case_previews').glob('*.jpg')))},indent=2))


if __name__=='__main__':
    main()
