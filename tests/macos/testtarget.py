import subprocess,tempfile,sys
from pathlib import Path
s=Path('src/macos/Autoplay.swift').read_text().split('struct BoardMove')[0]
s+='''
let area=CGRect(x:614,y:250,width:600,height:600)
let owners:[CGWindowID:pid_t]=[11:44,12:55,13:getpid()]
func check(_ cover:CGRect,_ other:CGWindowID)->Result<BoardWindow,BoardWindow.Obstruction>{
    BoardWindow.resolve(area,owners:owners,lookup:{cover.contains($0) ? other : 11})
}
let edge=CGRect(x:1201,y:229,width:53,height:48)
assert(edge.intersects(area))
assert((try? check(edge,13).get())==BoardWindow(id:11,pid:44))
let covered=CGRect(x:1150,y:250,width:120,height:90)
if case .failure(.panel)=check(covered,13) {}else{fatalError("panel")}
if case .failure(.other)=check(covered,12) {}else{fatalError("other")}
if case .failure(.unavailable)=check(covered,0) {}else{fatalError("missing")}
print("PASS: edge overlap, panel blocker, foreign window, missing target")
if CommandLine.arguments.contains("--live"){
    let _=NSApplication.shared
    print("Resolved",BoardWindow.visible(over:area))
    print("Edge",BoardWindow.hit(CGPoint(x:1209,y:256)))
    print("Obstructed",BoardWindow.visible(over:area.offsetBy(dx:150,dy:0)))
}
'''
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'target.swift'
    src.write_text(s)
    subprocess.run(['swift',src,*sys.argv[1:]],check=True)
