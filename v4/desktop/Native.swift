import AppKit
import Foundation

func rgb(_ hex: UInt32) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 255)/255, green: CGFloat((hex >> 8) & 255)/255, blue: CGFloat(hex & 255)/255, alpha: 1)
}
final class CommandCenter: NSObject, NSApplicationDelegate, NSWindowDelegate {
    let bg = rgb(0x10141b), surface = rgb(0x191f2a), ink = rgb(0xe8edf7), muted = rgb(0x9ba9bb), accent = rgb(0x75c6e5)
    var window: NSWindow!
    var item: NSStatusItem!
    let transcript = NSTextView()
    let input = NSTextField()
    let status = NSTextField(labelWithString: "CHECKING MODEL")
    let activity = NSTextField(labelWithString: "Ready • microphone off")
    let model = NSPopUpButton()
    var send: NSButton!, dictate: NSButton!
    var busy = false, speakEnabled = true, wakeEnabled = false, speaking = false
    var wakeProcess: Process?, speechProcess: Process?, dictationProcess: Process?, askProcess: Process?
    var requestGeneration = UUID(), voiceGeneration = UUID(), wakeGeneration = UUID()
    var quickButtons: [NSButton] = []
    let python: URL = {
        let home=FileManager.default.homeDirectoryForCurrentUser
        let root=Bundle.main.bundleURL.deletingLastPathComponent().deletingLastPathComponent()
        let choices=[ProcessInfo.processInfo.environment["JARVIS_V4_PYTHON"],
                     root.appendingPathComponent(".venv/bin/python").path,
                     home.appendingPathComponent("Library/Application Support/Jarvis V4/runtime/bin/python").path,
                     home.appendingPathComponent("Projects/Code/OpenJarvis-reference/.venv/bin/python").path].compactMap{$0}
        return URL(fileURLWithPath:choices.first(where:{FileManager.default.isExecutableFile(atPath:$0)}) ?? "/usr/bin/python3")
    }()
    var bridge: URL { Bundle.main.resourceURL! }
    func label(_ text: String, _ size: CGFloat, _ color: NSColor, _ weight: NSFont.Weight = .regular) -> NSTextField {
        let l = NSTextField(labelWithString: text); l.font = .systemFont(ofSize: size, weight: weight); l.textColor = color; return l
    }
    func place(_ v: NSView, _ parent: NSView, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) {
        v.frame = NSRect(x:x, y:y, width:w, height:h); parent.addSubview(v)
    }
    func panel(_ parent: NSView, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> NSView {
        let p = NSView(); p.wantsLayer = true; p.layer?.backgroundColor = surface.cgColor; p.layer?.cornerRadius = 14; place(p,parent,x,y,w,h); return p
    }
    func btn(_ title: String, _ action: Selector, _ parent: NSView, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> NSButton {
        let b = NSButton(title:title,target:self,action:action); b.bezelStyle = .rounded; place(b,parent,x,y,w,h);return b
    }
    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.regular)
        buildMainMenu()
        buildWindow()
        item = NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        item.button?.title = "◉ JARVIS"
        let menu = NSMenu()
        for (title,action) in [("Open Command Center",#selector(showWindow)),("Toggle hands-free wake word",#selector(toggleWake)),("Toggle spoken replies",#selector(toggleVoice)),("Start Ollama",#selector(startOllama)),("Stop active work",#selector(stopAll)),("Preferences…",#selector(preferences)),("Stop voice & microphone",#selector(stopVoice)),("Quit",#selector(quit))] {
            let mi = NSMenuItem(title:title,action:action,keyEquivalent:"");mi.target=self;menu.addItem(mi)
        }
        item.menu = menu
        showWindow()
        request(["kind":"history"], completion: { data in
            if let entries=data["messages"] as? [[String:String]], !entries.isEmpty {
                for message in entries { self.append(message["role"] == "user" ? "YOU" : "JARVIS",message["content"] ?? "") }
            } else { self.append("JARVIS","Command center ready. Ask a question, or choose a workspace. Local model availability is shown above.") }
        })
        refresh()
        Timer.scheduledTimer(withTimeInterval: 15, repeats: true) { [weak self] _ in self?.refresh() }
    }
    func buildMainMenu() {
        let main=NSMenu()
        let appItem=NSMenuItem();main.addItem(appItem)
        let appMenu=NSMenu(title:"Jarvis V4");appItem.submenu=appMenu
        for (title,selector,key) in [("Open Command Center",#selector(showWindow),"j"),("Toggle hands-free wake word",#selector(toggleWake),""),("Toggle spoken replies",#selector(toggleVoice),""),("Stop active work",#selector(stopAll),"."),("Preferences…",#selector(preferences),","),("Stop voice and microphone",#selector(stopVoice),""),("Quit Jarvis V4",#selector(quit),"q")] {
            let item=NSMenuItem(title:title,action:selector,keyEquivalent:key);item.target=self;appMenu.addItem(item)
        }
        let editItem=NSMenuItem();main.addItem(editItem)
        let edit=NSMenu(title:"Edit");editItem.submenu=edit
        for (title,action,key) in [("Undo","undo:","z"),("Cut","cut:","x"),("Copy","copy:","c"),("Paste","paste:","v"),("Select All","selectAll:","a")] {
            edit.addItem(NSMenuItem(title:title,action:NSSelectorFromString(action),keyEquivalent:key))
        }
        NSApp.mainMenu=main
    }
    func buildWindow() {
        window = NSWindow(contentRect:NSRect(x:0,y:0,width:920,height:650),styleMask:[.titled,.closable,.miniaturizable],backing:.buffered,defer:false)
        window.title="Jarvis V4";window.isReleasedWhenClosed=false;window.delegate=self;window.center()
        window.appearance=NSAppearance(named:.darkAqua);window.backgroundColor=bg
        let root=window.contentView!;root.wantsLayer=true;root.layer?.backgroundColor=bg.cgColor
        place(label("JARVIS",32,ink,.semibold),root,25,588,300,42)
        place(label("OPENJARVIS COMMAND CENTER",10,accent,.semibold),root,28,570,300,16)
        status.font = .monospacedSystemFont(ofSize:11,weight:.medium);status.textColor=muted;status.alignment = .right
        place(status,root,580,602,313,18)
        let left=panel(root,25,94,218,455)
        place(label("WORKSPACES",10,muted,.semibold),left,15,426,190,15)
        let commands=[("SOX","SOX git status"),("Portfolio","Portfolio git status"),("JEE Study Hub","JEE status"),("Upcoming tests","When is my next JEE test?"),("Backlog","What is my JEE backlog?"),("System status","System status"),("My tasks","show tasks")]
        for (i,pair) in commands.enumerated() {
            let b=btn(pair.0,#selector(quick(_:)),left,12,389-CGFloat(i)*32,194,28);b.toolTip=pair.1;quickButtons.append(b)
        }
        place(label("REASONING MODEL",10,muted,.semibold),left,15,145,190,16)
        model.addItem(withTitle:"qwen2.5:3b");place(model,left,12,110,194,28)
        _=btn("Start Ollama",#selector(startOllama),left,12,66,194,30)
        _=btn("Clear local memory",#selector(clearMemory),left,12,21,194,30)
        let right=panel(root,258,94,637,455)
        let scroll=NSScrollView();scroll.drawsBackground=false;scroll.hasVerticalScroller=true;scroll.borderType = .noBorder
        transcript.frame=NSRect(x:0,y:0,width:629,height:449);transcript.isEditable=false;transcript.isSelectable=true;transcript.drawsBackground=false
        transcript.font = .systemFont(ofSize:15);transcript.textColor=ink;transcript.textContainerInset=NSSize(width:18,height:17);transcript.isVerticallyResizable=true;transcript.isHorizontallyResizable=false;transcript.autoresizingMask=[.width];transcript.textContainer?.widthTracksTextView=true
        scroll.documentView=transcript;place(scroll,right,4,4,629,447)
        input.placeholderString="Ask or give an instruction…";input.font = .systemFont(ofSize:14);input.target=self;input.action=#selector(submit)
        place(input,root,25,29,613,42)
        dictate=btn("Dictate",#selector(dictateNow),root,645,31,82,38)
        send=btn("Send ↵",#selector(submit),root,731,31,78,38)
        _=btn("Stop",#selector(stopAll),root,813,31,82,38)
        activity.font = .systemFont(ofSize:11);activity.textColor=muted;place(activity,root,28,7,865,16)
    }
    @objc func showWindow() { window.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps:true);window.makeFirstResponder(input) }
    func windowShouldClose(_ sender:NSWindow)->Bool { window.orderOut(nil);return false }
    func append(_ who:String,_ text:String) {
        let textstore=transcript.textStorage!
        textstore.append(NSAttributedString(string:who+"\n",attributes:[.font:NSFont.systemFont(ofSize:11,weight:.semibold),.foregroundColor:who=="JARVIS" ? accent : muted]))
        textstore.append(NSAttributedString(string:text+"\n\n",attributes:[.font:NSFont.systemFont(ofSize:15),.foregroundColor:ink]))
        transcript.scrollRangeToVisible(NSRange(location:textstore.length,length:0))
    }
    func setBusy(_ value: Bool) {
        busy=value;send.isEnabled = !value;dictate.isEnabled = !value;quickButtons.forEach{$0.isEnabled = !value}
    }
    @discardableResult func request(_ payload:[String:Any],completion:@escaping ([String:Any])->Void) -> Process? {
        let p=Process(), stdin=Pipe(),out=Pipe()
        p.executableURL=python;p.arguments=["-B","-m","jarvis_v4.bridge"];p.currentDirectoryURL=bridge;p.standardInput=stdin;p.standardOutput=out;p.standardError=FileHandle.nullDevice
        let data:Data
        do {data=try JSONSerialization.data(withJSONObject:payload)} catch {completion(["error":error.localizedDescription]);return nil}
        do {try p.run()} catch {completion(["error":"Runtime unavailable: "+error.localizedDescription]);return nil}
        stdin.fileHandleForWriting.write(data);stdin.fileHandleForWriting.write(Data([10]));try? stdin.fileHandleForWriting.close()
        DispatchQueue.global(qos:.userInitiated).async {
            // Read data until EOF, emitting activity as it arrives.
            var buffer=Data(),last:[String:Any]=[:]
            while true {
                let chunk=out.fileHandleForReading.availableData
                if chunk.isEmpty {break};buffer.append(chunk)
                while let newline=buffer.firstIndex(of:10) {
                    let line=Data(buffer.prefix(upTo:newline));buffer.removeSubrange(...newline)
                    if let result=(try? JSONSerialization.jsonObject(with:line)) as? [String:Any] {
                        if let a=result["activity"] as? String {DispatchQueue.main.async{self.activity.stringValue=a}}
                        else {last=result}
                    }
                }
            }
            p.waitUntilExit()
            let response=last.isEmpty ? ["error":"Local runtime exited without a response."] : last
            DispatchQueue.main.async {completion(response)}
        }
        return p
    }
    func refresh() {
        request(["kind":"status"]) { d in
            let active=d["models"] as? [String] ?? [], installed=d["installed"] as? [String] ?? []
            let cloudReady = d["cloud_ready"] as? Bool ?? false
            self.status.stringValue = (active.isEmpty ? "LOCAL OFFLINE" : "LOCAL ONLINE") + (cloudReady ? " • CLOUD READY" : " • CLOUD OFF")
            self.status.textColor=active.isEmpty ? rgb(0xe8ae7b) : rgb(0x79d5ae)
            let current=self.model.titleOfSelectedItem ?? "qwen2.5:3b"
            var choices=Array(Set(active+installed)).sorted()
            if cloudReady { choices += (d["cloud_choices"] as? [String] ?? []).map { "Cloud · " + $0 } }
            if !choices.isEmpty && choices != self.model.itemTitles {self.model.removeAllItems();self.model.addItems(withTitles:choices);self.model.selectItem(withTitle:choices.contains(current) ? current : choices[0])}
        }
    }
    @objc func quick(_ sender:NSButton) { if let q=sender.toolTip {ask(q)} }
    @objc func submit() {
        let q=input.stringValue.trimmingCharacters(in:.whitespacesAndNewlines);guard !q.isEmpty && !busy else{return}
        input.stringValue="";ask(q)
    }
    func ask(_ q:String) {
        guard !busy else{return}
        let selection = model.titleOfSelectedItem ?? "qwen2.5:3b"
        if selection.hasPrefix("Cloud · ") {
            let a=NSAlert();a.messageText="Send this prompt to the selected cloud model?"
            a.informativeText="The text of this request may leave your Mac. Local files, history and memory are not automatically included. Avoid sending private information. Cloud mode is optional."
            a.addButton(withTitle:"Send to cloud");a.addButton(withTitle:"Cancel")
            guard a.runModal() == .alertFirstButtonReturn else {input.stringValue=q;return}
        }
        pauseWake();stopSpeech();setBusy(true);append("YOU",q);activity.stringValue="Working…"
        let generation=UUID();requestGeneration=generation
        askProcess=request(["kind":"ask","question":q,"model":selection]) { d in
            guard self.requestGeneration == generation else {return}
            self.askProcess=nil
            let answer=d["result"] as? String ?? d["error"] as? String ?? "No response"
            self.append("JARVIS",answer);self.setBusy(false);self.activity.stringValue="Ready • microphone off"
            if self.speakEnabled {self.speak(answer)} else {self.armWake()}
        }
    }
    func speak(_ text:String) {
        stopSpeech();speaking=true
        let p=Process();p.executableURL=URL(fileURLWithPath:"/usr/bin/say")
        p.arguments=["-v","Daniel (English (UK))","-r","181","-f","-"]
        let pipe=Pipe();p.standardInput=pipe;p.standardError=FileHandle.nullDevice
        p.terminationHandler={ [weak self] process in DispatchQueue.main.async {if self?.speechProcess === process {self?.speechProcess=nil;self?.speaking=false;self?.armWake()}}}
        do {try p.run();speechProcess=p;pipe.fileHandleForWriting.write(Data(String(text.prefix(1600)).utf8));try? pipe.fileHandleForWriting.close()} catch {speaking=false;armWake()}
    }
    func stopSpeech(){if let p=speechProcess,p.isRunning{p.terminate()};speechProcess=nil;speaking=false}
    @objc func dictateNow() { listen(false) }
    func listen(_ handsFree:Bool) {
        guard !busy else{return}
        pauseWake();stopSpeech();setBusy(true);activity.stringValue="Listening locally • speak for up to 7 seconds"
        let generation=UUID();voiceGeneration=generation
        dictationProcess=request(["kind":"dictate"]) { d in
            guard self.voiceGeneration == generation else{return}
            self.dictationProcess=nil;self.setBusy(false)
            if let e=d["error"] as? String {self.activity.stringValue="Dictation unavailable";self.append("JARVIS",e);self.wakeEnabled=false;return}
            let text=d["result"] as? String ?? ""
            if text.isEmpty {self.activity.stringValue="No speech detected";self.armWake()}
            else if handsFree && self.wakeEnabled {self.ask(text)}
            else {self.input.stringValue=text;self.activity.stringValue="Transcript ready — press Send to confirm"}
        }
    }
    func pauseWake(){wakeGeneration=UUID();if let p=wakeProcess,p.isRunning {p.terminate()};wakeProcess=nil}
    func armWake() {
        guard wakeEnabled && !busy && !speaking && wakeProcess == nil else{return}
        activity.stringValue="Wake word active • local microphone listening"
        let generation=UUID();wakeGeneration=generation
        wakeProcess=request(["kind":"wake"]) { d in
            guard self.wakeGeneration == generation else{return}
            self.wakeProcess=nil
            guard self.wakeEnabled && !self.busy && !self.speaking else{return}
            if d["result"] as? String == "wake" {self.showWindow();self.listen(true)}
            else {self.wakeEnabled=false;self.activity.stringValue="Wake word unavailable — microphone off"}
        }
    }
    @objc func toggleWake() {
        if wakeEnabled {stopVoice();return}
        let a=NSAlert();a.messageText="Enable hands-free wake word?"
        a.informativeText="Jarvis listens locally for Hey Jarvis. A detected wake word records a short request and submits it automatically. No audio is uploaded. Stop disables the microphone."
        a.addButton(withTitle:"Enable");a.addButton(withTitle:"Cancel")
        if a.runModal() == .alertFirstButtonReturn {wakeEnabled=true;armWake()}
    }
    @objc func toggleVoice(){speakEnabled.toggle();if !speakEnabled {stopSpeech()};activity.stringValue=speakEnabled ? "Spoken replies enabled" : "Spoken replies disabled"}
    @objc func stopVoice(){
        wakeEnabled=false;pauseWake();stopSpeech();voiceGeneration=UUID()
        if let p=dictationProcess,p.isRunning{p.terminate();setBusy(false)}
        dictationProcess=nil;activity.stringValue="Voice and wake word stopped • microphone off"
    }
    @objc func stopAll(){
        stopVoice();requestGeneration=UUID()
        if let p=askProcess,p.isRunning {p.terminate();request(["kind":"cancelled"]){_ in };append("JARVIS","Request cancelled.")}
        askProcess=nil;setBusy(false);activity.stringValue="Stopped • microphone off"
    }
    @objc func preferences(){
        guard !busy else{return}
        request(["kind":"preferences"]){ d in
            let a=NSAlert();a.messageText="Jarvis personality";a.informativeText="Adjust the tone of local reasoning. This does not change capabilities or permissions."
            let view=NSView(frame:NSRect(x:0,y:0,width:350,height:105))
            let l=NSTextField(labelWithString:"Dry humour (0–100)");l.frame=NSRect(x:0,y:82,width:350,height:18);view.addSubview(l)
            let slider=NSSlider(value:Double(d["humor"] as? Int ?? 25),minValue:0,maxValue:100,target:nil,action:nil);slider.frame=NSRect(x:0,y:58,width:350,height:20);view.addSubview(slider)
            let style=NSTextField(string:d["personality"] as? String ?? "Direct, composed and constructive.");style.frame=NSRect(x:0,y:0,width:350,height:49);style.cell?.wraps=true;view.addSubview(style)
            a.accessoryView=view;a.addButton(withTitle:"Save");a.addButton(withTitle:"Cancel")
            if a.runModal() == .alertFirstButtonReturn {self.request(["kind":"save_preferences","humor":Int(slider.doubleValue),"personality":style.stringValue]){r in self.activity.stringValue=r["result"] as? String ?? r["error"] as? String ?? "Preferences unavailable"}}
        }
    }
    @objc func startOllama(){NSWorkspace.shared.openApplication(at:URL(fileURLWithPath:"/Applications/Ollama.app"),configuration:NSWorkspace.OpenConfiguration()){ _,error in DispatchQueue.main.async{self.activity.stringValue=error == nil ? "Ollama launch requested — checking model" : "Ollama launch failed";self.refresh()}}}
    @objc func clearMemory(){guard !busy else{return};let a=NSAlert();a.messageText="Clear local Jarvis memory?";a.informativeText="Chat history, saved facts and activity history will be deleted. Your task list stays intact.";a.addButton(withTitle:"Cancel");a.addButton(withTitle:"Clear");if a.runModal() == .alertSecondButtonReturn {request(["kind":"clear"]){d in if d["result"] != nil{self.transcript.string="";self.append("JARVIS","Local memory cleared.")}else{self.append("JARVIS",d["error"] as? String ?? "Unable to clear memory")}}}}
    @objc func quit(){stopAll();NSApp.terminate(nil)}
    func applicationWillTerminate(_ notification:Notification){stopAll()}
}
let app=NSApplication.shared
let delegate=CommandCenter()
app.delegate=delegate
app.setActivationPolicy(.regular)
app.run()
