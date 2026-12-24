import Cocoa
import WebKit

// Matches are independent of the floating panel. Only read local, app-owned runs.
final class EloCenter:NSObject,WKScriptMessageHandler,NSWindowDelegate {
    let folder=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/ChessLabVision/Turnuvalar")
    var window:NSWindow?
    var web:WKWebView?
    var poll:Timer?
    var startingUntil=Date.distantPast
    var runs:[String:URL]=[:]
    var current=""
    var last=""
    var canStart:(()->Bool)?
    func present(){
        if window==nil {
            let conf=WKWebViewConfiguration()
            conf.userContentController.add(self,name:"tourney")
            let view=WKWebView(frame:.zero,configuration:conf)
            let w=NSWindow(contentRect:NSRect(x:0,y:0,width:960,height:722),styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
            w.title=AppLanguage.shared.benchmarkTitle
            AppLanguage.shared.attach(view)
            w.minSize=NSSize(width:790,height:590)
            w.level = .floating
            w.isReleasedWhenClosed=false
            w.delegate=self
            w.contentView=view
            w.center()
            self.window=w;self.web=view
            let root=Bundle.main.resourceURL!
            view.loadFileURL(root.appendingPathComponent("elo.html"),allowingReadAccessTo:root)
        }
        window?.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps:true)
        last=""
        poll?.invalidate()
        poll=Timer.scheduledTimer(withTimeInterval:1.25,repeats:true){[weak self] _ in self?.update()}
        update()
    }
    func windowWillClose(_ note:Notification){
        poll?.invalidate();poll=nil
    }
    func read(_ dir:URL,_ name:String)->[String:Any]{
        guard let d=try? Data(contentsOf:dir.appendingPathComponent(name)),
              let entry=try? JSONSerialization.jsonObject(with:d) as? [String:Any] else{return [:]}
        return entry
    }
    func send(_ name:String,_ value:Any){
        guard let data=try? JSONSerialization.data(withJSONObject:[value]) else{return}
        web?.evaluateJavaScript(name+"(..."+String(decoding:data,as:UTF8.self)+")")
    }
    func catalog()->[[String:Any]]{
        let urls=(try? FileManager.default.contentsOfDirectory(at:folder,includingPropertiesForKeys:nil,options:.skipsHiddenFiles)) ?? []
        runs=[:]
        var items=[[String:Any]]()
        for dir in urls {
            let id=dir.lastPathComponent
            guard id.range(of:"^[a-zA-Z0-9]+$",options:.regularExpression) != nil else{continue}
            let config=read(dir,"config.json")
            guard !config.isEmpty else{continue}
            var p=read(dir,"progress.json")
            if p["state"] as? String=="running" {
                let pid=p["pid"] as? Int32 ?? 0
                if pid<=0 || kill(pid,0) != 0 {p["state"]="paused"}
            }
            if p["state"]==nil {p["state"]="paused"}
            runs[id]=dir
            items.append(["id":id,"config":config,"progress":p])
        }
        func stamp(_ entry:[String:Any])->Double{
            (entry["progress"] as? [String:Any])?["updated"] as? Double ?? 0
        }
        return items.sorted{stamp($0)>stamp($1)}
    }
    func update(){
        let entries=catalog()
        if runs[current]==nil {current=entries.first?["id"] as? String ?? ""}
        let summary=runs[current].map{read($0,"summary.json")} ?? [:]
        let model:[String:Any]=["items":entries,"current":current,"summary":summary,"starting":Date()<startingUntil]
        guard let data=try? JSONSerialization.data(withJSONObject:model,options:.sortedKeys) else{return}
        let value=String(decoding:data,as:UTF8.self)
        if last != value {last=value;web?.evaluateJavaScript("renderBench("+value+")")}
    }
    func start(_ config:[String:Any],id:String){
        guard Date()>=startingUntil,!catalog().contains(where:{ ($0["progress"] as? [String:Any])?["state"] as? String=="running" }) else {send("benchError","Bir test zaten çalışıyor.");return}
        guard canStart?() != false else{send("benchError","Testten önce otomatik oyunu durdur.");return}
        guard let kind=config["kind"] as? String,["engine","screen"].contains(kind),
              let mode=config["mode"] as? String,["ultra","bullet","blitz","standard","deep","max","all"].contains(mode),
              let level=config["level"] as? String,["2000","2400","2800","3000","3190","0","all"].contains(level),
              let size=config["size"] as? String,["2","10","50","full"].contains(size),
              let seconds=config["seconds"] as? Int,[60,180,600].contains(seconds) else{send("benchError","Test ayarlarını kontrol et.");return}
        let dir=folder.appendingPathComponent(id)
        let python=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/ChessLabVision/runtime/bin/python")
        let script=Bundle.main.resourceURL!.appendingPathComponent("benchrun.py")
        guard FileManager.default.isExecutableFile(atPath:python.path),FileManager.default.isReadableFile(atPath:script.path) else {send("benchError","ChessLabVision test dosyaları bulunamadı.");return}
        let process=Process()
        process.executableURL=URL(fileURLWithPath:"/bin/launchctl")
        process.arguments=["submit","-l","io.github.maksimslatov.ChessLabVision.run"+UUID().uuidString,
                           "-o",dir.appendingPathComponent("stdout.log").path,"-e",dir.appendingPathComponent("runner.log").path,
                           "--",python.path,"-B",script.path,kind,mode,level,size,String(seconds),id]
        do {
            try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
            let cfg=dir.appendingPathComponent("config.json")
            if !FileManager.default.fileExists(atPath:cfg.path) {try JSONSerialization.data(withJSONObject:config).write(to:cfg,options:.atomic)}
            try process.run()
            process.waitUntilExit()
            guard process.terminationStatus==0 else{send("benchError","Test başlatılamadı. Çalışan testi kontrol et.");return}
            startingUntil=Date().addingTimeInterval(3)
            current=id
            last=""
            update()
        }catch{send("benchError",error.localizedDescription)}
    }
    func userContentController(_ c:WKUserContentController,didReceive m:WKScriptMessage){
        guard m.frameInfo.isMainFrame,m.frameInfo.request.url?.isFileURL==true,
              let args=m.body as? [String:Any],let action=args["action"] as? String else{return}
        switch action {
        case "ready":last="";update()
        case "select":
            if let id=args["id"] as? String,runs[id] != nil {current=id;last="";update()}
        case "start":
            if let config=args["config"] as? [String:Any] {start(config,id:"T"+String(Int(Date().timeIntervalSince1970))+"X"+String(UUID().uuidString.prefix(4)))}
        case "resume":
            if let url=runs[current]{start(read(url,"config.json"),id:current)}
        case "pause":
            if let url=runs[current],read(url,"progress.json")["state"] as? String=="running" {
                do{try Data().write(to:url.appendingPathComponent("pause"),options:.atomic);send("benchError","Test duraklatılıyor. Tamamlanan maçlar kaydedildi.")}
                catch{send("benchError",error.localizedDescription)}
            }
        case "folder":
            if let url=runs[current]{NSWorkspace.shared.open(url)}
        default:break
        }
    }
}
