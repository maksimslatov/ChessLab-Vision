'use strict'
const el=id=>document.getElementById(id)
const send=s=>window.webkit.messageHandlers.engine.postMessage(s)
const cmd=s=>send('cmd '+s)
const panelLabels=new Map()
function show(id,source){
 panelLabels.set(id,source)
 const text=translate(source)
 el(id).textContent=text
 el(id).title=text
}
languageListeners.push(()=>{
 for(const [id,source] of panelLabels)show(id,source)
 renderMoveList()
 paintModes()
})
const initial=new exports.Chess().fen().split(' ')[0]
const names={p:'Piyon',n:'At',b:'Fil',r:'Kale',q:'Vezir',k:'Şah'}
let direct=false,watching=false,hasArea=false,live=false,ready=false,search=null,queued=null
let game=new exports.Chess(),seen='',candidate='',count=0,stable=false,timeout
let automatic=false,expected=null,expiry=null,lastBoard='',arming=false,unreadable=0
const autoSide=()=>el('autoSide').value==='b'?'b':'w'
const autoName=()=>autoSide()==='b'?'Siyah':'Beyaz'
el('autoSide').onchange=()=>{
 if(clock!==null||!el('clearClock').hidden)send('clockClear')
 controls()
}
function controls(){
 const locked=automatic||arming
 for(const id of [...Object.keys(modes),'riskToggle'])el(id).disabled=direct
 el('auto').disabled=!locked&&(!watching||!stable||!ready||direct||game.isGameOver())
 el('auto').className=locked?'running':''
 show('auto',locked?msg('Durdur · {0} · Esc',autoName()):msg('{0}ı otomatik oynat',autoName()))
 for(const id of ['autoSide','orientation','method','side','stock','connect','pickClock','clearClock','ponder'])el(id).disabled=locked||direct&&id==='side'
 el('pickClock').disabled=locked||!watching||!hasArea||direct
 el('ponder').disabled=locked||direct||(live&&!builtIn)
}
// Tactical intensity, not a probability or a replacement for the UCI evaluation.
const material={p:1,n:3,b:3,r:5,q:9,k:20}
function threatLevel(score){
 if(score>=90)return {name:'Kritik',ms:5000}
 if(score>=75)return {name:'Çok yüksek',ms:3000}
 if(score>=60)return {name:'Yüksek',ms:1500}
 if(score>=30)return {name:'Orta',ms:0}
 return {name:'Düşük',ms:0}
}
function evaluateThreat(move,inCheck){
 const after=new exports.Chess(move.after)
 const reasons=[]
 function add(points,reason){reasons.push({points,reason})}
 if(move.san.endsWith('#'))add(100,'Mat')
 else {
   if(inCheck)add(60,'Şahtan çıkış')
   if(after.inCheck())add(65,'Şah çekme')
   if(move.promotion)add(85,'Terfi')
   if(move.captured)add(({p:20,n:40,b:40,r:60,q:85})[move.captured],msg('{0} alma',names[move.captured]))
   // Compare newly attacked targets with the board before this move.
   const before=new exports.Chess(move.before)
   const targets=after.board().flat().filter(p=>p&&p.color!==move.color&&p.type!=='k'&&p.type!=='p'&&
     after.isAttacked(p.square,move.color)&&!before.isAttacked(p.square,move.color))
   if(targets.length>1)add(75,'Çifte saldırı')
   else if(targets.length)add(({q:65,r:45,n:25,b:25})[targets[0].type],msg('{0} tehdidi',names[targets[0].type]))
   let danger=0,reason=''
   for(const reply of after.moves({verbose:true})){
     if(reply.san.endsWith('#')){danger=100;reason='Rakip tek hamlede mat eder';break}
     let risk=reply.san.endsWith('+')?35:0
     let cause='Rakip şah çekebilir'
     if(reply.promotion){risk=90;cause='Rakip terfi edebilir'}
     if(reply.captured){
       const defended=after.isAttacked(reply.to,move.color)
       const loss=material[reply.captured]-(defended?material[reply.piece]:0)
       const points=loss>=8?90:loss>=5?78:loss>=3?60:loss>0?30:12
       if(points>risk){risk=points;cause=msg('{0} riskte',names[reply.captured])}
     }
     if(risk>danger){danger=risk;reason=cause}
   }
   if(danger)add(danger,reason)
 }
 reasons.sort((a,b)=>b.points-a.points)
 const highest=reasons[0]?.points||0
 const extra=reasons.slice(1).reduce((n,r)=>n+(r.points>=60?12:r.points>=30?5:0),0)
 const score=Math.min(100,highest+extra)
 return {move,score,...threatLevel(score),reason:reasons.length?reasons.slice(0,2).flatMap((r,i)=>i?[' · ',r.reason]:[r.reason]):'Sakin hamle'}
}
function rankThreats(position,legal=position.moves({verbose:true})){
 const check=position.inCheck()
 return legal.map(m=>evaluateThreat(m,check)).sort((a,b)=>b.score-a.score)
}
let threats=[],delayJob=null,legalMoves=[]
const modes={ultra:100,bullet:220,blitz:850,standard:700,deep:2500,max:8000}
const fastMode=()=>mode==='bullet'||mode==='ultra'
const skipDelay=()=>fastMode()||mode==='blitz'||(remaining()!==null&&remaining()<15000)
function readPref(key){
 try{return window.localStorage.getItem('lab.'+key)}catch{return null}
}
function savePref(key,value){
 try{window.localStorage.setItem('lab.'+key,value)}catch{}
}
let mode=Object.hasOwn(modes,readPref('mode'))?readPref('mode'):'standard'
function riskPref(){
 const saved=readPref('risk.'+mode)
 return saved==null?!['ultra','bullet','blitz','max'].includes(mode):saved==='on'
}
let riskEnabled=riskPref()
function paintModes(){
 for(const key of Object.keys(modes)){
   el(key).className=mode===key?'active':''
   el(key).setAttribute?.('aria-pressed',String(mode===key))
 }
 el('riskToggle').className=riskEnabled?'active':''
 el('riskToggle').setAttribute?.('aria-checked',String(riskEnabled))
 show('riskLabel',riskEnabled?'Tehdit açık':'Tehdit kapalı')
 show('think',({ultra:'80–160 ms',bullet:'160–400 ms',blitz:'400–1.500 ms',standard:'0,5–1,3 sn',deep:'2–5 sn',max:'5–15 sn'})[mode])
 el('risk').hidden=!riskEnabled
 if(typeof requestAnimationFrame==='function'&&window.webkit?.messageHandlers?.engine){
   requestAnimationFrame(()=>send('panelHeight '+Math.ceil(document.body.getBoundingClientRect().height)))
 }
}
function changeMode(next,toggle=false){
 if(direct||(!toggle&&mode===next))return
 const paused=automatic||arming
 if(paused)stopAuto()
 mode=next
 riskEnabled=toggle?!riskEnabled:riskPref()
 savePref('mode',mode)
 if(toggle)savePref('risk.'+mode,riskEnabled?'on':'off')
 paintModes()
 send('speed '+mode)
 if(stable&&watching)analyse()
 if(paused)show('status','Ayar değişti. Otomatik oyunu tekrar başlat.')
 controls()
}
for(const key of Object.keys(modes))el(key).onclick=()=>changeMode(key)
el('riskToggle').onclick=()=>changeMode(mode,true)
paintModes()
if(mode!=='standard')send('speed '+mode)
const seconds=ms=>()=>language==='en'?(ms/1000)+' s':String(ms/1000).replace('.',',')+' sn'
function showThreat(t){
 show('threat',t?[t.name,' · ',t.score,'/100']:'Tehdit · —')
 el('threat').className=t?(t.score>=75?'hot':t.score>=60?'high':'normal'):''
 show('why',t?t.reason:'')
 show('delay',t?(skipDelay()?'Ek süre yok':t.ms?msg('Ek süre {0}',seconds(t.ms)):'Ek süre yok'):'')
}
function setThreats(rows){
 threats=rows
 el('listToggle').disabled=!rows.length
 show('listToggle',rows.length?msg('Tüm hamleler ({0})',rows.length):'Tüm hamleler')
 el('moveList').hidden=true
 renderMoveList()
}
function renderMoveList(){
 el('moveList').textContent=threats.map(t=>t.move.lan.padEnd(6)+' '+String(t.score).padStart(3)+'/100   '+(t.ms&&!skipDelay()?'+'+translate(seconds(t.ms)):'—')+'\n'+translate(t.reason)).join('\n\n')
}
el('listToggle').onclick=()=>{el('moveList').hidden=!el('moveList').hidden}
function cancelDelay(){
 if(!delayJob)return
 clearTimeout(delayJob.timer)
 delayJob=null
 show('delay','Bekleme iptal')
}
function planAuto(t){
 const m=t.move
 if(!automatic||expected||m.color!==autoSide()||delayJob)return
 if(skipDelay()||!riskEnabled||!t.ms||m.promotion){playAuto(m);return}
 const job={fen:game.fen(),board:lastBoard,end:Date.now()+t.ms}
 delayJob=job
 job.finish=()=>{clearTimeout(job.timer);job.end=0;tick()}
 function tick(){
   if(delayJob!==job)return
   if(!automatic||!stable||!watching||!ready||expected||game.fen()!==job.fen||
      lastBoard!==job.board||game.turn()!==autoSide()){cancelDelay();return}
   const left=job.end-Date.now()
   if(left>0){
     show('delay',msg('{0} kaldı',seconds(Math.ceil(left/100)*100)))
     job.timer=setTimeout(tick,Math.min(100,left))
     return
   }
   delayJob=null
   show('delay','Bekleme bitti')
   playAuto(m)
 }
 tick()
}

