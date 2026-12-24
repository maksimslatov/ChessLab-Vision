import tempfile,subprocess
from pathlib import Path
s=Path('src/macos/Clock.swift').read_text().split('    func start(')[0]+''' }
let _=NSApplication.shared
for (string,ms) in [("9.4",9400),("0:03.5",3500),("01:20",80000),("3:25,13",205130),("10:09",609000)]{
    precondition(ChessClock.parse(string)==ms)
}
for bad in ["-1:59","12:71","80.2","20","3:20:19","0:00.123"]{
    precondition(ChessClock.parse(bad)==nil)
}
for (time,ms) in [("01:00",60000),("0:08",8000),("02:37",157000)]{
    let im=NSImage(size:NSSize(width:240,height:96))
    im.lockFocus()
    NSColor.darkGray.setFill()
    NSRect(x:0,y:0,width:240,height:96).fill()
    let attr:[NSAttributedString.Key:Any]=[.foregroundColor:NSColor.white,.font:NSFont.monospacedDigitSystemFont(ofSize:64,weight:.semibold)]
    (time as NSString).draw(at:NSPoint(x:17,y:10),withAttributes:attr)
    im.unlockFocus()
    let t=Date()
    let read=ChessClock.read(im.cgImage(forProposedRect:nil,context:nil,hints:nil)!)
    print(time,read as Any,Date().timeIntervalSince(t))
    fflush(stdout)
    precondition(read==ms)
}
'''
with tempfile.TemporaryDirectory() as tmp:
 src=Path(tmp)/'test.swift'
 src.write_text(s)
 subprocess.run(["swiftc",src,"-o",Path(tmp)/"clock"],check=True)
 subprocess.run([Path(tmp)/"clock"],check=True,timeout=15)
