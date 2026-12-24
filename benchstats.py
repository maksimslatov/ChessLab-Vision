"""Summaries of completed, color-balanced pairs. No external rating pool assumed."""
import math,json,csv
from collections import defaultdict,Counter
from pathlib import Path
def invert(levels,score):
    if score<=0 or score>=1:return None
    counts=Counter(levels)
    lo,hi=-10000.,10000.
    for _ in range(50):
        mid=(lo+hi)/2
        points=sum(n/(1+10**((rating-mid)/400)) for rating,n in counts.items())
        if points<len(levels)*score:lo=mid
        else:hi=mid
    return round((hi+lo)/2)
def row(games):
    n=len(games)
    w=sum(g['score']==1 for g in games)
    l=sum(g['score']==0 for g in games)
    return dict(n=n,w=w,d=n-w-l,l=l,p=(w+(n-w-l)/2)/n if n else None)
def stats(games):
    result=row(games)
    result['levels']={str(level):row([g for g in games if g['level']==level]) for level in sorted(set(g['level'] for g in games))}
    paired=defaultdict(dict)
    for g in games:
        if g['level']>0:paired[g['level'],g['pair']][g['white']]=g['score']
    pairs=[(lvl,(scores[True]+scores[False])/2) for (lvl,i),scores in paired.items() if len(scores)==2]
    result['pairs']=len(pairs)
    if pairs:
        levels,points=zip(*pairs)
        q=sum(points)/len(points)
        margin=math.sqrt(math.log(40)/(2*len(points)))
        result.update(rating=invert(levels,q),low=invert(levels,q-margin),high=invert(levels,q+margin),pairedScore=q)
    result['frames']=sum(g['frames'] for g in games)
    result['flags']=sum(g['why']=='Time forfeit' for g in games)
    result['seconds']=round(sum(g['seconds'] for g in games))
    result['white']=row([g for g in games if g['white']])
    result['black']=row([g for g in games if not g['white']])
    return result

def summarize(games):
    modes={m:stats([g for g in games if g['mode']==m]) for m in dict.fromkeys(g['mode'] for g in games)}
    return dict(modes=modes,total=row(games),last=[{k:v for k,v in g.items() if k!='pgn'} for g in games[-8:][::-1]])
def export(folder,games):
    summary=summarize(games)
    tmp=folder/'summary.tmp'
    tmp.write_text(json.dumps(summary,ensure_ascii=False));tmp.replace(folder/'summary.json')
    fields=['id','mode','level','pair','white','score','result','why','plies','seconds','frames']
    tmp=folder/'results.tmp'
    with tmp.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore')
        w.writeheader();w.writerows(games)
    tmp.replace(folder/'results.csv')
    lines=['# ChessLab Vision • Turnuva sonuçları','',f"Tamamlanan maç sayısı {len(games)}.",'']
    for mode,st in summary['modes'].items():
        lines.extend(['## '+mode.title(),'',f"{st['w']} galibiyet, {st['d']} beraberlik, {st['l']} yenilgi. Puan oranı %{100*st['p']:.1f}.",''])
        if st['pairs']:
            elo=st.get('rating')
            lines.append(f"{st['pairs']} dengeli çift. Yerel performans tahmini {elo if elo is not None else 'için skor uçta, sonlu değer yok'}. %95 aralık {st.get('low') or '−∞'} ile {st.get('high') or '+∞'} arasında.")
        lines+=['','| Referans | Maç | G | B | M | Puan |','|---|---:|---:|---:|---:|---:|']
        for level,r in st['levels'].items():
            lines.append(f"| {level if level!='0' else 'Sınırsız'} | {r['n']} | {r['w']} | {r['d']} | {r['l']} | %{100*r['p']:.1f} |")
        lines+=['']
    lines+=['## Yöntem','','Her çift aynı açılışı ters renklerle oynar. Referanslar Stockfish UCI_Elo ayarlarıdır. Sınırsız motor ve tamamlanmamış çiftler tahmine dahil edilmez. Beklenen toplam puan ile gözlenen toplam puan eşleştirilir. Aralık, bağımsız çiftler varsayımı altında Hoeffding eşitsizliğinden hesaplanır. Uç skorlar veya az maç varsa sınır açık kalabilir. Referansların kalibrasyon belirsizliği ve tekrarlanan açılışların etkisi aralığa dahil değildir. Sonuç FIDE veya çevrimiçi platform puanı değildir.','', 'Motor testinde iki taraf aynı hamle bütçesiyle ve Ponder kapalı oynar. Görüntü testinde yerel örnek tahta, gerçek ChessQ Lite ve benzetilmiş fare süreleri kullanılır. Sistem faresi hareket etmez.']
    tmp=folder/'report.tmp';tmp.write_text('\n'.join(lines)+'\n');tmp.replace(folder/'Rapor.md')
