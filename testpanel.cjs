const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs')
const els={},sent=[]
const c=vm.createContext({exports:require('./chess.js'),window:{webkit:{messageHandlers:{engine:{postMessage:s=>sent.push(s)}}}},document:{getElementById:id=>els[id]??={value:'w'}},setTimeout,clearTimeout})
vm.runInContext(fs.readFileSync('panel.js','utf8'),c)
const g=new c.exports.Chess()
function frame(){
 const b=g.fen().split(' ')[0].replaceAll('/','').replace(/[1-8]/g,n=>'.'.repeat(+n))
 for(let i=0;i<2;i++)c.receive('vision',JSON.stringify({board:b,confidence:1}))
}
c.receive('watch','');c.receive('open','sf');c.receive('line','readyok');frame()
assert(sent.includes('cmd position fen '+g.fen()))
g.move('e4');g.move('e5');frame()
assert.equal(els.side.value,'w')
c.receive('line','bestmove e2e4')
assert.equal(els.move.textContent,'—')
assert(sent.includes('cmd position fen '+new c.exports.Chess().fen()+' moves e2e4 e7e5'))
c.receive('line','bestmove g1f3')
assert.equal(els.move.textContent,'g1 → f3')
for(let m of ['Nf3','Nc6','Bc4','Nf6','O-O']){g.move(m);frame();assert.equal(vm.runInContext('game.fen()',c),g.fen())}
c.receive('direct','test');c.receive('line','a7a5');assert.equal(els.move.textContent,'a7 → a5')
console.log('PASS')
