import Cocoa

struct BoardWindow: Equatable {
    let id: CGWindowID
    let pid: pid_t
    // CG events are top-left based. AppKit hit testing uses the bottom-left of the primary display.
    static func hit(_ p: CGPoint) -> CGWindowID {
        guard let screen = NSScreen.screens.first else {return 0}
        let point=CGPoint(x:p.x,y:screen.frame.maxY-p.y)
        let n=NSWindow.windowNumber(at:point,belowWindowWithWindowNumber:0)
        return CGWindowID(exactly:n) ?? 0
    }

    static func windows() -> [CGWindowID:pid_t] {
        let options:CGWindowListOption=[.optionOnScreenOnly,.excludeDesktopElements]
        let list=CGWindowListCopyWindowInfo(options,kCGNullWindowID) as? [[String:Any]] ?? []
        var owners=[CGWindowID:pid_t]()
        for entry in list {
            guard let pid=entry[kCGWindowOwnerPID as String] as? pid_t,
                  let id=entry[kCGWindowNumber as String] as? CGWindowID else {continue}
            owners[id]=pid
        }
        return owners
    }

    enum Obstruction: Error {
        case panel, other, unavailable
        var message: String {
            switch self {
            case .panel: return "Panel tahtayı örtüyor. Paneli kenara taşıyıp tekrar başlat."
            case .other: return "Tahtanın üstünde başka bir pencere var. Tahtayı tamamen görünür yap."
            case .unavailable: return "Oyun penceresi bulunamadı. Oyunu öne getirip alanı tekrar seç."
            }
        }
    }

    static func resolve(_ area:CGRect, owners:[CGWindowID:pid_t],
                        lookup:(CGPoint)->CGWindowID) -> Result<BoardWindow,Obstruction> {
        var selected:BoardWindow?
        for row in 0..<8 {
            for col in 0..<8 {
                let p=CGPoint(x:area.minX+(CGFloat(col)+0.5)*area.width/8,
                              y:area.minY+(CGFloat(row)+0.5)*area.height/8)
                let id=lookup(p)
                guard id != 0,let pid=owners[id],pid>0 else{return .failure(.unavailable)}
                if pid==getpid(){return .failure(.panel)}
                let found=BoardWindow(id:id,pid:pid)
                if let selected=selected,selected != found {return .failure(.other)}
                selected=found
            }
        }
        guard let selected=selected else{return .failure(.unavailable)}
        return .success(selected)
    }

    static func visible(over area:CGRect) -> Result<BoardWindow,Obstruction> {
        resolve(area,owners:windows(),lookup:hit)
    }

    func receives(_ point:CGPoint, over area:CGRect, checkAll:Bool) -> Bool {
        guard area.contains(point),Self.hit(point)==id else{return false}
        if checkAll {return (try? Self.visible(over:area).get())==self}
        return true
    }
}

struct BoardMove {
    let expectedBoard: String
    let sourceIndex: Int
    let start: CGPoint
    let end: CGPoint
    let key = UUID()
    init?(_ lan:String, rect:CGRect, flipped:Bool, board:String) {
        expectedBoard=board
        let bytes = Array(lan.utf8)
        guard bytes.count==4, rect.width>110, rect.height>110 else {return nil}
        func point(_ i:Int) -> CGPoint? {
            let file=Int(bytes[i])-97, rank=Int(bytes[i+1])-49
            guard (0...7).contains(file), (0...7).contains(rank) else {return nil}
            let col=flipped ? 7-file : file, row=flipped ? rank : 7-rank
            return CGPoint(x:rect.minX+(CGFloat(col)+0.5)*rect.width/8,
                           y:rect.minY+(CGFloat(row)+0.5)*rect.height/8)
        }
        guard let a=point(0),let b=point(2),a != b else {return nil}
        sourceIndex=(56-Int(bytes[1]))*8+Int(bytes[0])-97
        start=a;end=b
    }
}

final class AutoPlayer {
    var target: BoardWindow?
    var pending: BoardMove?
    var enabled = false
    var fast = false
    var black = false
    var flipped = false
    var drag = false
    var monitor: Any?
    var local: Any?
    var pressed: CGPoint?
    var token=UUID()
    func mouse(_ type: CGEventType, _ pt: CGPoint) {
        guard let event=CGEvent(mouseEventSource:nil,mouseType:type,mouseCursorPosition:pt,mouseButton:.left) else {return}
        event.setIntegerValueField(.mouseEventClickState,value:1)
        if type == .leftMouseDown || type == .leftMouseDragged {pressed=pt}
        if type == .leftMouseUp {pressed=nil}
        event.post(tap:.cghidEventTap)
    }
    func reset() {
        token=UUID()
        enabled=false
        pending=nil
        if let p=pressed {mouse(.leftMouseUp,p)}
        if let m=monitor {NSEvent.removeMonitor(m)}
        if let m=local {NSEvent.removeMonitor(m)}
        monitor=nil;local=nil
    }
}

