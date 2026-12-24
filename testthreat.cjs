const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs')
const src=fs.readFileSync('panel.js','utf8')
function setup(san,side){
 const els={},sent=[],jobs=new Map()
 let now=0,n=0
 function tick(ms){
   const end=now+ms
   while(true){
     const next=[...jobs.entries()].sort((a,b)=>a[1].at-b[1].at)[0]
     if(!next||next[1].at>end)break
     const [id,job]=next
     jobs.delete(id);now=job.at;job.fn()
   }
   now=end
 }
 const c=vm.createContext({exports:require('./chess.js'),window:{webkit:{messageHandlers:{engine:{postMessage:s=>sent.push(s)}}}},document:{getElementById:id=>els[id]??={value:'w'}},Date:{now:()=>now},setTimeout(fn,ms){jobs.set(++n,{at:now+ms,fn});return n},clearTimeout(id){jobs.delete(id)}})
 const run=s=>vm.runInContext(s,c)
 run(src)
 const game=new c.exports.Chess()
 for(const m of san)game.move(m)
 run("game.load('"+game.fen()+"')")
 run("seen=game.fen().split(' ')[0]")
 const frame=()=>{
  const board=game.fen().split(' ')[0].replaceAll('/','').replace(/[1-8]/g,n=>'.'.repeat(+n))
  c.receive('vision',JSON.stringify({board,confidence:1}))
 }
 c.receive('watch','');c.receive('open','sf');c.receive('line','readyok');frame();frame()
 assert.equal(run('threats.length'),game.moves().length)
 assert(run('threats.every(t=>t.score>=0&&t.score<=100)'))
 els.autoSide.value=side
 els.auto.onclick();c.receive('armed','game')
 c.receive('line','bestmove '+game.moves({verbose:true})[0].lan)
 return {game,els,tick,c,frame,run,moves:()=>sent.filter(s=>s.startsWith('move '))}
}
const mate=()=>setup(['f3','e5','g4'],'b')
let x=mate()
for(const [score,ms] of [[0,0],[59,0],[60,1500],[74,1500],[75,3000],[89,3000],[90,5000],[100,5000]])assert.equal(x.c.threatLevel(score).ms,ms)
x.c.receive('line','bestmove d8h4')
assert.equal(x.els.threat.textContent,'Kritik · 100/100')
assert.equal(x.els.delay.textContent,'5 sn kaldı')
x.tick(4999);assert.equal(x.moves().length,0)
x.tick(1);assert.equal(x.moves().length,1)
x.tick(500);assert.equal(x.moves().length,1)
for(const action of ['stop','halt','vision','pause','engine']){
 x=mate()
 x.c.receive('line','bestmove d8h4')
 x.tick(2000)
 if(action==='stop')x.els.auto.onclick()
 if(action==='halt')x.c.receive('halt','stop')
 if(action==='pause')x.els.pause.onclick()
 if(action==='vision'){x.game.move('Nc6');x.frame()}
 if(action==='engine')x.c.receive('closed','closed')
 x.tick(8000)
 assert.equal(x.moves().length,0,action)
}
for(const [san,side,lan,ms] of [[['e4','d5','exd5','Qxd5','Nc3'],'b','c8e6',3000],[['e4','d5','Bb5+'],'b','c7c6',1500],[['e4','e5','Bc4','Nc6','Qh5','Nf6'],'w','h5f7',5000]]){
 x=setup(san,side);x.c.receive('line','bestmove '+lan)
 console.log(lan,x.els.threat.textContent,x.els.why.textContent,x.els.delay.textContent)
 x.tick(ms-1);assert.equal(x.moves().length,0)
 x.tick(1);assert.equal(x.moves().length,1)
}
console.log('THREAT PASS')
