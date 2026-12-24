const {chromium}=require('playwright')
const {Chess}=require('../../vendor/chess.js'),fs=require('fs')
;(async()=>{
const browser=await chromium.launch()
try {
const p=await browser.newPage({viewport:{width:644,height:644}})
const frames={}
for(const [side,moves] of [['b',['e4','d5','Bb5+']],['w',['d4','e6','e4','Bb4+']]]){
 const g=new Chess()
 for(const m of moves)g.move(m)
 if(!g.inCheck()||g.turn()!==side)throw Error('check fixture')
 for(const flip of [false,true]){
 const board=g.board().flat()
 const normal=board.map(p=>p?p.color==='w'?p.type.toUpperCase():p.type:'.').join('')
 if(flip)board.reverse()
 const cells=board.map((m,i)=>{
 const target=m&&m.type==='k'&&m.color===side
 const svg=m?fs.readFileSync(__dirname+'/tas/'+m.color+m.type.toUpperCase()+'.svg','base64'):''
 return '<div id="'+(target?'king':i)+'" style="background-color:'+((Math.floor(i/8)+i)%2?'#72938a':'#efeada')+'">'+(m?'<img src="data:image/svg+xml;base64,'+svg+'">':'')+'</div>'
 }).join('')
 await p.setContent('<style>body{margin:0;display:grid;grid-template-columns:repeat(8,1fr);grid-template-rows:repeat(8,1fr);height:100vh}div{position:relative;display:grid;place-items:center}img{position:absolute; width:91%}</style>'+cells)
 for(const [name,css] of Object.entries({base:'',solid:'background:#f1121a!important',glow:'background-image:radial-gradient(red 25%,#ff0000e0 50%,transparent 72%);box-shadow:0 0 12px #f00',ring:'box-shadow:inset 0 0 0 7px red',tint:'background-image:radial-gradient(#ff1919 10%,#fe222283 55%,transparent 72%);filter:drop-shadow(0 0 6px red)'})){
 const key=side+Number(flip)+name
 await p.evaluate(css=>{document.getElementById('king').style.cssText='background-color:#ddd;'+css},css)
 await p.screenshot({path:__dirname+'/'+key+'.jpg',type:'jpeg',quality:93})
 frames[key]=normal
 }
 }
}
fs.writeFileSync(__dirname+'/expected.json',JSON.stringify(frames))
} finally {await browser.close()}
})()
