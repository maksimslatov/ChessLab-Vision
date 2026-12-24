import Cocoa
import ScreenCaptureKit

final class PickerPanel: NSPanel {
    override var canBecomeKey: Bool { true }
}
final class CropView: NSView {
    var isClock=false
    var start: CGPoint?
    var crop: CGRect = .zero
    var done: ((CGRect?) -> Void)?
    override func resetCursorRects() { addCursorRect(bounds, cursor: .crosshair) }
    override func draw(_ dirtyRect: NSRect) {
        NSColor.black.withAlphaComponent(0.42).setFill()
        bounds.fill()
        if !crop.isEmpty {
            NSColor.clear.setFill()
            crop.fill(using:.copy)
            NSColor.systemMint.setStroke()
            let border = NSBezierPath(rect:crop)
            border.lineWidth = 2
            border.stroke()
        }
        let msg = (isClock ? localized("Kendi saatinin yalnızca rakamlarını seç   ·   Esc ile iptal","Select only your clock digits   ·   Esc to cancel") : localized("Tahtanın bir köşesinden karşı köşesine sürükle   ·   Esc ile iptal","Drag from one board corner to the opposite corner   ·   Esc to cancel")) as NSString
        let attrs: [NSAttributedString.Key:Any] = [.foregroundColor:NSColor.white,.font:NSFont.systemFont(ofSize:16,weight:.semibold),.backgroundColor:NSColor.black.withAlphaComponent(0.75)]
        msg.draw(at: CGPoint(x:(bounds.width-msg.size(withAttributes:attrs).width)/2, y:bounds.height-65),withAttributes:attrs)
    }
    override func mouseDown(with event:NSEvent) { start=event.locationInWindow }
    override func mouseDragged(with event:NSEvent) {
        guard let p=start else{return}
        let q=event.locationInWindow
        crop=CGRect(x:min(p.x,q.x),y:min(p.y,q.y),width:abs(q.x-p.x),height:abs(q.y-p.y)).intersection(bounds)
        needsDisplay=true
    }
    override func mouseUp(with event:NSEvent) {
        mouseDragged(with:event)
        guard crop.width>(isClock ? 24:110), crop.height>(isClock ? 10:110), let w=window else {done?(nil);return}
        let area=w.convertToScreen(crop)
        done?(CGRect(x:area.minX,y:NSScreen.screens[0].frame.maxY-area.maxY,width:area.width,height:area.height).integral)
    }
    override func rightMouseDown(with event:NSEvent){done?(nil)}
}
extension Controller {
    func selectArea(clock:Bool=false) {
        guard pickers.isEmpty else{return}
        selectingClock=clock
        if clock {
            timer?.invalidate();timer=nil;clockReader.stop()
        }else{
            pauseCapture();clockRegion=nil;emit("clock","off")
        }
        // A temporary selection must not remove our only document window.
        window.ignoresMouseEvents=true
        window.alphaValue=0
        NSApp.activate(ignoringOtherApps:true)
        for screen in NSScreen.screens {
            let w=PickerPanel(contentRect:screen.frame,styleMask:.borderless,backing:.buffered,defer:false)
            w.level = .screenSaver
            w.collectionBehavior = [.canJoinAllSpaces,.fullScreenAuxiliary]
            w.backgroundColor = .clear
            w.isOpaque=false
            w.isReleasedWhenClosed=false
            let view=CropView(frame:NSRect(origin:.zero,size:screen.frame.size))
            view.isClock=clock
            view.done={ [weak self] area in self?.finishPick(area) }
            w.contentView=view
            pickers.append(w)
            w.makeKeyAndOrderFront(nil)
        }
        guard !pickers.isEmpty else {finishPick(nil);return}
        escape=NSEvent.addLocalMonitorForEvents(matching:.keyDown){ [weak self] event in
            if event.keyCode==53 {self?.finishPick(nil);return nil}
            return event
        }
    }
    func finishPick(_ area:CGRect?) {
        if let escape=escape { NSEvent.removeMonitor(escape);self.escape=nil }
        pickers.forEach{$0.orderOut(nil)}
        pickers.removeAll()
        window.alphaValue=1
        window.ignoresMouseEvents=false
        window.makeKeyAndOrderFront(nil)
        if selectingClock {
            selectingClock=false
            if let rect=area,let screen=displayFrame,screen.contains(rect),rect.width>rect.height,rect.width<540,rect.height<190,region?.intersects(rect)==false {
                clockRegion=rect
            }else if area != nil {clockRegion=nil;emit("clock","invalid")}
            beginTimer()
            return
        }
        guard let rect=area else{emit("paused","Seçim iptal edildi");return}
        region=rect
        if let screen=NSScreen.screens.first(where:{$0.frame.contains(CGPoint(x:rect.midX,y:NSScreen.screens[0].frame.maxY-rect.midY))}) {
            let f=screen.visibleFrame
            let width=window.frame.width
            let x=(rect.maxX+width+22<=f.maxX) ? min(f.maxX-width-10,rect.maxX+12) : max(f.minX+8,rect.minX-width-12)
            window.setFrameTopLeftPoint(NSPoint(x:x,y:f.maxY-12))
        }
        player.target=try? BoardWindow.visible(over:rect).get()
        resumeCapture()
    }
    func pauseCapture() {
        clockReader.stop();displayFrame=nil
        verifyingMove=nil
        sharing.close()
        player.reset();lastVision=""
        generation+=1
        timer?.invalidate();timer=nil;filter=nil;settings=nil
        visionOut?.fileHandleForReading.readabilityHandler=nil
        visionIn?.fileHandleForWriting.closeFile()
        if let p=vision,p.isRunning {p.terminate()}
        vision=nil;visionIn=nil;visionOut=nil
        processing=false
        lastJPEG=nil;repeats=0
    }
    func resumeCapture() {
        guard region != nil else {selectArea();return}
        pauseCapture()
        let id=generation
        let p=Process(),input=Pipe(),output=Pipe()
        p.executableURL=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/ChessLabVision/runtime/bin/python")
        p.arguments=["-u",Bundle.main.resourceURL!.appendingPathComponent("vision.py").path]
        p.standardInput=input;p.standardOutput=output
        vision=p;visionIn=input;visionOut=output
        visionBuffer=Data()
        output.fileHandleForReading.readabilityHandler={ [weak self] h in
            let data=h.availableData
            if data.isEmpty {h.readabilityHandler=nil}
            DispatchQueue.main.async {
                guard let self=self,self.generation==id else{return}
                if data.isEmpty {self.pauseCapture();self.emit("paused","ChessQ Lite başlatılamadı. Modeli ve Python ortamını kontrol et.");return}
                self.visionBuffer.append(data)
                while let i=self.visionBuffer.firstIndex(of:10) {
                    let line=String(decoding:self.visionBuffer[..<i],as:UTF8.self)
                    self.visionBuffer.removeSubrange(...i)
                    self.processing=false
                    self.lastVision=line
                    let key=self.verifyingMove
                    self.verifyingMove=nil
                    self.confirmPending(key,reading:line)
                    self.emit("vision",line)
                }
            }
        }
        do{try p.run()}catch{pauseCapture();emit("paused",error.localizedDescription);return}
        emit("watch","Tahta okunuyor…")
        configureCapture(id)
    }
    func configureCapture(_ id:Int) {
        guard CGPreflightScreenCaptureAccess() else {sharing.choose(self);return}
        SCShareableContent.getExcludingDesktopWindows(false,onScreenWindowsOnly:true){ [weak self] content,error in
            DispatchQueue.main.async {
                guard let self=self, self.generation==id, let rect=self.region else{return}
                guard let content=content, let display=content.displays.first(where:{$0.frame.contains(CGPoint(x:rect.midX,y:rect.midY))}) else {
                    self.sharing.choose(self);return
                }
                let apps=content.applications.filter{$0.processID==ProcessInfo.processInfo.processIdentifier}
                self.displayFrame=display.frame
                self.filter=SCContentFilter(display:display,excludingApplications:apps,exceptingWindows:[])
                let c=SCStreamConfiguration()
                c.sourceRect=rect.offsetBy(dx:-display.frame.minX,dy:-display.frame.minY)
                c.showsCursor=false
                c.width=644;c.height=644;c.scalesToFit=true
                self.settings=c
                self.beginTimer()
            }
        }
    }
    func beginTimer(){
        timer?.invalidate()
        if let rect=clockRegion,let display=displayFrame,let f=filter {
            clockReader.start(rect:rect,display:display,filter:f,owner:self)
        }
        timer=Timer.scheduledTimer(withTimeInterval:capturePeriod,repeats:true){ [weak self] _ in self?.capture() }
    }
    func capture(){
        guard !processing,let writer=visionIn?.fileHandleForWriting else{return}
        processing=true
        let id=generation
        let request=player.pending
        let deliver:(CGImage?,Error?)->Void = { [weak self] image,error in
            DispatchQueue.main.async {
                guard let self=self,self.generation==id else{return}
                guard let image=image,let context=CGContext(data:nil,width:644,height:644,bitsPerComponent:8,bytesPerRow:0,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.noneSkipLast.rawValue) else {
                    if !self.sharing.isActive {
                        self.timer?.invalidate(); self.timer=nil;self.processing=false;self.clockReader.stop()
                        self.player.reset();self.emit("halt","Paylaşım seçiliyor.")
                        self.sharing.choose(self);return
                    }
                    self.pauseCapture()
                    self.emit("paused",error?.localizedDescription ?? "Görüntü alınamadı")
                    return
                }
                context.interpolationQuality = .medium
                context.draw(image,in:CGRect(x:0,y:0,width:644,height:644))
                guard let scaled=context.makeImage(),let data=NSBitmapImageRep(cgImage:scaled).representation(using:.jpeg,properties:[.compressionFactor:0.93]) else{self.processing=false;return}
                if data==self.lastJPEG {
                    // Deduplicate only idle frames. A pending move always needs a fresh read.
                    if self.repeats>=2 && request==nil {self.processing=false;return}
                    self.repeats+=1
                }else{self.lastJPEG=data;self.repeats=1}
                self.verifyingMove=request?.key
                var line=data.base64EncodedData()
                line.append(10)
                let payload=line
                DispatchQueue.global(qos:.userInitiated).async {try? writer.write(contentsOf:payload)}
            }
        }
        if sharing.isActive {
            guard let img=sharing.image else{processing=false;return}
            deliver(img,nil)
        } else if let f=filter,let c=settings {
            SCScreenshotManager.captureImage(contentFilter:f,configuration:c,completionHandler:deliver)
        } else {processing=false}
    }
}
