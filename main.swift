import Cocoa
import ScreenCaptureKit
import WebKit
class Controller:NSObject, WKScriptMessageHandler, NSApplicationDelegate, NSWindowDelegate {
 let window = NSWindow(contentRect:NSRect(x:0,y:0,width:320,height:810),styleMask:[.titled,.closable,.miniaturizable],backing:.buffered,defer:false)
 let player=AutoPlayer()
 let elo=EloCenter()
 let sharing=DisplaySession()
 var lastVision=""
 var region:CGRect?
 var filter:SCContentFilter?
 var settings:SCStreamConfiguration?
 var pickers=[NSWindow]()
 var escape:Any?
 var timer:Timer?
 var vision:Process?
 var visionIn:Pipe?
 var visionOut:Pipe?
 var visionBuffer=Data()
 var verifyingMove:UUID?
 var generation=0
 var processing=false
 var lastJPEG:Data?
 var repeats=0
 var web:WKWebView!
 var lastAX:Bool?
 var axWatch: Timer?
 func refreshAccessibility(force:Bool=false) {
    let granted = AXIsProcessTrusted()
    guard force || granted != lastAX else{return}
    lastAX=granted
    if !granted && player.enabled {halt("Erişilebilirlik izni kapandı. Otomatik oyun durdu.")}
    emit("access",granted ? "on" : "off")
    print("LabAccessibility",granted ? "on":"off")
    fflush(stdout)
 }
 func applicationDidBecomeActive(_ notification:Notification) {
    if web != nil {refreshAccessibility(force:true)}
 }
 var builtin=false
 let clockReader=ChessClock()
 var selectingClock=false
 var clockRegion:CGRect?
 var displayFrame:CGRect?
 var capturePeriod: TimeInterval=0.16
 var lastStats:TimeInterval=0
 var configured=false
 let tablebase=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/ChessLabVision/Syzygy")
 var tablesReady=false
 let engineThreads=max(1,min(10,ProcessInfo.processInfo.activeProcessorCount-2))
 var proc:Process?
 var input:Pipe?
 var buffer=""
 func applicationDidFinishLaunching(_ note:Notification){
 NSLog("LabScreen: persistent access %@",CGPreflightScreenCaptureAccess() ? "granted":"unavailable")
 let config=WKWebViewConfiguration()
 config.userContentController.add(self,name:"engine")
 web=WKWebView(frame:window.contentView!.bounds,configuration:config)
 window.delegate=self
 window.isReleasedWhenClosed=false
 window.contentView=web
 window.level = .floating
 window.collectionBehavior = [.canJoinAllSpaces,.fullScreenAuxiliary]
 window.title="ChessLab Vision"
 if let frame=NSScreen.main?.visibleFrame {window.setFrameTopLeftPoint(NSPoint(x:frame.maxX-338,y:frame.maxY-20))}
 let url=Bundle.main.resourceURL!
 web.loadFileURL(url.appendingPathComponent("index.html"),allowingReadAccessTo:url)
 window.makeKeyAndOrderFront(nil)
 elo.canStart={ [weak self] in self?.player.enabled == false }
 if CommandLine.arguments.contains("--elo"){elo.present()}
 NSApp.activate(ignoringOtherApps:true)
 }
 func emit(_ kind:String,_ value:String){
 let data=try! JSONSerialization.data(withJSONObject:[kind,value])
 web.evaluateJavaScript("receive(..."+String(decoding:data,as:UTF8.self)+")")
 }
 func stop(){
 input?.fileHandleForWriting.closeFile()
 if let p=proc,p.isRunning {p.terminate()}
 proc=nil; input=nil;buffer=""
 }
 func userContentController(_ c:WKUserContentController,didReceive m:WKScriptMessage){
 guard m.frameInfo.isMainFrame,let s=m.body as? String else{return}
 if s.hasPrefix("panelHeight "),let points=Int(s.dropFirst(12)), (500...940).contains(points),let screen=window.screen {
    let visible=screen.visibleFrame
    var frame=window.frame
    let top=frame.maxY
    let chrome=frame.height-web.bounds.height
    frame.size.height=min(CGFloat(points+4)+chrome,visible.height-16)
    frame.origin.y=max(visible.minY+6,min(visible.maxY-6,top)-frame.height)
    window.setFrame(frame,display:true)
    return
 }
 if s.hasPrefix("arm "){arm(s);return}
 if s.hasPrefix("move "){scheduleMove(s);return}
 if s=="disarm"{player.reset();return}
 switch s {
 case "elo":elo.present();return
 case "accessStatus":
    refreshAccessibility(force:true)
    if axWatch==nil {
        axWatch=Timer.scheduledTimer(withTimeInterval:1.5,repeats:true){[weak self] _ in self?.refreshAccessibility()}
    }
    return
 case "accessSettings":
    if !AXIsProcessTrusted() {
        NSWorkspace.shared.open(URL(string:"x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")!)
    }
    refreshAccessibility(force:true)
    return
 case "clockPick":
    guard region != nil,timer != nil,!player.enabled else{emit("clock","off");return}
    selectArea(clock:true);return
 case "clockClear":
    clockReader.stop();clockRegion=nil;emit("clock","off");return
 case "speed standard","speed bullet","speed deep","speed ultra","speed blitz","speed max":
    player.fast=["speed ultra","speed bullet","speed blitz"].contains(s)
    capturePeriod=s=="speed ultra" ? 0.060 : (player.fast ? 0.080 : 0.16)
    if timer != nil {beginTimer()}
    return
 case "pick":selectArea();return
 case "pause":pauseCapture();emit("paused","İzleme duraklatıldı");return
 case "resume":resumeCapture();return
 case "settings":
    NSWorkspace.shared.open(URL(string:"x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture")!)
    return
 case "stop":stop();emit("closed","Bağlantı kesildi");return
 case "choose":
    if player.enabled {halt("Motor seçimi için durduruldu.")}
    let panel=NSOpenPanel()
    panel.level = .modalPanel
    panel.prompt="Seç ve çalıştır"
    panel.message="Güvendiğin bir Mac motoru veya Python betiği seç."
    let mode=NSPopUpButton(frame:NSRect(x:0,y:0,width:275,height:32))
    mode.addItems(withTitles:["UCI · Tahtayı panel okur","Bağımsız · Ekranı motor okur"])
    panel.accessoryView=mode
    panel.isAccessoryViewDisclosed=true
    guard panel.runModal() == .OK,let url=panel.url else{return}
    let direct=mode.indexOfSelectedItem==1
    if direct {pauseCapture()}
    launch(url,direct:direct)
 case "stock":
    let home=FileManager.default.homeDirectoryForCurrentUser
    let candidates=[
      home.appendingPathComponent("Library/Application Support/ChessLabVision/stockfish"),
      home.appendingPathComponent("Library/Application Support/org.encroissant.app/engines/stockfish/stockfish-macos-universal"),
      URL(fileURLWithPath:"/opt/homebrew/bin/stockfish")
    ]
    guard let url=candidates.first(where:{ FileManager.default.isExecutableFile(atPath:$0.path) })
      else {emit("closed","Stockfish bulunamadı. Motoru bağla ile bir UCI motoru seç.");return}
    launch(url,stockfish:true)
 default:
    guard s.hasPrefix("cmd "),proc?.isRunning==true,!s.contains(where:{$0.isNewline}),s.utf8.count<65536 else{return}
    let cmd=String(s.dropFirst(4))
    let limits=["go movetime ","go ponder movetime "]
    let timed=limits.contains{prefix in
        guard cmd.hasPrefix(prefix),let ms=Int(cmd.dropFirst(prefix.count)) else{return false}
        return (30...15000).contains(ms)
    }
    guard ["uci","isready","stop","ucinewgame","ponderhit"].contains(cmd) || timed || cmd.hasPrefix("position fen ") else{return}
    if builtin && cmd=="isready" && !configured {
        configured=true
        var options=["Threads value \(engineThreads)","Hash value 1024","Skill Level value 20","UCI_LimitStrength value false","MultiPV value 1","Ponder value true"]
        let files=(try? FileManager.default.contentsOfDirectory(atPath:tablebase.path)) ?? []
        tablesReady=files.filter{$0.hasSuffix(".rtbw")}.count>=145 && files.filter{$0.hasSuffix(".rtbz")}.count>=145
        if tablesReady { options += ["SyzygyPath value "+tablebase.path,"SyzygyProbeLimit value 5"] }
        let setup=options.map{"setoption name "+$0+"\n"}.joined()
        try? input?.fileHandleForWriting.write(contentsOf:Data(setup.utf8))
    }
    try? input?.fileHandleForWriting.write(contentsOf:Data((cmd+"\n").utf8))
 }
 }
 func launch(_ url:URL,direct:Bool=false,stockfish:Bool=false){
 builtin=stockfish;configured=false;tablesReady=false
 player.reset()
 stop()
 let p=Process(),out=Pipe(),stdin=Pipe()
 if url.pathExtension=="py" {
 p.executableURL=URL(fileURLWithPath:["/opt/homebrew/bin/python3.11","/opt/homebrew/bin/python3","/usr/local/bin/python3","/usr/bin/python3"].first{FileManager.default.isExecutableFile(atPath:$0)}!)
 p.arguments=["-u",url.path]
 } else {p.executableURL=url}
 p.currentDirectoryURL=url.deletingLastPathComponent()
 p.standardInput=stdin;p.standardOutput=out
 proc=p;input=stdin
 out.fileHandleForReading.readabilityHandler={h in
 let data=h.availableData
 if data.isEmpty {h.readabilityHandler=nil}
 DispatchQueue.main.async{
 guard self.proc===p else{return}
 self.buffer+=String(decoding:data,as:UTF8.self)
 while let i=self.buffer.firstIndex(where: { $0.isNewline }){
 let line=String(self.buffer[..<i]).trimmingCharacters(in:.whitespacesAndNewlines)
 if line.hasPrefix("info ") {
    if line.hasPrefix("info depth ") && ProcessInfo.processInfo.systemUptime-self.lastStats>0.14 {
        let fields=line.split(separator:" ")
        func number(_ key:Substring)->Int?{
            guard let idx=fields.firstIndex(of:key), idx+1<fields.count else{return nil}
            return Int(fields[idx+1])
        }
        if let depth=number("depth"),let nodes=number("nodes"),let ms=number("time"),ms>=25 {
            self.lastStats=ProcessInfo.processInfo.systemUptime
            let hits=(number("tbhits") ?? 0)>0 ? " · TB" : ""
            self.emit("metrics","Derinlik \(depth) · \(nodes/1000) bin · \(ms) ms"+hits)
        }
    }
 } else {
   if self.builtin && line=="readyok" {
     self.emit("power","\(self.engineThreads) iş parçacığı · 1 GB"+(self.tablesReady ? " · Syzygy 3–5" : ""))
   }
   self.emit("line",line)
 }
 self.buffer.removeSubrange(...i)
 }
 if data.isEmpty {
 if !self.buffer.isEmpty {self.emit("line",self.buffer)}
 self.emit("closed","Motor kapandı")
 }
 }
 }
 do{try p.run();emit(direct ? "direct":"open",url.lastPathComponent)}
 catch{out.fileHandleForReading.readabilityHandler=nil;stop();emit("closed",error.localizedDescription)}
 }
 func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool{false}
 func windowWillClose(_ notification:Notification){
    if notification.object as? NSWindow === window {NSApp.terminate(nil)}
 }
 func applicationWillTerminate(_ notification:Notification){pauseCapture();stop()}
}
signal(SIGPIPE,SIG_IGN)
let app=NSApplication.shared
let controller=Controller()
app.delegate=controller
app.setActivationPolicy(.regular)
let menu=NSMenu()
app.mainMenu=menu
for (title,items) in [("ChessLab Vision",[("Çık","terminate:","q")]),("Düzen",[("Kes","cut:","x"),("Kopyala","copy:","c"),("Yapıştır","paste:","v"),("Tümünü seç","selectAll:","a")])]{
 let sub=NSMenu(title:title)
 menu.addItem(withTitle:title,action:nil,keyEquivalent:"").submenu=sub
 for (name,action,key) in items{sub.addItem(withTitle:name,action:Selector(action),keyEquivalent:key)}
}
app.run()
