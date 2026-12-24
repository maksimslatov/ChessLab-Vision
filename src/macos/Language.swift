import Cocoa
import WebKit

/// One preference for both web views and native dialogs.
final class AppLanguage: NSObject, WKScriptMessageHandler {
    static let shared = AppLanguage()
    private let views = NSHashTable<WKWebView>.weakObjects()
    private let preference = "interfaceLanguage"
    private(set) var code: String

    private override init() {
        let preferred = Locale.preferredLanguages.first?.lowercased() ?? "en"
        let saved = UserDefaults.standard.string(forKey: "interfaceLanguage")
        code = (saved == "en" || saved == "tr") ? saved! : (preferred.hasPrefix("tr") ? "tr" : "en")
        super.init()
    }

    func attach(_ view: WKWebView) {
        views.add(view)
        let bridge = view.configuration.userContentController
        bridge.add(self, name: "language")
        bridge.addUserScript(WKUserScript(source: "window.initialLanguage = '\(code)'",
                                            injectionTime: .atDocumentStart, forMainFrameOnly: true))
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, message.frameInfo.request.url?.isFileURL == true,
              let value = message.body as? String else { return }
        if value == "ready" {
            message.webView?.evaluateJavaScript("setLanguage('\(code)')")
            return
        }
        guard ["en", "tr"].contains(value), code != value else { return }
        code = value
        UserDefaults.standard.set(code, forKey: preference)
        updateMenu()
        for view in views.allObjects {
            view.evaluateJavaScript("setLanguage('\(code)')")
            if view.url?.lastPathComponent == "elo.html" {
                view.window?.title = benchmarkTitle
            }
        }
    }

    var benchmarkTitle: String {
        "ChessLab Vision · " + localized("Elo test merkezi", "Elo benchmarks")
    }

    func updateMenu() {
        let menu = NSMenu()
        let groups = [
            ("ChessLab Vision", [(localized("Çık","Quit"),"terminate:","q")]),
            (localized("Düzen","Edit"), [(localized("Kes","Cut"),"cut:","x"),
                                        (localized("Kopyala","Copy"),"copy:","c"),
                                        (localized("Yapıştır","Paste"),"paste:","v"),
                                        (localized("Tümünü seç","Select All"),"selectAll:","a")])
        ]
        for (title,items) in groups {
            let sub = NSMenu(title:title)
            menu.addItem(withTitle:title, action:nil, keyEquivalent:"").submenu = sub
            for (name,action,key) in items {
                sub.addItem(withTitle:name, action:Selector(action), keyEquivalent:key)
            }
        }
        NSApp.mainMenu = menu
    }
}

func localized(_ tr: String, _ en: String) -> String {
    AppLanguage.shared.code == "tr" ? tr : en
}
