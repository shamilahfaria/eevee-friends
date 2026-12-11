import AppKit

typealias Catalog = [String: [String: [Pose]]]

struct LocalPack {
    let root: URL
    let pets: Catalog

    init(_ folder: URL) throws {
        root = folder.appendingPathComponent("img")
        var catalog = Catalog()
        let required: Set<String> = ["Stand", "Walk", "Run", "Sit"]
        let supported = required.union(["EvolvedAction"])
        for dir in try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil) {
            let name = dir.lastPathComponent
            guard ["Eevee","Espeon","Sylveon","Umbreon"].contains(String(name.prefix { $0 != "_" })), name != "Eevee_Egg" else { continue }
            let xml = try XMLDocument(contentsOf: dir.appendingPathComponent("conf/actions.xml"), options: [.nodeLoadExternalEntitiesNever])
            var actions = [String:[Pose]]()
            for case let action as XMLElement in try xml.nodes(forXPath: "//*[local-name()='Action']") {
                guard let key = action.attribute(forName:"Name")?.stringValue, supported.contains(key) else { continue }
                var frames = [Pose]()
                for case let row as XMLElement in try action.nodes(forXPath:"./*[local-name()='Animation'][1]/*[local-name()='Pose']") {
                    func attr(_ key: String) -> String { row.attribute(forName:key)?.stringValue ?? "" }
                    let file = String(attr("Image").drop(while: { $0 == "/" }))
                    let coords = attr("ImageAnchor").split(separator:",").compactMap { Int($0) }
                    guard file.hasSuffix(".png"), !file.contains("/"), coords.count == 2,
                          let ticks = Int(attr("Duration")), ticks > 0,
                          let velocity = Int(attr("Velocity").components(separatedBy:",")[0]), (-1000...1000).contains(velocity),
                          FileManager.default.fileExists(atPath: dir.appendingPathComponent(file).path) else { throw CocoaError(.fileReadCorruptFile) }
                    frames.append(Pose(prop:nil,file:file,x:coords[0],y:coords[1],ticks:ticks,speed:abs(velocity)))
                }
                if !frames.isEmpty { actions[key] = frames }
            }
            if required.isSubset(of: actions.keys) { catalog[name] = actions }
        }
        guard catalog["Eevee_Female"] != nil else { throw CocoaError(.fileReadCorruptFile) }
        pets = catalog
    }
}

func loadArtwork() -> (URL, Catalog) {
    let bundled = Bundle.main.resourceURL!
    if let i = CommandLine.arguments.firstIndex(of:"--pack"), i+1 < CommandLine.arguments.count {
        guard let pack = try? LocalPack(URL(fileURLWithPath: CommandLine.arguments[i+1])) else { exit(1) }
        return (pack.root,pack.pets)
    }
    let defaults = UserDefaults.standard
    let publicPlayer = Bundle.main.bundleIdentifier == "local.eeveefriends.player"
    if publicPlayer, let url = defaults.url(forKey:"originalPack"), let pack = try? LocalPack(url) { return (pack.root,pack.pets) }
    if let data = try? Data(contentsOf: bundled.appendingPathComponent("Pets.plist")),
       let pets = try? PropertyListDecoder().decode(Catalog.self, from:data) { return (bundled,pets) }
    guard let selected = pickOriginalPack() else { exit(0) }
    return selected
}

func pickOriginalPack() -> (URL, Catalog)? {
    NSApplication.shared.setActivationPolicy(.accessory)
    NSApplication.shared.activate(ignoringOtherApps:true)
    let picker = NSOpenPanel()
    picker.title = "Choose your Eevee Shimeji pack"
    picker.message = "Select the extracted Evolvable Eevee Shimeji folder containing img. Keep this folder on your Mac."
    picker.canChooseDirectories = true
    picker.canChooseFiles = false
    while picker.runModal() == .OK, let url = picker.url {
        if let pack = try? LocalPack(url) {
            UserDefaults.standard.set(url,forKey:"originalPack")
            return (pack.root,pack.pets)
        }
        let alert = NSAlert()
        alert.messageText = "This folder couldn’t be opened as an Eevee pack."
        alert.informativeText = "Extract the artist’s ZIP and choose the folder that contains img."
        alert.runModal()
    }
    return nil
}
