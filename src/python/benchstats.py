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

    for language,filename in [('tr','Rapor.md'),('en','Report.md')]:
        tmp=folder/(filename+'.tmp')
        tmp.write_text(report(summary,language))
        tmp.replace(folder/filename)


def report(summary,language):
    en=language=='en'
    total=summary['total']['n']
    title='Tournament results' if en else 'Turnuva sonuçları'
    lines=['# ChessLab Vision · '+title,'',
           f'Completed games · {total}' if en else f'Tamamlanan maç sayısı {total}.','']
    def percent(n):
        return f"{100*n:.1f}%" if en else f"%{100*n:.1f}".replace('.',',')
    for mode,st in summary['modes'].items():
        mode_name=mode.title() if en else {'standard':'Standart','deep':'Derin','max':'Maksimum'}.get(mode,mode.title())
        lines.extend(['## '+mode_name,''])
        wins,draws,losses=st['w'],st['d'],st['l']
        lines.append(f"Wins {wins} · Draws {draws} · Losses {losses} · Score {percent(st['p'])}" if en else
                     f"{wins} galibiyet, {draws} beraberlik, {losses} yenilgi. Puan oranı {percent(st['p'])}.")
        if st['pairs']:
            estimate=st.get('rating') or ('Unbounded' if en else 'Sonlu değer yok')
            bounds=f"{st.get('low') or '−∞'} … {st.get('high') or '+∞'}"
            lines.extend(['', f"Rated pairs {st['pairs']} · Local estimate {estimate} · 95% interval {bounds}" if en else
                          f"{st['pairs']} dereceli çift · Yerel tahmin {estimate} · %95 aralık {bounds}"])
        lines.extend(['','| Opponent | Games | W | D | L | Score |' if en else '| Referans | Maç | G | B | M | Puan |',
                      '|---|---:|---:|---:|---:|---:|'])
        for level,r in st['levels'].items():
            label=level if level!='0' else ('Unrestricted' if en else 'Sınırsız')
            lines.append(f"| {label} | {r['n']} | {r['w']} | {r['d']} | {r['l']} | {percent(r['p'])} |")
        lines.append('')
    if en:
        lines.extend(['## Method','',
            'Each pair repeats the opening with reversed colors. Reference levels are Stockfish UCI_Elo settings. '
            'The estimate matches expected to observed points for complete rated pairs only. It excludes unrestricted games. '
            'The Hoeffding interval assumes independent pairs and may have open bounds. '
            'It omits calibration uncertainty and shared openings. The result cannot establish a FIDE or online rating.','',
            'Engine matches use equal move budgets and no pondering. Vision tests use simulated boards, ChessQ Lite and simulated input timing. The pointer stays still.'])
    else:
        lines.extend(['## Yöntem','',
            'Her çift aynı açılışı ters renklerle oynar. Referanslar Stockfish UCI_Elo ayarlarıdır. '
            'Sınırsız motor ve tamamlanmamış çiftler tahmine dahil edilmez. Beklenen toplam puan ile gözlenen toplam puan eşleştirilir. '
            'Aralık, bağımsız çiftler varsayımı altında Hoeffding eşitsizliğinden hesaplanır. Sınır açık kalabilir. '
            'Referansların kalibrasyon belirsizliği ve tekrarlanan açılışların etkisi aralığa dahil değildir. '
            'Sonuç FIDE veya çevrimiçi platform puanı değildir.','',
            'Motor testinde iki taraf aynı hamle bütçesiyle ve Ponder kapalı oynar. Görüntü testinde yerel örnek tahta, gerçek ChessQ Lite ve benzetilmiş fare süreleri kullanılır. Sistem faresi hareket etmez.'])
    return '\n'.join(lines)+'\n'
