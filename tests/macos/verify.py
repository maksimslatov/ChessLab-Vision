from pathlib import Path
import tempfile,subprocess,shutil
tmp=Path(tempfile.mkdtemp())
app=tmp/'Test.app'
shutil.copytree('.build/Panel',app)
subprocess.run(['plutil','-replace','CFBundleIdentifier','-string','io.github.maksimslatov.ChessLabVision.Tests',app/'Contents/Info.plist'],check=True)
s=Path('src/macos/main.swift').read_text().replace('window.makeKeyAndOrderFront(nil)','''window.makeKeyAndOrderFront(nil)
 DispatchQueue.main.asyncAfter(deadline:.now()+0.8){
 self.selectArea()
 precondition(!self.pickers.isEmpty)
 self.finishPick(nil)
 self.region=CGRect(x:0,y:0,width:644,height:644)
 self.resumeCapture()
 }
 for delay in [5.0,8.5,11.5] {
 DispatchQueue.main.asyncAfter(deadline:.now()+delay){
 self.web.evaluateJavaScript("[document.body.innerText,document.documentElement.scrollHeight,game?.fen()]"){ v,e in
 print(v as Any,e as Any)
 if delay>10 {NSApp.terminate(nil)}
 }
 }
 }''')
(tmp/'main.swift').write_text(s)
c=Path('src/macos/Capture.swift').read_text().replace('extension Controller {','var tick=0\nextension Controller {').replace('configureCapture(id)','beginTimer()')
c=c[:c.rindex('        if sharing.isActive {')]+'''        tick+=1
        let file=tick<=4 ? 0 : tick<=11 ? 1 : 2
        let image=NSImage(contentsOfFile:"'''+str(Path.cwd())+'''/tests/fixtures/"+["w0base","w0ring","w0solid"][file]+".jpg")!.cgImage(forProposedRect:nil,context:nil,hints:nil)
        let error:Error?=nil
        deliver(image,error)
    }
}
'''
(tmp/'Capture.swift').write_text(c)
exe=app/'Contents/MacOS/Lab'
subprocess.run(['swiftc','-target','arm64-apple-macos15.2',tmp/'main.swift',tmp/'Capture.swift','src/macos/Autoplay.swift','src/macos/Sharing.swift','src/macos/Clock.swift','src/macos/EloCenter.swift','src/macos/Language.swift','-o',exe],check=True)
subprocess.run(['codesign','-fs','-',app],check=True)
subprocess.run([exe],check=True,timeout=20)