extension Controller {
    func halt(_ reason:String) {
        player.reset()
        emit("halt",reason)
    }
    func arm(_ options:String) {
        player.reset()
        guard let rect=region,timer != nil,!lastVision.isEmpty else {
            halt("Tahta izlenmiyor. Tahtayı seçip okunmasını bekle.");return
        }
        let target:BoardWindow
        switch BoardWindow.visible(over:rect) {
        case .failure(let issue): halt(issue.message);return
        case .success(let current): target=current
        }
        if let original=player.target, original != target {
            halt("Seçilen oyun penceresi değişti. Tahtayı yeniden seç.");return
        }
        guard let app=NSRunningApplication(processIdentifier:target.pid) else {
            halt("Oyun uygulaması kapalı. Oyunu açıp alanı tekrar seç.");return
        }
        player.target=target
        guard AXIsProcessTrusted() else {
            refreshAccessibility(force:true)
            halt("Erişilebilirlik kapalı. Ayarlardan ChessLab Vision uygulamasını ekle.")
            return
        }
        let fields=options.split(separator:" ")
        guard fields.count==4,fields[1]=="w" || fields[1]=="b" else {halt("Taraf seçimini kontrol et.");return}
        player.black=fields[1]=="b"
        player.enabled=true
        player.flipped=options.contains("top")
        player.drag=options.contains("drag")
        player.monitor=NSEvent.addGlobalMonitorForEvents(matching:.keyDown){[weak self] e in
            if e.keyCode==53 {self?.halt("Otomatik oyun durduruldu.")}
        }
        player.local=NSEvent.addLocalMonitorForEvents(matching:.keyDown){[weak self] e in
            if e.keyCode==53 {self?.halt("Otomatik oyun durduruldu.");return nil}
            return e
        }
        _=app.activate(options:[])
        emit("armed",app.localizedName ?? "Oyun")
    }
    func scheduleMove(_ request:String) {
        guard player.enabled else{return}
        let parts=request.split(separator:" ")
        guard parts.count==3,player.pending==nil,let rect=region,
              let move=BoardMove(String(parts[1]),rect:rect,flipped:player.flipped,board:String(parts[2])),
              let data=lastVision.data(using:.utf8),
              let r=try? JSONSerialization.jsonObject(with:data) as? [String:Any],
              let board=r["board"] as? String,board==String(parts[2]),
              (r["confidence"] as? Double ?? 0)>=0.9 else {
            halt("Tahta net okunamadı. Otomatik oyun durdu.");return
        }
        let pieces=Array(board.utf8)
        let ownPieces=player.black ? "pnbrqk" : "PNBRQK"
        guard pieces.count==64, ownPieces.utf8.contains(pieces[move.sourceIndex]) else {
            halt("Seçilen taraf ile taş uyuşmuyor. Otomatik oyun durdu.");return
        }
        player.pending=move
        if player.fast {capture()}
    }
    // The board may animate while a king is in check. Compare the recognized
    // position from a frame acquired after the request, never its JPEG bytes.
    func confirmPending(_ key:UUID?, reading:String) {
        guard let move=player.pending,player.enabled else{return}
        guard let data=reading.data(using:.utf8),
              let r=try? JSONSerialization.jsonObject(with:data) as? [String:Any],
              let board=r["board"] as? String,board==move.expectedBoard,
              (r["confidence"] as? Double ?? 0)>=0.90 else {
            halt("Konum değişti veya net okunamadı. Otomatik oyun durdu.");return
        }
        guard key==move.key else{return}
        performMove(move)
    }
    func performMove(_ move:BoardMove) {
        guard let rect=region,let target=player.target,player.enabled else{return}
        player.pending=nil
        let token=player.token
        var steps:[(CGEventType,CGPoint)]=[(.mouseMoved,move.start),(.leftMouseDown,move.start)]
        if player.drag {
            for i in 1...8 {
                let f=CGFloat(i)/8
                steps.append((.leftMouseDragged,CGPoint(x:move.start.x+(move.end.x-move.start.x)*f,
                                                       y:move.start.y+(move.end.y-move.start.y)*f)))
            }
        } else {
            steps += [(.leftMouseUp,move.start),(.mouseMoved,move.end),(.leftMouseDown,move.end)]
        }
        steps.append((.leftMouseUp,move.end))
        let interval=player.fast ? (player.drag ? 0.012 : 0.018) : (player.drag ? 0.028 : 0.065)
        for (i,step) in steps.enumerated() {
            DispatchQueue.main.asyncAfter(deadline:.now()+Double(i)*interval){ [weak self] in
                guard let self=self,self.player.enabled,self.player.token==token else{return}
                guard NSWorkspace.shared.frontmostApplication?.processIdentifier==target.pid,
                      target.receives(step.1,over:rect,checkAll:i==0 || step.0 == .leftMouseDown),
                      AXIsProcessTrusted(),
                      i>0 || !CGEventSource.buttonState(.combinedSessionState,button:.left) else {
                    self.halt("Oyun önde değil veya tahta kapalı. Otomatik oyun durdu.");return
                }
                self.player.mouse(step.0,step.1)
                if i==steps.count-1 {self.emit("played","Hamle kontrol ediliyor…")}
            }
        }
    }
}
