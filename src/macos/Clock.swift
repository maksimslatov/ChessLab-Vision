import Cocoa
import ScreenCaptureKit
import Vision

final class ChessClock {
    private var timer:Timer?
    private var token=UUID()
    private var busy=false
    func stop(){
        timer?.invalidate()
        timer=nil
        token=UUID()
        busy=false
    }
    static func parse(_ value:String)->Int? {
        let compact=value.replacingOccurrences(of:" ",with:"").replacingOccurrences(of:",",with:".")
        let parts=compact.split(separator:":",omittingEmptySubsequences:false)
        if parts.count==1 && compact.contains(".") {
            let decimal=compact.split(separator:".",omittingEmptySubsequences:false)
            if decimal.count==2,(1...2).contains(decimal[0].count),(1...2).contains(decimal[1].count),
               decimal.allSatisfy({$0.allSatisfy({$0.isNumber})}),let val=Double(compact),val<60 {
                return Int((val*1000).rounded())
            }
        }
        guard parts.count==2,parts[0].count<=3,let min=Int(parts[0]),min>=0,min<=180 else{return nil}
        let last=parts[1].split(separator:".",omittingEmptySubsequences:false)
        guard last.count<=2,last[0].count==2,let sec=Int(last[0]),(0..<60).contains(sec) else{return nil}
        var extra=0
        if last.count==2 {
            guard (1...2).contains(last[1].count),let fraction=Int(last[1]),fraction>=0 else{return nil}
            extra=fraction*(last[1].count==1 ? 100:10)
        }
        return (min*60+sec)*1000+extra
    }
    static func read(_ image:CGImage) -> Int? {
        let request=VNRecognizeTextRequest()
        request.recognitionLevel = .fast
        request.usesLanguageCorrection=false
        request.recognitionLanguages=["en-US"]
        do {try VNImageRequestHandler(cgImage:image,options:[:]).perform([request])} catch{return nil}
        let times=(request.results ?? []).compactMap { observation -> Int? in
            guard let top=observation.topCandidates(1).first,top.confidence>=0.4 else{return nil}
            return parse(top.string)
        }
        return times.count==1 ? times[0] : nil
    }
    func start(rect:CGRect,display:CGRect,filter:SCContentFilter,owner:Controller) {
        stop()
        let key=token
        guard display.contains(rect) else{owner.emit("clock","invalid");return}
        let config=SCStreamConfiguration()
        config.sourceRect=rect.offsetBy(dx:-display.minX,dy:-display.minY)
        config.showsCursor=false
        config.height=96
        config.width=min(800,Int(96*rect.width/rect.height))
        config.scalesToFit=true
        timer=Timer.scheduledTimer(withTimeInterval:0.48,repeats:true){[weak self,weak owner] _ in
            guard let self=self,let owner=owner,!self.busy,self.token==key else{return}
            self.busy=true
            SCScreenshotManager.captureImage(contentFilter:filter,configuration:config){image,_ in
                DispatchQueue.global(qos:.utility).async {
                    let result=image.flatMap(Self.read)
                    DispatchQueue.main.async {
                        guard self.token==key else{return}
                        self.busy=false
                        owner.emit("clock",result.map(String.init) ?? "invalid")
                    }
                }
            }
        }
        timer?.fire()
    }
}