function stopAuto(reason){
 endPonder()
 cancelDelay()
 if(automatic||arming)send('disarm')
 automatic=false;arming=false;expected=null;clearTimeout(expiry)
 if(reason)show('status',reason)
 controls()
}
el('auto').onclick=()=>{
 if(automatic||arming){stopAuto('Otomatik oyun durduruldu.');if(stable&&game.turn()!==autoSide())analyse();return}
 if(!stable||!watching||!ready||direct||game.isGameOver())return
 arming=true;controls()
 send('arm '+autoSide()+' '+el('orientation').value+' '+el('method').value)
}
function playAuto(m){
 if(!automatic||expected||m.color!==autoSide()||game.turn()!==autoSide()||!stable||!watching||!ready)return
 if(m.promotion){stopAuto('Terfi hamlesini elle yapıp yeniden başlat.');return}
 expected=m.lan
 show('status',msg('{0} hamlesi doğrulanıyor…',autoName()))
 send('move '+m.lan+' '+lastBoard)
 expiry=setTimeout(()=>stopAuto('Hamle doğrulanamadı. Yönü ve yöntemi kontrol et.'),5500)
}
function clearMove(text,keepPonder=false){
 cancelDelay();legalMoves=[];showThreat(null);setThreats([])
 show('move','—');show('detail',text)
 queued=null
 if(!keepPonder)cancelSearch()
}
function position(board){
 return board.match(/.{8}/g).map(r=>r.replace(/\.+/g,m=>String(m.length))).join('/')
}
function restore(fen,side){
 const rights=fen===initial?'KQkq':'-'
 const g=new exports.Chess(fen+' '+side+' '+rights+' - 0 1')
 const other=side==='w'?'b':'w'
 const king=g.findPiece({type:'k',color:other})[0]
 if(g.isAttacked(king,side))throw Error('illegal')
 return g
}
function followTwoMoves(fen){
 if(!game)return false
 // A piece must leave the first move's source. This avoids a full two-ply search.
 const squares=fen.replaceAll('/','').replace(/[1-8]/g,n=>'.'.repeat(Number(n)))
 for(const first of game.moves({verbose:true})){
   const i=(8-Number(first.from[1]))*8+first.from.charCodeAt(0)-97
   if(squares[i]!=='.' && (squares[i].toUpperCase()===squares[i])===(first.color==='w'))continue
   game.move(first)
   const reply=game.moves({verbose:true}).find(m=>m.after.split(' ')[0]===fen)
   if(reply){game.move(reply);return true}
   game.undo()
 }
 return false
}
function interpret(data){
 let b=data.board
 if(!b||b.length!==64||data.confidence<0.60||!/^([pnbrqkPNBRQK.]+)$/.test(b)||
    b.split('k').length!==2||b.split('K').length!==2||/[pP]/.test(b.slice(0,8)+b.slice(-8))||
    ['P','p'].some(p=>b.split(p).length>9)||[b.replace(/[^A-Z]/g,''),b.replace(/[^a-z]/g,'')].some(x=>x.length>16)){
   if(++unreadable>=(fastMode()?12:5)&&automatic)stopAuto()
   candidate='';count=0;stable=false;clearMove('Tahta doğrulanamadı')
   show('status','Tahtanın tamamı görünmeli. Alanı yeniden seçmeyi dene.');return
 }
 unreadable=0
 let fen=position(b)
 if(fen!==candidate){
   candidate=fen;count=1;stable=false;clearMove('Konum doğrulanıyor…',!!search?.ponder)
   show('status','Taşlar okunuyor…');return
 }
 if(++count!==2)return
 const previous=seen
 let advance=0
 let positionMessage='Sırayı kontrol et. Önceki hamleler bilinmiyor.'
 if(game&&seen===fen){positionMessage='Konum doğrulandı.'}
 else {
   const move=game?.moves({verbose:true}).find(m=>m.after.split(' ')[0]===fen)
   if(move){advance=1;game.move(move);positionMessage=msg('Son hamle · {0} → {1}',move.from,move.to)}
   else if(game?.history({verbose:true}).at(-1)?.before.split(' ')[0]===fen){
     game.undo();positionMessage='Geri alınan hamle algılandı.'
   }else if(followTwoMoves(fen)){
     advance=2;positionMessage=msg('Son iki hamle · {0}',game.history().slice(-2).join('  '))
   }else{
     newGame=!!seen&&seen!==fen
     let side=fen===initial?'w':el('side').value
     try{game=restore(fen,side)}catch{
       try{game=restore(fen,side==='w'?'b':'w')}catch{
         stopAuto();show('status','Geçersiz konum. Tahtayı yeniden seç.');return
       }
     }
     if(fen===initial)positionMessage='Başlangıç konumu tanındı.'
   }
 }
 if(automatic&&fen!==previous){
   const first=advance?game.history({verbose:true}).at(-advance):null
   if(!first||(expected?first.lan!==expected:first.color===autoSide()||advance!==1)){
     stopAuto();positionMessage='Beklenmeyen konum. Sırayı kontrol edip yeniden başlat.'
   }else if(expected){expected=null;clearTimeout(expiry)}
 }
 lastBoard=b;stable=true;seen=fen;el('side').value=game.turn()
 show('status',positionMessage);analyse()
}
let builtIn=false,prediction=null,newGame=false,clock=null
let pondering=readPref('ponder')!=='off'
function showPonder(){
 el('ponder').className=pondering?'active':''
 show('ponder',pondering?'Ponder açık':'Ponder kapalı')
 el('ponder').setAttribute?.('aria-pressed',String(pondering))
}
showPonder()
el('ponder').onclick=()=>{
 pondering=!pondering;savePref('ponder',pondering?'on':'off');showPonder()
 if(!pondering)endPonder()
}
el('pickClock').onclick=()=>send('clockPick')
el('clearClock').onclick=()=>send('clockClear')
function readClock(s){
 const ms=Number(s)
 if(!Number.isFinite(ms)||ms<0||s===''){
   clock=null;show('pickClock',s==='off'?'Saat seç':'Saat okunamadı')
   el('clearClock').hidden=s==='off';return
 }
 clock={ms,at:Date.now()}
 show('pickClock',msg('{0} · Saat',Math.floor(ms/60000)+':'+String(Math.floor(ms/1000)%60).padStart(2,'0')))
 el('clearClock').hidden=false
 if(automatic&&game.turn()===autoSide()&&ms<15000){
   if(delayJob)delayJob.finish()
   if(search&&!search.ponder&&!search.cancelled&&ms<15000&&!search.stopping&&(ms<4000||Date.now()-search.started>=100)){
     search.stopping=true;cmd('stop')
   }
 }
}
function remaining(){
 if(!clock||Date.now()-clock.at>2200)return null
 return Math.max(0,clock.ms-(Date.now()-clock.at))
}
function budget(position,legal){
 const base=modes[mode]
 const available=position.turn()===autoSide()?remaining():null
 const ply=position.moveNumber()
 const tactical=position.inCheck()||legal.some(m=>m.promotion||m.captured==='q')||
        (legal.length<=5&&legal.length>1)
 let ms=base
 if(builtIn||available!==null||['ultra','blitz','max'].includes(mode)){
   if(available!==null&&available<4000)return 45
   const [min,max]={ultra:[80,160],bullet:[160,400],blitz:[400,1500],standard:[500,1300],deep:[2000,5000],max:[5000,15000]}[mode]
   ms=tactical?max:ply<=6?min:base
   if(available!==null){
     // Reserve time for screen recognition, validation and pointer events.
     const turns=Math.max(12,Math.min(38,52-ply))
     const allowance=Math.max(45,(available-1200)/turns-(fastMode()?330:600))
     const room=ply<=6&&!tactical?min:Math.max(ms,allowance*(tactical?1.45:0.82))
     ms=Math.min(max,room,Math.max(45,allowance*1.35))
     if(available<15000)ms=Math.min(ms,100)
   }
 }
 return Math.round(ms)
}
function uciPosition(position,extra=''){
 const h=position.history({verbose:true})
 const root=h.length?h[0].before:position.fen()
 const moves=h.map(m=>m.lan)
 if(extra)moves.push(extra)
 return 'position fen '+root+(moves.length?' moves '+moves.join(' '):'')
}
function cancelSearch(){
 if(!search||search.cancelled)return
 clearTimeout(search.timer)
 search.cancelled=true
 if(!search.stopping)cmd('stop')
}
function endPonder(){
 prediction=null
 if(search?.ponder)cancelSearch()
}
function startPonder(){
 if(!automatic||!builtIn||!pondering||!ready||search||!prediction||prediction.after!==game.fen())return
 const reply=legalMoves.find(m=>m.lan===prediction.reply)
 prediction=null
 if(!reply)return
 const predicted=new exports.Chess(reply.after)
 if(predicted.isGameOver())return
 const ms=budget(predicted,predicted.moves({verbose:true}))
 const job=search={fen:reply.after,ponder:true,cancelled:false,ms}
 cmd(uciPosition(game,reply.lan));cmd('go ponder movetime '+ms)
 show('metrics',msg('Rakip bekleniyor · {0} inceleniyor',reply.lan))
 job.timer=setTimeout(()=>{
   if(search===job&&job.ponder){cancelSearch();show('metrics','Ön analiz tamamlandı')}
 },fastMode()?5000:15000)
}
function analyse(){
 if(!stable||!watching||!game)return
 const hit=automatic&&search?.ponder&&!search.cancelled&&game.fen()===search.fen&&game.turn()===autoSide()
 clearMove('Motor bekleniyor…',hit)
 if(game.isGameOver()){cancelSearch();stopAuto('Oyun bitti.');show('detail',game.isCheckmate()?'Şah mat':'Berabere');return}
 legalMoves=game.moves({verbose:true})
 if(automatic&&(game.turn()!==autoSide()||expected)){
    show('detail',expected?'Hamle kontrol ediliyor…':(autoSide()==='w'?'Siyahın hamlesi bekleniyor':'Beyazın hamlesi bekleniyor'))
    if(!expected)startPonder()
 }else if(ready){
   if(hit){
     const job=search
     clearTimeout(job.timer);job.ponder=false;job.started=Date.now()
     show('detail','Tahmin doğru · analiz sürüyor')
     cmd('ponderhit')
     job.timer=setTimeout(()=>{
       if(search===job&&!job.cancelled&&!job.stopping){job.stopping=true;cmd('stop')}
     },budget(game,legalMoves))
   }else{
     queued=game.fen();startSearch()
   }
 }
 if(riskEnabled&&!threats.length&&legalMoves.length&&stable)setThreats(rankThreats(game,legalMoves))
}
function startSearch(){
 if(search||!queued||!ready||!stable||!watching)return
 search={fen:queued,cancelled:false,started:Date.now()};queued=null
 show('detail','Analiz ediliyor…')
 if(newGame){cmd('ucinewgame');newGame=false}
 if(legalMoves.length===1){
   if(riskEnabled)setThreats(rankThreats(game,legalMoves))
   show('metrics','Tek yasal hamle')
   output('bestmove '+legalMoves[0].lan)
   return
 }
 const ms=budget(game,legalMoves)
 show('metrics',msg('{0} ms · {1} hamle kaydedildi',ms,game.history().length))
 cmd(uciPosition(game));cmd('go movetime '+ms)
}
function output(s){
 if(s==='uciok'){cmd('isready');return}
 if(s==='readyok'){clearTimeout(timeout);ready=true;analyse();return}
 if(!s.startsWith('bestmove '))return
 const current=search;search=null
 if(current)clearTimeout(current.timer)
 if(current&&!current.cancelled&&!current.ponder&&stable&&watching&&current.fen===game.fen()){
   const lan=s.split(/\s+/)[1]
   const m=legalMoves.find(m=>m.lan===lan)
   const choice=threats.find(t=>t.move.lan===lan)
   if(m){
     const reply=s.match(/\bponder\s+([a-h][1-8][a-h][1-8][qrbn]?)/)?.[1]
     prediction=reply&&automatic?{reply,after:m.after}:null
     show('move',m.from+' → '+m.to+(m.promotion?'='+m.promotion.toUpperCase():''))
     show('detail',[m.color==='w'?'Beyaz':'Siyah',' · ',names[m.piece],m.promotion?[' → ',names[m.promotion]]:'',m.san.endsWith('#')?[' · ','Mat']:m.san.endsWith('+')?[' · ',()=>language==='en'?'Check':'Şah']:''])
     if(riskEnabled&&choice){showThreat(choice);planAuto(choice)}else playAuto(m)
   }else {stopAuto();show('detail','Motor geçerli bir hamle vermedi')}
 }
 startSearch()
}
function receive(kind,s){
 try{handle(kind,s)}finally{controls()}
}
function handle(kind,s){
 if(kind==='clock'){readClock(s);return}
 if(kind==='metrics'){if(search&&!search.cancelled&&!search.ponder)show('metrics',s.includes('|')?msg('Derinlik {0} · {1} bin · {2} ms{3}',...s.split('|')):s);return}
 if(kind==='access'){
   const granted=s==='on'
   show('axState',granted?'Erişilebilirlik açık':'Erişilebilirlik kapalı')
   el('axState').className=granted?'granted':'needed'
   el('axSettings').hidden=granted
   if(granted&&String(panelLabels.get('status')).startsWith('Erişilebilirlik kapalı'))show('status','İzin algılandı. Otomatik oyunu başlatabilirsin.')
   return
 }
 if(kind==='power'){builtIn=true;show('power',s.includes('|')?msg('{0} iş parçacığı · {1}',...s.split('|')):s);return}
 if(kind==='sharing'){show('status',s);show('state','Ekran paylaşımı');return}
 if(kind==='halt'){stopAuto(s);if(stable&&game.turn()!==autoSide())analyse();return}
 if(kind==='armed'){
   if(!arming||!stable||!watching||!ready){send('disarm');stopAuto('Konumu tekrar kontrol et.');return}
   arming=false;automatic=true
   show('status',msg('{0} · {1} otomatik oynuyor.',s,autoName()));analyse();return
 }
 if(kind==='played'){if(automatic&&expected)show('status',s);return}
 if(!['line','vision'].includes(kind))stopAuto()

 if(kind==='line'){
   if(direct){
     const m=s.match(/^(?:bestmove +)?([a-h][1-8])[- ]?([a-h][1-8])([qrbn]?)(?: |$)/i)
     if(m){show('move',m[1]+' → '+m[2]+m[3]);show('detail','Motordan gelen öneri')}
     else if(s)show('status',s)
   }else output(s)
   return
 }
 if(kind==='direct'||kind==='open'||kind==='closed'){
   builtIn=false;newGame=false;show('power','Oyun ortasında sırayı kontrol et.')
   const old=direct
   direct=kind==='direct'
   el('pick').disabled=direct;el('side').disabled=direct
   if(direct||old){
     watching=false;stable=false;ready=false;search=null;queued=null;live=direct
     clearTimeout(timeout)
     el('pause').disabled=!direct&&!hasArea
     el('state').className=direct?'live':''
     show('state',direct?'● Bağlı':'Bekliyor')
     show('pause',direct?'Durdur':'Devam et')
     show('status',direct?'Ekranı seçtiğin motor okuyor.':'İzleme kapalı.')
     show('engine',s)
     if(direct){clearMove('Motor çıktısı bekleniyor…');return}
     if(kind==='closed')return
   }
 }
 if(kind==='open'||kind==='closed'){
   clearTimeout(timeout)
   live=kind==='open';ready=false;search=null;queued=null
   show('engine',s.includes('stockfish-macos')?'Stockfish':s)
   if(live){
     clearMove('Motor hazırlanıyor…');cmd('uci')
     timeout=setTimeout(()=>{if(!ready)show('detail','UCI yanıtı alınamadı')},8000)
   }else clearMove('Motor bağlantısı kapalı')
   return
 }
 if(kind==='vision'){
   if(watching){
     const frame=JSON.parse(s)
     interpret(frame)
   }
   return
 }
 watching=kind==='watch';stable=false;candidate='';count=0
 if(watching){hasArea=true;if(!live)send('stock')}
 el('settings').hidden=kind!=='permission'
 el('engines').hidden=kind==='permission'
 el('pause').disabled=!hasArea
 el('state').className=watching?'live':''
 show('state',watching?'● İzliyor':'Bekliyor')
 show('pause',watching?'Duraklat':'Devam et')
 show('metrics','Analiz bekleniyor');show('status',s);clearMove(watching?'Görüntü bekleniyor…':'İzleme kapalı')
}
el('pick').onclick=()=>{receive('paused','Alan seçiliyor…');send('pick')}
el('settings').onclick=()=>send('settings')
el('pause').onclick=()=>{stopAuto();send(direct?'stop':watching?'pause':'resume')}
el('stock').onclick=()=>send('stock')
el('connect').onclick=()=>send('choose')
el('side').onchange=()=>{
 if(!game||!stable)return
 newGame=true
 try{game=restore(seen,el('side').value);show('status','Sıra elle güncellendi.');analyse()}
 catch{el('side').value=game.turn();show('status','Şah altında olan taraf hamle yapmalı.')}
}

el('axSettings').onclick=()=>send('accessSettings')
if(window.webkit?.messageHandlers?.engine)send('accessStatus')
