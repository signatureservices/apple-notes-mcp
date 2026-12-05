// Insert text into an exact selected Notes editor without rewriting its body.
import AppKit
import ApplicationServices

struct Paragraph: Decodable { let text: String; let level: Int }
struct Request: Decodable { let paragraphs: [Paragraph]?; let note_id: String; let expected_text: String; let text: String; let mode: String?; let old_text: String?; let html: String? }
enum Failure: Error { case message(String) }
func fail(_ s: String) throws -> Never { throw Failure.message(s) }
func attr(_ e: AXUIElement, _ key: String) -> CFTypeRef? {
    var value: CFTypeRef?
    AXUIElementCopyAttributeValue(e, key as CFString, &value)
    return value
}
func editors(_ e: AXUIElement, depth: Int = 0) -> [AXUIElement] {
    if depth > 25 { return [] }
    let role = attr(e, kAXRoleAttribute) as? String ?? ""
    if [kAXOutlineRole, kAXTableRole, kAXToolbarRole, kAXMenuBarRole, kAXMenuRole].contains(role) { return [] }
    if role == kAXTextAreaRole,
       (attr(e, kAXIdentifierAttribute) as? String ?? "").hasPrefix("Note[id=") { return [e] }
    return (attr(e, kAXChildrenAttribute) as? [AXUIElement] ?? []).flatMap { editors($0, depth: depth + 1) }
}
func normalized(_ text: String) -> String {
    text.replacingOccurrences(of: "\u{fffc}", with: "")
        .replacingOccurrences(of: "\r\n", with: "\n")
        .trimmingCharacters(in: .whitespacesAndNewlines)
}
func selected(_ id: String) throws {
    let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/osascript")
    p.arguments = ["-l", "JavaScript", "-e", "JSON.stringify(Application('Notes').selection().map(n=>n.id()))"]
    let out = Pipe(); let err = Pipe(); p.standardOutput = out; p.standardError = err
    try p.run(); p.waitUntilExit()
    let data = out.fileHandleForReading.readDataToEndOfFile()
    guard p.terminationStatus == 0, let ids = try? JSONDecoder().decode([String].self, from: data), ids == [id] else {
        try fail("CONFLICT: Notes selection changed. No insertion was attempted.")
    }
}
do {
    let request = try JSONDecoder().decode(Request.self, from: FileHandle.standardInput.readDataToEndOfFile())
    guard AXIsProcessTrusted() else { try fail("PERMISSION: Enable Accessibility for the MCP host before native editor insertion.") }
    guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.Notes").first else { try fail("Notes is not running.") }
    let root = AXUIElementCreateApplication(app.processIdentifier)
    AXUIElementSetMessagingTimeout(root, 5)
    var matches: [AXUIElement] = []
    for _ in 0..<20 {
        matches = (attr(root, kAXWindowsAttribute) as? [AXUIElement] ?? []).flatMap { editors($0) }
        if matches.count == 1, normalized(attr(matches[0], kAXValueAttribute) as? String ?? "") == normalized(request.expected_text) { break }
        Thread.sleep(forTimeInterval: 0.1)
    }
    guard matches.count == 1 else { try fail("UNSUPPORTED: Expected one Notes editor. Close additional Notes windows and retry.") }
    let editor = matches[0]
    guard let before = attr(editor, kAXValueAttribute) as? String,
        normalized(before) == normalized(request.expected_text) else { try fail("CONFLICT: Editor content differs from the note snapshot.") }
    try selected(request.note_id)
    var settable: DarwinBoolean = false
    guard AXUIElementIsAttributeSettable(editor, kAXSelectedTextAttribute as CFString, &settable) == .success, settable.boolValue else { try fail("UNSUPPORTED: Native text insertion is unavailable.") }
    let source = before as NSString
    var target = NSRange(location: source.length, length: 0)
    var addition = "\n" + request.text
    if request.mode == "replace_text" {
        guard let old = request.old_text, !old.isEmpty, !old.contains("\u{fffc}") else {
            try fail("TARGET: Supply nonempty exact text without attachment markers.")
        }
        target = source.range(of: old)
        guard target.location != NSNotFound else { try fail("TARGET: Exact text was not found.") }
        let remaining = NSRange(location: target.location + 1, length: source.length - target.location - 1)
        guard source.range(of: old, range: remaining).location == NSNotFound else {
            try fail("TARGET: Text matches more than once; supply a unique passage.")
        }
        if request.html != nil {
            // Include terminal paragraph separators, otherwise Notes retains the old list style.
            // Stop before attachments and never consume following visible text.
            let end = NSMaxRange(target)
            var cursor = end
            while cursor < source.length {
                let unit = source.character(at: cursor)
                if unit != 10 && unit != 13 && unit != 0x2028 && unit != 0x2029 { break }
                cursor += 1
            }
            if cursor == source.length || source.character(at: cursor) == 0xfffc {
                target.length += cursor - end
            }
        }
        addition = request.text
    }
    let expectedAfter = source.replacingCharacters(in: target, with: addition)
    var range = CFRange(location: target.location, length: target.length)
    guard let selection = AXValueCreate(.cfRange, &range),
        AXUIElementSetAttributeValue(editor, kAXSelectedTextRangeAttribute as CFString, selection) == .success else { try fail("Could not place the insertion point.") }
    try selected(request.note_id)
    guard attr(editor, kAXValueAttribute) as? String == before else { try fail("CONFLICT: Editor changed before insertion.") }
    if let html = request.html {
        var subheadingCommand: AXUIElement?
        if request.paragraphs?.contains(where: { $0.level == 3 }) == true {
            guard let bar = attr(root, kAXMenuBarAttribute) else { try fail("Native menu bar unavailable.") }
            let menus = attr(bar as! AXUIElement, kAXChildrenAttribute) as? [AXUIElement] ?? []
            guard let format = menus.first(where: { attr($0, kAXTitleAttribute) as? String == "Format" }),
                let menu = (attr(format, kAXChildrenAttribute) as? [AXUIElement])?.first,
                let subheading = (attr(menu, kAXChildrenAttribute) as? [AXUIElement])?.first(where: { attr($0, kAXTitleAttribute) as? String == "Subheading" }) else {
                try fail("UNSUPPORTED: Native Subheading command unavailable. No paste was attempted.")
            }
            subheadingCommand = subheading
        }
        // Preserve all clipboard representations. Do not overwrite a newer user copy.
        let board = NSPasteboard.general
        let saved = (board.pasteboardItems ?? []).map { item in
            item.types.compactMap { type -> (NSPasteboard.PasteboardType, Data)? in
                guard let data = item.data(forType: type) else { return nil }
                return (type, data)
            }
        }
        board.clearContents()
        let item = NSPasteboardItem()
        item.setString(html, forType: .html)
        item.setString(addition, forType: .string)
        board.writeObjects([item])
        let ourChange = board.changeCount
        defer {
            if board.changeCount == ourChange {
                board.clearContents()
                let restored = saved.map { values -> NSPasteboardItem in
                    let item = NSPasteboardItem()
                    for (type, data) in values { item.setData(data, forType: type) }
                    return item
                }
                board.writeObjects(restored)
            }
        }
        app.activate(options: [])
        for _ in 0..<20 {
            if app.isActive { break }
            Thread.sleep(forTimeInterval: 0.1)
        }
        AXUIElementSetAttributeValue(editor, kAXFocusedAttribute as CFString, kCFBooleanTrue)
        try selected(request.note_id)
        guard attr(editor, kAXValueAttribute) as? String == before else { try fail("CONFLICT: Editor changed before paste.") }
        var actualRange = CFRange()
        guard let value = attr(editor, kAXSelectedTextRangeAttribute),
            CFGetTypeID(value) == AXValueGetTypeID(),
            AXValueGetValue(value as! AXValue, .cfRange, &actualRange),
            actualRange.location == range.location, actualRange.length == range.length else {
            try fail("CONFLICT: Text selection changed before paste.")
        }
        guard let bar = attr(root, kAXMenuBarAttribute) else { try fail("Native menu bar unavailable.") }
        let menus = attr(bar as! AXUIElement, kAXChildrenAttribute) as? [AXUIElement] ?? []
        guard let edit = menus.first(where: { attr($0, kAXTitleAttribute) as? String == "Edit" }),
            AXUIElementPerformAction(edit, kAXPressAction as CFString) == .success,
            let menu = (attr(edit, kAXChildrenAttribute) as? [AXUIElement])?.first,
            let paste = (attr(menu, kAXChildrenAttribute) as? [AXUIElement])?.first(where: { attr($0, kAXTitleAttribute) as? String == "Paste" }),
            AXUIElementPerformAction(paste, kAXPressAction as CFString) == .success else {
            try fail("UNSUPPORTED: Native Edit > Paste is unavailable. Requires English Notes menus.")
        }
        func tokens(_ text: String) -> [String] {
            text.replacingOccurrences(of: "\u{fffc}", with: " ").components(separatedBy: .whitespacesAndNewlines).filter { !$0.isEmpty && $0 != "•" }
        }
        var after = ""
        for _ in 0..<30 {
            after = attr(editor, kAXValueAttribute) as? String ?? ""
            if after != before && tokens(after) == tokens(expectedAfter) { break }
            Thread.sleep(forTimeInterval: 0.1)
        }
        guard tokens(after) == tokens(expectedAfter),
            after.filter({ $0 == "\u{fffc}" }).count == before.filter({ $0 == "\u{fffc}" }).count else {
            try fail("VERIFY: Rich text content differs from expected result. Inspect; do not retry.")
        }
        // HTML import maps h3 to Heading. Apply Notes' actual Subheading style.
        // Walk every inserted paragraph in order, including repeated labels.
        if let paragraphs = request.paragraphs, paragraphs.contains(where: { $0.level == 3 }) {
            guard let subheading = subheadingCommand else { try fail("Native Subheading command unavailable.") }
            let pasted = after as NSString
            var cursor = target.location
            for paragraph in paragraphs {
                let found = pasted.range(of: paragraph.text, range: NSRange(location: cursor, length: pasted.length - cursor))
                guard found.location != NSNotFound else { try fail("VERIFY: Pasted paragraph not found. Inspect before retrying.") }
                cursor = NSMaxRange(found)
                if paragraph.level != 3 { continue }
                try selected(request.note_id)
                guard attr(editor, kAXValueAttribute) as? String == after else { try fail("CONFLICT: Editor changed before styling.") }
                var headingRange = CFRange(location: found.location, length: found.length)
                guard let value = AXValueCreate(.cfRange, &headingRange),
                    AXUIElementSetAttributeValue(editor, kAXSelectedTextRangeAttribute as CFString, value) == .success else {
                    try fail("Could not select the Subheading paragraph.")
                }
                try selected(request.note_id)
                var checkedRange = CFRange()
                guard let selectedRange = attr(editor, kAXSelectedTextRangeAttribute),
                    CFGetTypeID(selectedRange) == AXValueGetTypeID(),
                    AXValueGetValue(selectedRange as! AXValue, .cfRange, &checkedRange),
                    checkedRange.location == headingRange.location,
                    checkedRange.length == headingRange.length else {
                    try fail("CONFLICT: Subheading selection changed before styling.")
                }
                guard attr(editor, kAXValueAttribute) as? String == after,
                    AXUIElementPerformAction(subheading, kAXPressAction as CFString) == .success else {
                    try fail("VERIFY: Could not apply Subheading. Inspect before retrying.")
                }
            }
            guard attr(editor, kAXValueAttribute) as? String == after else { try fail("VERIFY: Text changed while styling. Inspect before retrying.") }
        }
    } else {
        guard AXUIElementSetAttributeValue(editor, kAXSelectedTextAttribute as CFString, addition as CFString) == .success else { try fail("Native insertion failed. Inspect the note before retrying.") }
        let after = attr(editor, kAXValueAttribute) as? String ?? ""
        guard after == expectedAfter else { try fail("VERIFY: Editor did not match the expected insertion. Do not retry automatically.") }
    }
    print("{\"inserted\":true}")
} catch {
    FileHandle.standardError.write(Data("\(error)\n".utf8))
    exit(1)
}
