import Cocoa
import ScreenCaptureKit
import CoreImage

// System picker grants access to the display chosen by the user for this session.
final class DisplaySession: NSObject, SCContentSharingPickerObserver, SCStreamDelegate, SCStreamOutput {
    weak var owner: Controller?
    private var stream: SCStream?
    private var waiting = false
    private var latest: CGImage?
    private let context = CIContext(options:[.cacheIntermediates:false])
    func choose(_ controller:Controller) {
        close()
        owner=controller
        waiting=true
        controller.emit("sharing","macOS seçicisinde tahtanın olduğu ekranı seçip paylaş.")
        let picker=SCContentSharingPicker.shared
        var config=SCContentSharingPickerConfiguration()
        config.allowedPickerModes = [.singleDisplay]
        config.allowsChangingSelectedContent=false
        picker.defaultConfiguration=config
        picker.add(self)
        picker.isActive=true
        picker.present(using:.display)
    }
    func close() {
        waiting=false
        latest=nil
        if let active=stream {
            stream=nil
            active.stopCapture { _ in }
        }
        if owner != nil {
            let picker=SCContentSharingPicker.shared
            picker.remove(self)
            picker.isActive=false
        }
        owner=nil
    }
    private func fail(_ message:String){
        guard let controller=owner else{return}
        controller.pauseCapture()
        controller.emit("paused",message)
    }
    func contentSharingPicker(_ picker:SCContentSharingPicker,didCancelFor stream:SCStream?){
        DispatchQueue.main.async { if self.waiting {self.fail("Paylaşım iptal edildi. Devam et ile tekrar seç.")} }
    }
    func contentSharingPickerStartDidFailWithError(_ error:Error){
        DispatchQueue.main.async { if self.waiting {self.fail("Ekran seçici açılamadı. "+error.localizedDescription)} }
    }
    func contentSharingPicker(_ picker:SCContentSharingPicker,didUpdateWith filter:SCContentFilter,for stream:SCStream?){
        DispatchQueue.main.async {
            guard self.waiting, let controller=self.owner,let rect=controller.region else{return}
            self.waiting=false
            let display=filter.includedDisplays.first?.frame ?? (NSScreen.screens.count==1 ? CGDisplayBounds(CGMainDisplayID()) : filter.contentRect)
            guard display.contains(rect) else {self.fail("Farklı ekran seçildi. Tahtanın olduğu ekranı seç.");return}
            let c=SCStreamConfiguration()
            c.sourceRect=rect.offsetBy(dx:-display.minX,dy:-display.minY)
            c.width=644;c.height=644;c.scalesToFit=true
            c.showsCursor=false
            c.pixelFormat=kCVPixelFormatType_32BGRA
            c.minimumFrameInterval=CMTime(value:1,timescale:20)
            c.capturesAudio=false
            controller.displayFrame=display
            controller.filter=filter
            let active=SCStream(filter:filter,configuration:c,delegate:self)
            self.stream=active
            do {
                try active.addStreamOutput(self,type:.screen,sampleHandlerQueue:.main)
                active.startCapture { err in
                    DispatchQueue.main.async {
                        guard self.stream===active else{return}
                        if let err=err {self.fail("Paylaşım başlamadı. "+err.localizedDescription);return}
                        controller.emit("sharing","Ekran paylaşılıyor. Tahta okunuyor…")
                        controller.beginTimer()
                        DispatchQueue.main.asyncAfter(deadline:.now()+5){
                            if self.stream===active && self.latest==nil {self.fail("Görüntü gelmedi. Devam et ile ekranı yeniden seç.")}
                        }
                    }
                }
            }catch{self.fail(error.localizedDescription)}
        }
    }
    func stream(_ stream:SCStream,didStopWithError error:Error){
        DispatchQueue.main.async {
            if self.stream===stream {self.fail("Ekran paylaşımı durdu. Devam et ile tekrar seç.")}
        }
    }
    func stream(_ stream:SCStream,didOutputSampleBuffer sampleBuffer:CMSampleBuffer,of type:SCStreamOutputType){
        guard self.stream===stream,type == .screen, sampleBuffer.isValid,
              let info=CMSampleBufferGetSampleAttachmentsArray(sampleBuffer,createIfNecessary:false) as? [[SCStreamFrameInfo:Any]],
              let raw=info.first?[.status] as? Int,let status=SCFrameStatus(rawValue:raw) else{return}
        if status == .idle {return}
        guard status == .complete,let pixel=sampleBuffer.imageBuffer else {
            latest=nil
            if owner?.player.enabled==true {owner?.halt("Ekran görüntüsü kesildi.")}
            return
        }
        let image=CIImage(cvPixelBuffer:pixel)
        latest=context.createCGImage(image,from:image.extent)
    }
    var isActive:Bool {stream != nil}
    var image:CGImage? {latest}
}
