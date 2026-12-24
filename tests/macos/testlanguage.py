"""Check the actual WebKit bridge with an isolated app ID, no screen or mouse input."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid

source=Path("src/macos")
identity="io.github.maksimslatov.ChessLabVision.Test"+uuid.uuid4().hex
with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    app=tmp/"Test.app"
    shutil.copytree(".build/Panel",app)
    subprocess.run(["plutil","-replace","CFBundleIdentifier","-string",identity,
                    app/"Contents/Info.plist"],check=True)
    program=(source/"main.swift").read_text().replace(" window.makeKeyAndOrderFront(nil)", """
 elo.present()
 let runTest = CommandLine.arguments.contains("--switch")
 let choose = "(code)=>{const s=document.getElementById('language');s.value=code;s.onchange()}"
 let probe = "document.documentElement.lang+' '+document.getElementById('language').value+' '+(document.getElementById('pick')||document.getElementById('folder')).innerText"
 func check(_ name:String){
    self.web.evaluateJavaScript(probe){value,error in print(name,"panel",value ?? "missing",error as Any)}
    self.elo.web?.evaluateJavaScript(probe){value,error in print(name,"elo",value ?? "missing",error as Any)}
    print(name,self.elo.window?.title ?? "missing")
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+1.2){
    if runTest {self.web.evaluateJavaScript("("+choose+")('tr')")}
    else {check("restored")}
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+1.8){
    if runTest {
        check("tr")
        self.elo.web?.evaluateJavaScript("("+choose+")('en')")
    }else{NSApp.terminate(nil)}
 }
 DispatchQueue.main.asyncAfter(deadline:.now()+2.6){check("en")}
 DispatchQueue.main.asyncAfter(deadline:.now()+3){NSApp.terminate(nil)}
""")
    (tmp/"main.swift").write_text(program)
    exe=app/"Contents/MacOS/Lab"
    subprocess.run(["swiftc","-target","arm64-apple-macos15.2",tmp/"main.swift",
                    *sorted(p for p in source.glob("*.swift") if p.name!="main.swift"),"-o",exe],check=True)
    subprocess.run(["codesign","-fs","-",app],check=True)
    try:
        for args,expected in [(["--switch"],["tr panel tr tr","Tahtayı seç","tr elo tr tr Klasörü aç",
            "en panel en en","Select board","en elo en en Open folder","Elo benchmarks"]),
            ([],["restored panel en en","restored elo en en Open folder"])]:
            result=subprocess.run([exe,*args],capture_output=True,text=True,check=True,timeout=15)
            print(result.stdout)
            assert all(text in result.stdout for text in expected),result.stdout
    finally:
        subprocess.run(["defaults","delete",identity],stderr=subprocess.DEVNULL)
