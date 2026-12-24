from pathlib import Path
import tempfile,subprocess,shutil
with tempfile.TemporaryDirectory() as d:
 tmp=Path(d)
 app=tmp/'Test.app'
 shutil.copytree('.build/Panel',app)
 subprocess.run(['plutil','-replace','CFBundleIdentifier','-string','io.github.maksimslatov.ChessLabVision.Tests',app/'Contents/Info.plist'],check=True)
 s=Path('src/macos/main.swift').read_text().replace('window.makeKeyAndOrderFront(nil)','''window.makeKeyAndOrderFront(nil)
 func click(){
   self.web.evaluateJavaScript("document.getElementById('pick').click()"){_,error in
      if let error=error {print(error)}
   }
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+0.8){click()}
 DispatchQueue.main.asyncAfter(deadline:.now()+1.9){
   print("first visible",self.pickers.map{$0.isVisible})
   guard !self.pickers.isEmpty else {exit(2)}
   self.finishPick(nil)
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+2.25){
   guard self.window.isVisible && self.window.alphaValue==1 && !self.window.ignoresMouseEvents && self.pickers.isEmpty else {exit(3)}
   click()
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+3.1){
   guard let picker=self.pickers.first, picker.isVisible,let v=picker.contentView as? CropView else{exit(4)}
   func event(_ type:NSEvent.EventType,_ x:CGFloat)->NSEvent{
     NSEvent.mouseEvent(with:type,location:NSPoint(x:x,y:x),modifierFlags:[],timestamp:0,windowNumber:picker.windowNumber,context:nil,eventNumber:1,clickCount:1,pressure:1)!
   }
   v.mouseDown(with:event(.leftMouseDown,120))
   v.mouseDragged(with:event(.leftMouseDragged,320))
   v.mouseUp(with:event(.leftMouseUp,520))
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+3.65){
   guard self.window.isVisible,self.window.alphaValue==1,!self.window.ignoresMouseEvents,self.pickers.isEmpty,self.region?.width==400 else{exit(5)}
   print("PICKER TEST PASSED")
   NSApp.terminate(nil)
 }''')
 (tmp/'main.swift').write_text(s)
 (tmp/'Capture.swift').write_text(Path('src/macos/Capture.swift').read_text().replace('        resumeCapture()','        emit("paused","Test")'))
 exe=app/'Contents/MacOS/Lab'
 subprocess.run(['swiftc','-target','arm64-apple-macos15.2',tmp/'main.swift',tmp/'Capture.swift','src/macos/Autoplay.swift','src/macos/Sharing.swift','src/macos/Clock.swift','src/macos/EloCenter.swift','src/macos/Language.swift','-o',exe],check=True)
 subprocess.run(['codesign','-fs','-',app],check=True)
 result=subprocess.run([exe],capture_output=True,text=True,timeout=10)
 print(result.stdout, result.stderr[-350:])
 if 'PICKER TEST PASSED' not in result.stdout: raise SystemExit('early exit '+str(result.returncode))
