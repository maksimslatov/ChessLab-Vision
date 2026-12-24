'use strict'
const $=id=>document.getElementById(id)
const show=(id,value)=>$(id).textContent=translate(value)
const post=(action,args={})=>window.webkit.messageHandlers.tourney.postMessage({action,...args})
function modeName(value){
 return [...$('mode').options].find(o=>o.value===value)?.text ?? ''
}
const en=()=>language==='en'
const games=n=>en()?n+(n===1?' game':' games'):n+' maç'
const pairs=n=>en()?n+(n===1?' rated pair':' rated pairs'):n+' dereceli çift'
const ranks={'2000':50,'2400':50,'2800':100,'3000':100,'3190':200,'0':200}
const opponent=l=>Number(l)?String(l):translate('Sınırsız')
const percent=p=>p==null?'—':en()?(100*p).toFixed(1)+'%':'%'+(100*p).toFixed(1).replace('.',',')
function duration(seconds){
 const n=Math.round(seconds/60)
 return n<1?translate('1 dk altında'):(n>=60?Math.floor(n/60)+(en()?' h ':' sa '):'')+n%60+(en()?' min':' dk')
}
let model,notice,warning,confirming=false
function benchError(message){
 warning=message
 show('warning',message)
 $('warning').hidden=false
 clearTimeout(notice)
 notice=setTimeout(()=>$('warning').hidden=true,6000)
}
function config(){
 return {kind:$('kind').value,mode:$('mode').value,size:$('size').value,level:$('level').value,seconds:Number($('seconds').value)}
}
function plan(){
 const {kind,mode,size,level}=config()
 const count=(size==='full'?(level==='all'?700:ranks[level]):Number(size)*(level==='all'?6:1))*(mode==='all'?6:1)
 $('clock').hidden=kind==='engine'
 show('method',kind==='engine'?'İki Stockfish süreci aynı hamle süresini kullanır. Ponder kapalıdır.':'ChessQ Lite örnek tahtayı okur. Fare süresi benzetilir. Ekrana veya fareye erişilmez.')
 const busy=model?.starting||model?.items.some(it=>it.progress.state==='running')
 $('start').disabled=!!busy
 show('start',msg(confirming?'Onayla · {0} maç':'{0} maç başlat',count))
 show('plan',busy?'Yeni test için çalışan serinin bitmesini bekle veya onu duraklat.':count>=50?'Uzun seri. Seçtiğin moda göre saatler veya günler sürebilir.':'Aynı açılışla her iki renk oynanır.')
 return count
}
document.querySelectorAll('aside select').forEach(el=>el.onchange=()=>{confirming=false;plan()})
$('start').onclick=()=>{
 if(plan()>=50&&!confirming){confirming=true;plan();return}
 confirming=false
 post('start',{config:config()})
}
$('folder').onclick=()=>post('folder')
$('runs').onchange=()=>post('select',{id:$('runs').value})
$('modeView').onchange=()=>renderBench(model)
$('toggle').onclick=()=>post($('toggle').dataset.action)
function options(el,entries,value){
 const key=JSON.stringify(entries)
 if(el.dataset.key!==key){
  el.replaceChildren(...entries.map(([id,name])=>new Option(name,id)))
  el.dataset.key=key
 }
 if(el.value!==value)el.value=value
}
function renderBench(data){
 const changed=model?.current!==data.current
 model=data
 plan()
 const {items,current,summary,starting}=data
 const selected=items.find(i=>i.id===current)
 options($('runs'),items.map(i=>[i.id,(i.progress.state==='running'?'● ':'')+i.id+' · '+translate(i.config.kind==='screen'?'Görüntü':'Motor')]),current)
 $('empty').hidden=!!selected
 for(const id of ['progress','results','history','toggle','folder','runs'])$(id).hidden=!selected
 if(!selected)return
 const {config:c,progress:p}=selected
 const running=p.state==='running',done=p.done??0,total=p.total??0
 const canResume=['paused','error'].includes(p.state)&&!items.some(i=>i.progress.state==='running')
 $('toggle').hidden=!running&&!canResume
 $('toggle').disabled=starting
 $('toggle').dataset.action=running?'pause':'resume'
 show('toggle',running?'Duraklat':'Devam et')
 show('title',modeName(c.mode)+' · '+(c.kind==='engine'?translate('Motor testi'):translate('Görüntü simülasyonu')+' '+c.seconds/60+' + 0'))
 show('state',translate(starting&&!running?'Başlatılıyor':({running:'Oynanıyor',paused:'Duraklatıldı',error:'Durduruldu',complete:'Tamamlandı'})[p.state])+'   '+done+' / '+(total||'…'))
 $('fill').style.width=(total?100*done/total:0)+'%'
 show('detail',running&&p.mode&&done<total?msg('Maç {0} · {1} · {2} · Rakip {3} · {4} yarım hamle',done+1,modeName(p.mode),p.white?'Beyaz':'Siyah',opponent(p.level),p.ply):'Sonuçlar klasöründe PGN, CSV ve rapor bulunur.')
 $('error').hidden=!p.error
 show('error',p.error||'')
 const modes=Object.keys(summary.modes||{})
 const mode=(!changed&&modes.includes($('modeView').value))?$('modeView').value:modes[0]
 options($('modeView'),modes.map(m=>[m,modeName(m)]),mode||'')
 $('modeView').hidden=modes.length<2
 const r=summary.modes?.[mode]
 $('results').hidden=$('history').hidden=!r
 show('eta','')
 if(!r)return
 const seconds=Object.values(summary.modes).reduce((n,s)=>n+s.seconds,0)
 if(running&&done>=2&&total>done)show('eta',msg('Yaklaşık {0} kaldı',duration(seconds*(total-done)/done)))
 show('caption',modeName(mode)+' · '+games(r.n))
 show('estimate',r.rating??'—')
 show('wins',r.w);show('draws',r.d);show('losses',r.l);show('points',percent(r.p))
 show('interval',!r.pairs?'Tahmin için en az bir dereceli çift gerekiyor.':[pairs(r.pairs),' · ',r.rating==null?['Skor uçta, tek değer yok.',' ' ]:'','%95 aralık',' ',r.low??'−∞',' … ',r.high??'+∞',r.rating>3190?[' · ','En yüksek referansın üzerinde']:''])
 $('rows').replaceChildren()
 for(const l of ['2000','2400','2800','3000','3190','0']){
  if(c.level!=='all'&&c.level!==l)continue
  const t=r.levels[l]||{n:0,w:0,d:0,l:0}
  const row=$('rows').insertRow()
  row.insertCell().textContent=opponent(l)
  const bar=document.createElement('div')
  bar.className='bar'
  for(const [cls,n] of [['win',t.w],['draw',t.d],['loss',t.l]]){
   const part=document.createElement('div')
   part.className=cls;part.style.width=100*n/(t.n||1)+'%';bar.append(part)
  }
  row.insertCell().append(bar)
  for(const val of [t.n,t.w,t.d,t.l,percent(t.p)])row.insertCell().textContent=val
 }
 show('info',['Beyaz',' ',percent(r.white.p),' · ','Siyah',' ',percent(r.black.p),' · ','Oyun süresi',' ',duration(r.seconds),r.frames?[' · ',r.frames,' ','kare',' · ',r.flags,' ','süre aşımı']:''])
 $('recent').replaceChildren(...summary.last.map(g=>{
  const el=document.createElement('span')
  const [label,color]=g.score===1?['G','g']:g.score===0?['M','l']:['B','b']
  el.style.color='var(--'+color+')'
  el.textContent='#'+g.id+' '+translate(label)
  el.title=modeName(g.mode)+' · '+opponent(g.level)+' · '+translate(g.white?'Beyaz':'Siyah')+' · '+g.result
  return el
 }))
}
languageListeners.push(()=>{
 if(model)renderBench(model)
 else plan()
 if(warning)show('warning',warning)
})
plan()
post('ready')
