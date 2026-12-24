# Exercise native event scheduling with a recording sink, without posting mouse events.
from pathlib import Path
import tempfile,subprocess
s=Path('src/macos/Autoplay.swift').read_text()
s=s[:s.index('        guard let event=')]+'''        recorded.append((type,pt))
'''+s[s.index('        if type == .leftMouseDown'):]
s=s.replace('        event.post(tap:.cghidEventTap)','')
s=s[:s.index('    func arm(')]+s[s.index('    func scheduleMove'):]
s=s[:s.index('                guard NSWorkspace')]+'''                guard allowed else {
'''+s[s.index('                    self.halt("Oyun önde'):]
s+='''
var recorded=[(CGEventType,CGPoint)]()
var allowed=true
class Controller {
 func capture() {}
 let player=AutoPlayer()
 let region:CGRect?=CGRect(x:100,y:200,width:800,height:800)
 var lastVision="{\\"board\\":\\"rnbqkbnrpppppppp................................PPPPPPPPRNBQKBNR\\",\\"confidence\\":1}"
 func emit(_ kind:String,_ value:String){}
}
let c=Controller()
c.player.target=BoardWindow(id:1,pid:1)
let board="rnbqkbnrpppppppp................................PPPPPPPPRNBQKBNR"
for black in [true,false] {
 for flipped in [true,false] {
  for drag in [true,false] {
   c.player.enabled=true
   c.player.fast=flipped
   c.player.black=black
   c.player.flipped=flipped
   c.player.drag=drag
   c.scheduleMove("move "+(black ? "e7e5":"e2e4")+" "+board)
   let m=c.player.pending!
   c.confirmPending(nil,reading:c.lastVision)
   c.confirmPending(UUID(),reading:c.lastVision)
   assert(c.player.pending != nil && recorded.isEmpty)
   c.confirmPending(m.key,reading:c.lastVision)
   assert(c.player.pending==nil)
   RunLoop.current.run(until:Date().addingTimeInterval(0.48))
   let x:CGFloat=flipped ? 450:550
   assert(recorded.first!.1==CGPoint(x:x,y:black != flipped ? 350:850))
   assert(recorded.last!.1==CGPoint(x:x,y:black != flipped ? 550:650))
   assert(recorded.filter{$0.0 == .leftMouseDown}.count==(drag ? 1:2))
   assert(recorded.filter{$0.0 == .leftMouseDragged}.count==(drag ? 8:0))
   assert(c.player.pressed==nil)
   recorded.removeAll()
   c.scheduleMove("move "+(black ? "e2e4":"e7e5")+" "+board)
   assert(!c.player.enabled && c.player.pending==nil)
  }
 }
}
for invalid in [c.lastVision.replacingOccurrences(of:"rnbq",with:"r.bq"),c.lastVision.replacingOccurrences(of:":1}",with:":0.4}"),"{}"] {
 c.player.enabled=true
 c.scheduleMove("move e2e4 "+board)
 c.confirmPending(c.player.pending!.key,reading:invalid)
 assert(!c.player.enabled && c.player.pending==nil && recorded.isEmpty)
}
c.player.enabled=true
allowed=false
c.scheduleMove("move e2e4 rnbqkbnrpppppppp................................PPPPPPPPRNBQKBNR")
c.performMove(c.player.pending!)
RunLoop.current.run(until:Date().addingTimeInterval(0.45))
assert(recorded.isEmpty && !c.player.enabled)
print("PASS")
'''
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'test.swift'
    path.write_text(s)
    subprocess.run(['swift',path],check=True)
