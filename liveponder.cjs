const {Chess}=require('./chess.js'),vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
const sf=[process.env.HOME+'/Library/Application Support/ChessLabVision/stockfish',process.env.HOME+'/Library/Application Support/org.encroissant.app/engines/stockfish/stockfish-macos-universal','/opt/homebrew/bin/stockfish'].find(p=>fs.existsSync(p))
const tb=process.env.HOME+'/Library/Application Support/ChessLabVision/Syzygy'
const child=require('child_process').spawn(sf)
const sent=[],els={},g=new Chess(),out=[]
function postMessage(s){
 sent.push(s)
 if(s.startsWith('cmd ')) {
   let line=s.slice(4)
   if(line==='isready')child.stdin.write(['Threads value 10','Hash value 1024','Ponder value true','SyzygyPath value '+tb,'SyzygyProbeLimit value 5'].map(t=>'setoption name '+t+'\n').join(''))
   child.stdin.write(line+'\n')
 }
}
const c=vm.createContext({exports:{Chess},window:{webkit:{messageHandlers:{engine:{postMessage}}},document:{}},document:{getElementById:id=>els[id]??={value:'w'}},setTimeout,clearTimeout})
const run=s=>vm.runInContext(s,c)
run(fs.readFileSync('panel.js','utf8'))
const trace=require('readline').createInterface({input:child.stdout})
trace.on('line',line=>{
 if(line.startsWith('info string Found'))console.log(line)
 if(line.startsWith('bestmove')){console.log(line);out.push(line)}
 if(line.startsWith('info '))return
 c.receive('line',line)
})
const wait=async condition=>{
 const started=Date.now()
 while(!condition()){
   await new Promise(r=>setTimeout(r,10))
   if(Date.now()-started>4500)throw Error(JSON.stringify(sent.slice(-8)))
 }
}
function see(){
 let board=g.fen().split(' ')[0].replaceAll('/','').replace(/[1-8]/g,n=>'.'.repeat(+n))
 for(let i=0;i<2;i++)c.receive('vision',JSON.stringify({board,confidence:1}))
}
async function test(){
 els.bullet.onclick()
 c.receive('watch','');c.receive('open','sf');c.receive('power','test')
 await wait(()=>run('ready'))
 see()
 await wait(()=>out.length>0)
 els.auto.onclick();c.receive('armed','test')
 for(let i=0;i<3;i++){
   const played=()=>sent.filter(s=>s.startsWith('move '))
   await wait(()=>played().length===i+1)
   let m=played()[i].split(' ')[1]
   g.move(m);see()
   if(i===2)break
   await wait(()=>run('!!search?.ponder'))
   const prediction=out.at(-1).split(' ')[3]
   const opponent=i===0?prediction:g.moves({verbose:true}).find(r=>r.lan!==prediction).lan
   await new Promise(r=>setTimeout(r,330))
   g.move(opponent);see()
   assert.equal(sent.at(-1),i===0?'cmd ponderhit':'cmd stop')
 }
 assert.equal(run('game.fen()'),g.fen())
 console.log('STOCKFISH PONDER PASS',g.history())
}
test().then(()=>{c.receive('halt','done');child.stdin.end('quit\n');setTimeout(()=>process.exit(0),100)}).catch(e=>{console.log(e);child.kill();process.exit(1)})
