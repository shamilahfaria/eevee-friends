import AppKit

struct Prop: Decodable {
    let file: String
    let x, y: Int
}

struct Pose: Decodable {
    let prop: Prop?
    let file: String
    let x, y, ticks, speed: Int
}
var (resource, shimejiPets) = loadArtwork()
let slackPets = (try? PropertyListDecoder().decode([String:[String:[Pose]]].self,
    from: Data(contentsOf: resource.appendingPathComponent("Slack.plist")))) ?? shimejiPets
let hasPixelArt = FileManager.default.fileExists(atPath: resource.appendingPathComponent("Slack.plist").path)
var useSlackmojiSprites = hasPixelArt && UserDefaults.standard.bool(forKey: "useSlackmojiSprites")
var pets = useSlackmojiSprites ? slackPets : shimejiPets
// Align neutral paw-to-ear heights in points. Keep the same scale through every pose.
let displayScale: [String:CGFloat] = ["Eevee":112.0/100, "Vaporeon":120.0/136,
    "Jolteon":119.0/111, "Flareon":119.0/114, "Espeon":120.0/117,
    "Umbreon":119.0/112, "Leafeon":121.0/123, "Glaceon":122.0/112, "Sylveon":121.0/123]
let playNames = ["Eevee":"Wave hello", "Sylveon":"Ribbon twirl", "Espeon":"Float a berry", "Umbreon":"Glow your rings", "Jolteon":"Thunderbolt", "Flareon":"Puff a flame", "Vaporeon":"Play with a bubble", "Glaceon":"Blow a snow crystal", "Leafeon":"Blow a leaf"]
var evolutions: [String] { pets.keys.filter { !$0.contains("_") }.sorted() }
var images = [String:NSImage]()
func sprite(_ pet: String, _ file: String) -> NSImage {
    let key = pet + "/" + file
    if let image = images[key] { return image }
    let image = NSImage(contentsOf: resource.appendingPathComponent(key))!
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
    init(_ pet: String) {
        self.pet = pet
        super.init(frame: NSRect(x: 0,y: 0,width: 240,height: 160))
    }
    required init?(coder: NSCoder) { fatalError() }
    override func draw(_ rect: NSRect) {
        NSColor.clear.setFill()
        rect.fill(using: .copy)
        let p = poses[frameIndex], image = sprite(pet,p.file)
        NSGraphicsContext.saveGraphicsState()
        let transform = NSAffineTransform()
        transform.translateX(by: bounds.midX, yBy: 0)
        let species = String(pet.prefix { $0 != "_" })
        let scale = useSlackmojiSprites ? 1 : (displayScale[species] ?? 1)
        transform.scaleX(by: direction > 0 ? -scale : scale, yBy: scale)
        transform.concat()
        NSGraphicsContext.current?.imageInterpolation = useSlackmojiSprites ? .none : .high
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
        origin.x += direction * CGFloat(p.speed)
        let left = bounds.minX - 55, right = bounds.maxX - w.frame.width + 55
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
            let title = playNames[species] ?? "Play"
            m.addItem(withTitle:title, action:#selector(play), keyEquivalent:"").target = self
            m.addItem(.separator())
        }
        for (title, action) in [("Stretch","Stretch"), ("Go for a run","Run"), ("Sit and rest","Sit")] where pets[pet]?[action] != nil {
            let choice = m.addItem(withTitle:title, action:#selector(performAction(_:)),keyEquivalent:"")
            choice.representedObject = action
            choice.target = self
        }
        let item = m.addItem(withTitle:"Dismiss " + label(pet), action:#selector(dismissPet),keyEquivalent:"")
        item.target = self
        return m
    }
    @objc func evolve(_ sender: NSMenuItem) {
        pet = sender.representedObject as! String
        start(pets[pet]!["EvolvedAction"] == nil ? "Stand" : "EvolvedAction")
    }
    @objc func play() { start("Play") }
    @objc func performAction(_ sender: NSMenuItem) {
        if let next = sender.representedObject as? String { start(next) }
    }
    @objc func dismissPet() { controller.remove(self) }
}
final class Controller: NSObject, NSApplicationDelegate {
    var windows = [NSPanel]()
    var status: NSStatusItem!
    var timer: Timer?
    func applicationDidFinishLaunching(_ notification: Notification) {
        status = NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        status.button?.title = "🐾"
        status.button?.toolTip = "Eevee Friends"
        let menu = NSMenu()
        if Bundle.main.bundleIdentifier == "local.eeveefriends.player" {
            menu.addItem(withTitle:"Choose Shimeji pack…",action:#selector(choosePack),keyEquivalent:"").target = self
        }
        menu.addItem(withTitle:"Add all available Eeveelutions", action:#selector(addFamily), keyEquivalent:"").target = self
        menu.addItem(.separator())
        let style = menu.addItem(withTitle:"Use Slackmoji sprites", action:#selector(toggleStyle(_:)), keyEquivalent:"")
        style.isHidden = !hasPixelArt
        style.target = self
        style.state = UserDefaults.standard.bool(forKey:"useSlackmojiSprites") ? .on : .off
        menu.addItem(.separator())
        for key in pets.keys.sorted() {
            let item = menu.addItem(withTitle:"Add " + label(key),action:#selector(addPet(_:)),keyEquivalent:"")
            item.target = self
            item.representedObject = key
        }
        menu.addItem(.separator())
        menu.addItem(withTitle:"Quit Eevee Friends",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        status.menu = menu
        spawn("Eevee_Female")
        if CommandLine.arguments.contains("--family") { addFamily() }
        timer = Timer.scheduledTimer(withTimeInterval:0.04,repeats:true) { [weak self] _ in
            self?.windows.forEach { ($0.contentView as? PetView)?.step() }
        }
    }
    @objc func choosePack() {
        guard let selected = pickOriginalPack() else { return }
        windows.forEach { $0.close() }
        windows.removeAll()
        images.removeAll()
        resource = selected.0
        shimejiPets = selected.1
        pets = selected.1
        timer?.invalidate()
        if let item = status { NSStatusBar.system.removeStatusItem(item) }
        applicationDidFinishLaunching(Notification(name:NSApplication.didFinishLaunchingNotification))
    }
    @objc func toggleStyle(_ item: NSMenuItem) {
        let useSlackmoji = item.state == .off
        useSlackmojiSprites = useSlackmoji
        pets = useSlackmoji ? slackPets : shimejiPets
        item.state = useSlackmoji ? .on : .off
        UserDefaults.standard.set(useSlackmoji, forKey:"useSlackmojiSprites")
        windows.forEach { ($0.contentView as? PetView)?.start("Walk") }
    }
    @objc func addFamily() { evolutions.forEach { spawn($0) } }
    @objc func addPet(_ sender: NSMenuItem) { spawn(sender.representedObject as! String) }
    func spawn(_ pet: String) {
        guard let screen = NSScreen.screens.first(where: { $0.frame.contains(NSEvent.mouseLocation) }) ?? NSScreen.main else { return }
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
    }
    func remove(_ view: PetView) {
        guard let w = view.window else { return }
        w.close()
        windows.removeAll { $0 === w }
    }
}
if CommandLine.arguments.contains("--check") {
    precondition(!pets.isEmpty && Set(shimejiPets.keys) == Set(slackPets.keys))
    for (pet, actions) in Array(slackPets) + Array(shimejiPets) {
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
