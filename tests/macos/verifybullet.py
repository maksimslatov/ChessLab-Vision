"""Use the real recognition and engine path with synthetic captures, no UI input."""
from pathlib import Path
import tempfile,subprocess,shutil
with tempfile.TemporaryDirectory() as folder:
 tmp=Path(folder)
 app=tmp/'Test.app'
 shutil.copytree('.build/Panel',app)
 subprocess.run(['plutil','-replace','CFBundleIdentifier','-string','io.github.maksimslatov.ChessLabVision.Tests',app/'Contents/Info.plist'],check=True)
 exe=app/'Contents/MacOS/Lab'
 main=Path('src/macos/main.swift').read_text().replace('window.makeKeyAndOrderFront(nil)','''window.makeKeyAndOrderFront(nil)
 DispatchQueue.main.asyncAfter(deadline:.now()+0.8) {
   self.web.evaluateJavaScript("el('bullet').click()")
   self.region=CGRect(x:0,y:0,width:644,height:644)
   self.resumeCapture()
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+15) {
    self.web.evaluateJavaScript("document.body.innerText"){v,e in print(v as Any,e as Any);NSApp.terminate(nil)}
 }
 ''')
 cap=Path('src/macos/Capture.swift').read_text().replace('extension Controller {','var tick=0;var before=Date()\nextension Controller {').replace('configureCapture(id)','beginTimer()')
 cap=cap[:cap.rindex('        if sharing.isActive {')]+'''        tick+=1
        let file=CommandLine.arguments[1]+["glow","ring","solid","tint"][tick%4]
        let image=NSImage(contentsOfFile:"'''+str(Path.cwd())+'''/tests/fixtures/"+file+".jpg")!.cgImage(forProposedRect:nil,context:nil,hints:nil)
        deliver(image,nil)
        if tick>=8 && !player.enabled {
          before=Date()
          web.evaluateJavaScript("if(!window.testArmed && !el('auto').disabled){window.testArmed=true; el('autoSide').value=game.turn();el('auto').click()}")
        }
    }
}
'''
 auto=Path('src/macos/Autoplay.swift').read_text()
 auto=auto[:auto.index('        guard let event=')]+'''        fatalError("Test must never post input")
    }
'''+auto[auto.index('    func reset()'):]
 auto=auto[:auto.index('        guard let rect=region,timer')]+'''        player.enabled=true
        player.black=options.contains("arm b ")
        emit("armed","test")
    }
'''+auto[auto.index('    func scheduleMove('):]
 auto=auto[:auto.index('        guard let rect=region,let target=player.target,player.enabled')]+'''        precondition(player.fast)
        print("CONFIRMED",CommandLine.arguments[1],move.sourceIndex,"at tick",tick, "ms since arming", Int(Date().timeIntervalSince(before)*1000))
        player.pending=nil
        NSApp.terminate(nil)
    }
}
'''
 for name,text in [('Capture.swift',cap),('main.swift',main),('Autoplay.swift',auto)]:
    (tmp/name).write_text(text)
 subprocess.run(['swiftc','-target','arm64-apple-macos15.2',tmp/'main.swift',tmp/'Capture.swift',tmp/'Autoplay.swift','src/macos/Sharing.swift','src/macos/Clock.swift','src/macos/EloCenter.swift','src/macos/Language.swift','-o',exe],check=True)
 subprocess.run(['codesign','-fs','-',app],check=True)
 for case in ['b0','w1']:
    result=subprocess.run([exe,case],check=True,timeout=22,capture_output=True,text=True)
    print(result.stdout,flush=True)
    assert 'CONFIRMED '+case in result.stdout
