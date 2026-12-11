import AppKit
import ServiceManagement

struct Prop: Decodable {
    let file: String
    let x, y: Int
}

struct Pose: Decodable {
    let prop: Prop?
    let file: String
    let x, y, ticks, speed: Int
}
let resource = Bundle.main.resourceURL!
let pets = try PropertyListDecoder().decode([String:[String:[Pose]]].self,
    from: Data(contentsOf: resource.appendingPathComponent("Pets.plist")))
// Species share a stable point scale through every pose. Glaceon is matched at the face and shoulder.
let displayScale: [String:CGFloat] = ["Eevee":112.0/100, "Vaporeon":120.0/136,
    "Jolteon":119.0/111, "Flareon":119.0/114, "Espeon":120.0/117,
    "Umbreon":119.0/112, "Leafeon":121.0/123, "Glaceon":1.22, "Sylveon":121.0/123]
let sizeKey = "desktopPetSizePercent"
let sizeRange = 50...150
let storedPercent = UserDefaults.standard.integer(forKey:sizeKey)
var sizePercent = sizeRange.contains(storedPercent) ? storedPercent : 100
var petZoom: CGFloat { CGFloat(sizePercent) / 100 }

let playNames = ["Eevee":"Wave hello", "Sylveon":"Ribbon twirl", "Espeon":"Float a berry", "Umbreon":"Glow your rings", "Jolteon":"Thunderbolt", "Flareon":"Puff a flame", "Vaporeon":"Play with a bubble", "Glaceon":"Blow a snow crystal", "Leafeon":"Blow a leaf"]
let evolutions = pets.keys.filter { !$0.contains("_") }.sorted()
var images = [String:NSImage]()
func sprite(_ pet: String, _ file: String) -> NSImage {
    let key = pet + "/" + file
    if let image = images[key] { return image }
    let url = resource.appendingPathComponent(key)
    let image = NSImage(contentsOf: url)!
    let retinaPath = url.deletingPathExtension().path + "@2x.png"
    if let data = FileManager.default.contents(atPath: retinaPath),
       let rep = NSBitmapImageRep(data: data),
       rep.pixelsWide == Int(image.size.width * 2),
       rep.pixelsHigh == Int(image.size.height * 2) {
        rep.size = image.size
        image.addRepresentation(rep)
    }
    images[key] = image
    return image
}
func label(_ pet: String) -> String {
    pet.replacingOccurrences(of: "_", with: " ").replacingOccurrences(of: "ShinyGold", with: "Shiny Gold")
}
final class PetView: NSView {
    var pet: String
    var action = "Walk", frameIndex = 0, ticks = 0, age = 0, direction: CGFloat = -1
    var grab: NSPoint?
    var poses: [Pose] { pets[pet]![action]! }
    private var usesGlaceonScale: Bool {
        pet.split(separator: "_").first == "Glaceon"
    }
    private static func canvasSize(for pet: String) -> NSSize {
        let glaceon = speciesName(pet) == "Glaceon"
        return NSSize(width:ceil((glaceon ? 284 : 240) * petZoom),
                      height:ceil((glaceon ? 168 : 160) * petZoom))
    }
    func updateCanvas() {
        let size = Self.canvasSize(for: pet)
        guard frame.size != size, let panel = window else { return }
        let previous = panel.frame
        panel.setContentSize(size)
        var x = previous.midX - size.width / 2
        if let visible = panel.screen?.visibleFrame {
            x = min(max(x, visible.minX), visible.maxX - size.width)
        }
        panel.setFrameOrigin(NSPoint(x: x, y: previous.minY))
    }
    init(_ pet: String) {
        self.pet = pet
        super.init(frame: NSRect(origin: .zero, size: Self.canvasSize(for: pet)))
    }
    required init?(coder: NSCoder) { fatalError() }
    override func draw(_ rect: NSRect) {
        NSColor.clear.setFill()
        rect.fill(using: .copy)
        let p = poses[frameIndex], image = sprite(pet,p.file)
        NSGraphicsContext.saveGraphicsState()
        let transform = NSAffineTransform()
        // Leave room for AppKit's fractional-scale sampling at the planted sole.
        transform.translateX(by: bounds.midX, yBy: usesGlaceonScale ? 0.5 * petZoom : 0)
        let species = String(pet.prefix { $0 != "_" })
        let scale = (displayScale[species] ?? 1) * petZoom
        transform.scaleX(by: direction > 0 ? -scale : scale, yBy: scale)
        transform.concat()
        NSGraphicsContext.current?.imageInterpolation = .high
        image.draw(in: NSRect(x: -CGFloat(p.x),y: CGFloat(p.y)-image.size.height,width:image.size.width,height:image.size.height))
        if let prop = p.prop {
            let overlay = sprite(pet,prop.file)
            overlay.draw(in:NSRect(origin:NSPoint(x:prop.x,y:prop.y),size:overlay.size))
        }
        NSGraphicsContext.restoreGraphicsState()
    }
    func start(_ next: String) {
        action = next
        frameIndex = 0
        ticks = 0
        age = Int.random(in: 95...220)
        needsDisplay = true
    }
    func step() {
        guard grab == nil, let w = window, let screen = w.screen ?? NSScreen.main else { return }
        let bounds = screen.visibleFrame
        let p = poses[frameIndex]
        var origin = w.frame.origin
        // The existing speed table was authored against Glaceon's earlier display
        // scale. Its floor travel follows the same fraction of a stride after resizing.
        let stride: CGFloat = usesGlaceonScale ? displayScale["Glaceon"]! / (122.0 / 112.0) : 1
        origin.x += direction * CGFloat(p.speed) * stride * petZoom
        let overhang: CGFloat = usesGlaceonScale ? 0 : 55 * petZoom
        let left = bounds.minX - overhang, right = bounds.maxX - w.frame.width + overhang
        if origin.x <= left { direction = 1; origin.x = left }
        if origin.x >= right { direction = -1; origin.x = right }
        origin.y = max(bounds.minY, min(bounds.maxY - w.frame.height, origin.y - 6))
        if origin != w.frame.origin { w.setFrameOrigin(origin) }
        ticks += 1
        if ticks >= p.ticks {
            ticks = 0
            frameIndex = (frameIndex + 1) % poses.count
            needsDisplay = true
            if ["EvolvedAction","Play","Stretch"].contains(action) && frameIndex == 0 { start("Stand"); return }
        }
        age -= 1
        if age <= 0 && !["EvolvedAction","Play","Stretch"].contains(action) {
            var choices = ["Walk","Walk","Run","Sit","Stand"]
            choices += ["Play","Stretch"].filter { pets[pet]?[$0] != nil }
            start(choices.randomElement()!)
        }
    }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) { grab = event.locationInWindow; start("Sit") }
    override func mouseDragged(with event: NSEvent) {
        guard let g = grab else { return }
        let m = NSEvent.mouseLocation
        window?.setFrameOrigin(NSPoint(x:m.x-g.x,y:m.y-g.y))
    }
    override func mouseUp(with event: NSEvent) { grab = nil; start("Walk") }
    override func menu(for event: NSEvent) -> NSMenu? {
        let m = NSMenu()
        if pet.hasPrefix("Eevee_") {
            for species in evolutions {
                let item = m.addItem(withTitle:"Evolve into " + species, action:#selector(evolve(_:)),keyEquivalent:"")
                item.target = self
                item.representedObject = species + (pet.hasSuffix("_Shiny") ? "_Shiny" : "")
            }
            m.addItem(.separator())
        }
        if pets[pet]?["Play"] != nil {
            let species = String(pet.prefix { $0 != "_" })
            let title = pet.hasPrefix("Eevee_Female") ? "Scritch an ear" : (playNames[species] ?? "Play")
            m.addItem(withTitle:title, action:#selector(play), keyEquivalent:"").target = self
            m.addItem(.separator())
        }
        for (title, action) in [("Stretch","Stretch"), ("Go for a run","Run"), ("Sit and rest","Sit")] where pets[pet]?[action] != nil {
            let choice = m.addItem(withTitle:title, action:#selector(performAction(_:)),keyEquivalent:"")
            choice.representedObject = action
            choice.target = self
        }
        m.addItem(withTitle:"Add another " + label(pet), action:#selector(addCopy), keyEquivalent:"").target = self
        let hide = m.addItem(withTitle:"Hide " + label(pet), action:#selector(hideSpecies),keyEquivalent:"")
        hide.target = self
        let item = m.addItem(withTitle:"Dismiss " + label(pet), action:#selector(dismissPet),keyEquivalent:"")
        item.target = self
        return m
    }
    @objc func evolve(_ sender: NSMenuItem) {
        pet = sender.representedObject as! String
        controller.remember()
        controller.refreshVisibility()
        updateCanvas()
        start(pets[pet]!["EvolvedAction"] == nil ? "Stand" : "EvolvedAction")
    }
    @objc func play() { start("Play") }
    @objc func performAction(_ sender: NSMenuItem) {
        if let next = sender.representedObject as? String { start(next) }
    }
    @objc func addCopy() { controller.spawn(pet) }
    @objc func hideSpecies() { controller.select(false, pet:pet) }
    @objc func dismissPet() { controller.remove(self) }
}
func speciesName(_ pet: String) -> String {
    String(pet.prefix { $0 != "_" })
}
final class Controller: NSObject, NSApplicationDelegate, NSMenuDelegate {
    var windows = [NSPanel]()
    private let settingsKey = "desktopPetSelectionV1"
    private var savingSelection = false
    private var visibilityItems = [String:NSMenuItem]()
    private let displayMenu = NSMenu(title:"Move to Display")
    private let displayKey = "desktopPetDisplayUUID"
    private func displayID(_ screen: NSScreen) -> String? {
        guard let number = screen.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber,
              let uuid = CGDisplayCreateUUIDFromDisplayID(number.uint32Value)?.takeRetainedValue() else { return nil }
        return CFUUIDCreateString(nil, uuid) as String
    }
    private var preferredScreen: NSScreen? {
        guard let id = UserDefaults.standard.string(forKey:displayKey) else { return nil }
        return NSScreen.screens.first { displayID($0) == id }
    }
    @objc func movePets(_ item: NSMenuItem) {
        guard let id = item.representedObject as? String,
              let screen = NSScreen.screens.first(where:{ displayID($0) == id }) else { return }
        UserDefaults.standard.set(id,forKey:displayKey)
        let target = screen.visibleFrame
        for panel in windows {
            let source = panel.screen?.visibleFrame ?? target
            let fraction = (panel.frame.minX - source.minX) / max(1,source.width - panel.frame.width)
            panel.setFrameOrigin(NSPoint(x:target.minX + min(1,max(0,fraction)) * max(0,target.width-panel.frame.width),y:target.minY))
        }
    }
    private func populateDisplays() {
        displayMenu.removeAllItems()
        let screens = NSScreen.screens
        let current = windows.isEmpty ? preferredScreen : windows.first?.screen
        for (i,screen) in screens.enumerated() {
            guard let id = displayID(screen) else { continue }
            let duplicate = screens.filter { $0.localizedName == screen.localizedName }.count > 1
            let name = duplicate ? "\(screen.localizedName) (\(i+1))" : screen.localizedName
            let item = displayMenu.addItem(withTitle:name,action:#selector(movePets(_:)),keyEquivalent:"")
            item.representedObject = id
            item.target = self
            if current == screen && windows.allSatisfy({ $0.screen == screen }) { item.state = .on }
        }
    }
    private var hideAllItem: NSMenuItem!
    private let sizeLabel = NSTextField(labelWithString:"")
    private func sizeControl() -> NSMenuItem {
        let row = NSView(frame:NSRect(x:0,y:0,width:216,height:52))
        sizeLabel.frame = NSRect(x:15,y:28,width:185,height:19)
        sizeLabel.font = .menuFont(ofSize:13)
        sizeLabel.stringValue = "Size · \(sizePercent)%"
        row.addSubview(sizeLabel)
        let slider = NSSlider(value:Double(sizePercent),minValue:Double(sizeRange.lowerBound),
                              maxValue:Double(sizeRange.upperBound),target:self,action:#selector(resizePets(_:)))
        slider.isContinuous = true
        slider.frame = NSRect(x:13,y:5,width:190,height:20)
        slider.setAccessibilityLabel("Size of all Eevee Friends, percent")
        row.addSubview(slider)
        let item = NSMenuItem()
        item.view = row
        return item
    }
    @objc func resizePets(_ slider: NSSlider) {
        sizePercent = Int(slider.doubleValue.rounded())
        sizeLabel.stringValue = "Size · \(sizePercent)%"
        UserDefaults.standard.set(sizePercent,forKey:sizeKey)
        for panel in windows {
            guard let view = panel.contentView as? PetView else { continue }
            view.updateCanvas()
            view.needsDisplay = true
        }
    }
    var status: NSStatusItem!
    var timer: Timer?
    func applicationDidFinishLaunching(_ notification: Notification) {
        status = NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        status.button?.title = "🐾"
        status.button?.toolTip = "Eevee Friends"
        let menu = NSMenu()
        for shiny in [false,true] {
            let title = shiny ? "Shiny" : "Classic"
            let group = NSMenu(title:title)
            menu.addItem(withTitle:title,action:nil,keyEquivalent:"").submenu = group
            for key in pets.keys.sorted() where key.contains("_Shiny") == shiny {
                let name = label(key.replacingOccurrences(of:"_ShinyGold",with:"_Gold").replacingOccurrences(of:"_Shiny",with:""))
                let item = group.addItem(withTitle:name,action:#selector(togglePet(_:)),keyEquivalent:"")
                item.target = self
                item.representedObject = key
                visibilityItems[key] = item
            }
            group.addItem(.separator())
            let all = group.addItem(withTitle:"Select all "+title.lowercased(),action:#selector(selectGroup(_:)),keyEquivalent:"")
            all.target = self
            all.representedObject = shiny
        }
        menu.addItem(.separator())
        menu.addItem(withTitle:"Move to Display",action:nil,keyEquivalent:"").submenu = displayMenu
        displayMenu.delegate = self
        menu.addItem(sizeControl())
        menu.addItem(.separator())
        hideAllItem = menu.addItem(withTitle:"Hide All Eevee Friends",action:#selector(toggleAll),keyEquivalent:"")
        hideAllItem.target = self
        menu.addItem(.separator())
        if #available(macOS 13, *) {
            menu.addItem(withTitle:"Open at Login",action:#selector(toggleLogin(_:)),keyEquivalent:"").target = self
            menu.delegate = self
        }
        menu.addItem(withTitle:"Quit Eevee Friends",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        status.menu = menu
        if let saved = UserDefaults.standard.dictionary(forKey:settingsKey),
           let roster = saved["roster"] as? [String] {
            let hiddenSpecies = saved["hidden"] as? [String] ?? []
            let hidden = Set(saved["hiddenVariants"] as? [String] ?? pets.keys.filter { hiddenSpecies.contains(speciesName($0)) })
            if saved["allHidden"] as? Bool != true {
                for pet in roster where pets[pet] != nil && !hidden.contains(pet) { spawn(pet) }
            }
        } else {
            spawn("Eevee_Female")
            if CommandLine.arguments.contains("--family") { evolutions.forEach { spawn($0) } }
        }
        savingSelection = true
        remember()
        refreshVisibility()
        timer = Timer.scheduledTimer(withTimeInterval:0.04,repeats:true) { [weak self] _ in
            self?.windows.filter { $0.isVisible }.forEach { ($0.contentView as? PetView)?.step() }
        }
    }
    func menuNeedsUpdate(_ menu: NSMenu) {
        if menu === displayMenu { populateDisplays(); return }
        guard #available(macOS 13, *), let item = menu.items.first(where:{ $0.action == #selector(toggleLogin(_:)) }) else { return }
        switch SMAppService.mainApp.status {
        case .enabled: item.state = .on
        case .requiresApproval: item.state = .mixed
        default: item.state = .off
        }
    }
    @available(macOS 13, *)
    @objc func toggleLogin(_ item: NSMenuItem) {
        let service = SMAppService.mainApp
        do {
            switch service.status {
            case .enabled: try service.unregister()
            case .requiresApproval: SMAppService.openSystemSettingsLoginItems()
            default:
                try service.register()
                if service.status == .requiresApproval { SMAppService.openSystemSettingsLoginItems() }
            }
        } catch {
            let alert = NSAlert(error:error)
            alert.messageText = "Couldn’t update Open at Login"
            alert.addButton(withTitle:"OK")
            alert.addButton(withTitle:"Open Login Items")
            if alert.runModal() == .alertSecondButtonReturn { SMAppService.openSystemSettingsLoginItems() }
        }
        if let menu = item.menu { menuNeedsUpdate(menu) }
    }
    func refreshVisibility() {
        hideAllItem.title = windows.isEmpty ? "Show All Eevee Friends" : "Hide All Eevee Friends"
        for (pet,item) in visibilityItems {
            let exists = windows.contains { ($0.contentView as? PetView)?.pet == pet }
            item.state = exists ? .on : .off
        }
    }
    func remember() {
        guard savingSelection else { return }
        let roster = windows.compactMap { ($0.contentView as? PetView)?.pet }
        UserDefaults.standard.set(["roster":roster],forKey:settingsKey)
    }
    func select(_ selected: Bool, pet: String) {
        let matching = windows.filter { ($0.contentView as? PetView)?.pet == pet }
        if selected {
            if matching.isEmpty { spawn(pet) }
        } else {
            matching.forEach { $0.close() }
            windows.removeAll { ($0.contentView as? PetView)?.pet == pet }
            refreshVisibility()
            remember()
        }
    }
    @objc func togglePet(_ sender: NSMenuItem) {
        guard let pet = sender.representedObject as? String else { return }
        select(sender.state != .on, pet:pet)
    }
    @objc func selectGroup(_ sender: NSMenuItem) {
        guard let shiny = sender.representedObject as? Bool else { return }
        for pet in pets.keys.sorted() where pet.contains("_Shiny") == shiny { select(true,pet:pet) }
    }
    @objc func toggleAll() {
        if windows.isEmpty {
            for pet in pets.keys.sorted() { spawn(pet) }
        } else {
            windows.forEach { $0.close() }
            windows.removeAll()
            refreshVisibility()
            remember()
        }
    }
    func spawn(_ pet: String) {
        guard let screen = preferredScreen ?? NSScreen.screens.first(where: { $0.frame.contains(NSEvent.mouseLocation) }) ?? NSScreen.main else { return }
        let view = PetView(pet)
        let w = NSPanel(contentRect:view.frame,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
        w.isOpaque = false
        w.backgroundColor = .clear
        w.hasShadow = false
        w.isReleasedWhenClosed = false
        w.hidesOnDeactivate = false
        w.level = .floating
        w.collectionBehavior = [.canJoinAllSpaces,.fullScreenAuxiliary,.ignoresCycle]
        w.contentView = view
        let floor = screen.visibleFrame
        w.setFrameOrigin(NSPoint(x:floor.minX + max(0,floor.width-view.frame.width)*CGFloat.random(in:0.15...0.85),y:floor.minY))
        windows.append(w)
        view.start("Walk")
        w.orderFrontRegardless()
        refreshVisibility()
        remember()
    }
    func remove(_ view: PetView) {
        guard let w = view.window else { return }
        w.close()
        windows.removeAll { $0 === w }
        refreshVisibility()
        remember()
    }
}
if CommandLine.arguments.contains("--check") {
    precondition(evolutions.count == 8)
    for (pet, actions) in pets {
        for frames in actions.values {
            for p in frames {
                precondition(p.ticks > 0 && sprite(pet,p.file).isValid)
                if let prop = p.prop { precondition(sprite(pet,prop.file).isValid) }
            }
        }
    }
    print("Loaded \(pets.count) pets and \(images.count) unique sprites.")
    exit(0)
}
let controller = Controller()
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
app.delegate = controller
app.run()
