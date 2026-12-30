import Cocoa
import CoreGraphics
import Foundation
import ImageIO
import Vision

func requireChrome() {
  guard NSWorkspace.shared.frontmostApplication?.bundleIdentifier == "com.google.Chrome" else { exit(20) }
}

func postKey(_ key: CGKeyCode, _ flags: CGEventFlags) {
  requireChrome()
  let src = CGEventSource(stateID: .hidSystemState)
  let down = CGEvent(keyboardEventSource: src, virtualKey: key, keyDown: true)
  down?.flags = flags
  down?.post(tap: .cghidEventTap)
  usleep(60000)
  let up = CGEvent(keyboardEventSource: src, virtualKey: key, keyDown: false)
  up?.flags = flags
  up?.post(tap: .cghidEventTap)
}

func pasteNow(_ flags: CGEventFlags = .maskCommand) {
  postKey(9, flags) // v
}

func setPNG(_ path: String) -> Bool {
  guard let data = try? Data(contentsOf: URL(fileURLWithPath: path)) else { return false }
  let pb = NSPasteboard.general
  pb.clearContents()
  return pb.setData(data, forType: .png)
}

func setText(_ s: String) {
  let pb = NSPasteboard.general
  pb.clearContents()
  pb.setString(s, forType: .string)
}

struct RGBA { let w: Int; let h: Int; let px: [UInt8] }

func loadCG(_ path: String) -> CGImage? {
  guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil) else { return nil }
  return CGImageSourceCreateImageAtIndex(src, 0, nil)
}

func loadRGBA(_ path: String) -> RGBA? {
  guard let cg = loadCG(path) else { return nil }
  let w = cg.width, h = cg.height
  var buf = [UInt8](repeating: 0, count: w * h * 4)
  let ok: Bool = buf.withUnsafeMutableBytes { raw in
    guard let ctx = CGContext(data: raw.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return false }
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
    return true
  }
  return ok ? RGBA(w: w, h: h, px: buf) : nil
}

func ocrJSON(_ path: String) -> String {
  guard let cg = loadCG(path) else { return "[]" }
  let req = VNRecognizeTextRequest()
  req.recognitionLevel = .accurate
  req.recognitionLanguages = ["zh-Hans", "en-US"]
  req.usesLanguageCorrection = false
  let handler = VNImageRequestHandler(cgImage: cg, options: [:])
  do { try handler.perform([req]) } catch { return "[]" }
  let W = Double(cg.width), H = Double(cg.height)
  var out: [[String: Any]] = []
  for o in req.results ?? [] {
    guard let top = o.topCandidates(1).first else { continue }
    let b = o.boundingBox  // normalised, bottom-left origin
    out.append(["t": top.string, "c": Double(top.confidence),
                "x": Int(b.minX * W), "y": Int((1 - b.maxY) * H), "w": Int(b.width * W), "h": Int(b.height * H)])
  }
  let data = (try? JSONSerialization.data(withJSONObject: out, options: [])) ?? Data("[]".utf8)
  return String(data: data, encoding: .utf8) ?? "[]"
}

let a = CommandLine.arguments
let cmd = a.count > 1 ? a[1] : ""
switch cmd {
case "click":
  requireChrome()
  let x = Double(a[2])!, y = Double(a[3])!
  let p = CGPoint(x: x, y: y)
  let src = CGEventSource(stateID: .hidSystemState)
  CGEvent(mouseEventSource: src, mouseType: .mouseMoved, mouseCursorPosition: p, mouseButton: .left)?.post(tap: .cghidEventTap)
  usleep(60000)
  requireChrome()
  CGEvent(mouseEventSource: src, mouseType: .leftMouseDown, mouseCursorPosition: p, mouseButton: .left)?.post(tap: .cghidEventTap)
  usleep(90000)
  CGEvent(mouseEventSource: src, mouseType: .leftMouseUp, mouseCursorPosition: p, mouseButton: .left)?.post(tap: .cghidEventTap)
  print("clicked")
case "clip":
  requireChrome()
  let ok = setPNG(a[2])
  usleep(200000)
  print(ok ? "clipped" : "clipfail")
case "pastekey":
  // clip already set: press cmd+V
  usleep(150000)
  pasteNow()
  print("pasted")
case "pastetext":
  requireChrome()
  setText(a[2])
  usleep(250000)
  pasteNow()
  print("pastedtext")
case "key":
  // key <virt> <cmd|shift|...>
  var flags: CGEventFlags = []
  if a.count > 3 {
    for m in a[3].split(separator: ",") {
      switch m { case "cmd": flags.insert(.maskCommand); case "shift": flags.insert(.maskShift); case "alt": flags.insert(.maskAlternate); case "ctrl": flags.insert(.maskControl); default: break }
    }
  }
  if let code = UInt16(a[2]) { postKey(CGKeyCode(code), flags); print("key") } else { print("badkey") }
case "activate":
  if let app = NSRunningApplication.runningApplications(withBundleIdentifier: a[2]).first {
    app.activate(options: [.activateAllWindows, .activateIgnoringOtherApps])
    print("activated")
  } else { print("noapp") }
case "frontapp":
  let front = NSWorkspace.shared.frontmostApplication
  print(front?.bundleIdentifier == "com.google.Chrome" ? "Google Chrome" : (front?.bundleIdentifier ?? "none"))
case "winbounds":
  let owner = a.count > 2 ? a[2] : "Google Chrome"
  let opts = CGWindowListOption(arrayLiteral: .optionOnScreenOnly, .excludeDesktopElements)
  if let infos = CGWindowListCopyWindowInfo(opts, kCGNullWindowID) as? [[String: Any]] {
    var best: CGRect? = nil
    for i in infos {
      guard (i[kCGWindowOwnerName as String] as? String) == owner else { continue }
      guard (i[kCGWindowLayer as String] as? Int) == 0 else { continue }
      guard let bl = i[kCGWindowBounds as String] as? [String: Any] else { continue }
      let r = CGRect(x: bl["X"] as? Double ?? 0, y: bl["Y"] as? Double ?? 0, width: bl["Width"] as? Double ?? 0, height: bl["Height"] as? Double ?? 0)
      if r.width > 1000 && r.height > 500 { best = r }
      break  // use the front window, even when a larger one sits behind it
    }
    if let b = best { print("\(Int(b.origin.x)) \(Int(b.origin.y)) \(Int(b.width)) \(Int(b.height))") } else { print("none") }
  } else { print("none") }
case "ocr":
  // ocr <png> -> JSON [{t, x, y, w, h, c}] in image pixels, top-left origin
  print(ocrJSON(a[2]))
case "px":
  // px <png> x y -> "r g b" (image pixels)
  if let img = loadRGBA(a[2]) {
    let x = min(max(Int(Double(a[3])!), 0), img.w - 1), y = min(max(Int(Double(a[4])!), 0), img.h - 1)
    let i = (y * img.w + x) * 4
    print("\(img.px[i]) \(img.px[i+1]) \(img.px[i+2])")
  } else { print("none") }
case "stats":
  // stats <png> x y w h -> "white=F lit=F" ; lit = share of pixels whose brightest channel > 70
  if let img = loadRGBA(a[2]) {
    let x0 = max(0, Int(Double(a[3])!)), y0 = max(0, Int(Double(a[4])!))
    let x1 = min(img.w, x0 + Int(Double(a[5])!)), y1 = min(img.h, y0 + Int(Double(a[6])!))
    var n = 0, white = 0, lit = 0
    if x1 > x0 && y1 > y0 {
      var y = y0
      while y < y1 {
        var x = x0
        while x < x1 {
          let i = (y * img.w + x) * 4
          let r = Int(img.px[i]), g = Int(img.px[i+1]), b = Int(img.px[i+2])
          n += 1
          if r > 195 && g > 195 && b > 195 { white += 1 }
          if max(r, max(g, b)) > 70 { lit += 1 }
          x += 2
        }
        y += 2
      }
    }
    let d = Double(max(n, 1))
    print(String(format: "white=%.4f lit=%.4f", Double(white) / d, Double(lit) / d))
  } else { print("none") }
case "idle":
  // seconds since the last keyboard/mouse input
  let t = CGEventSource.secondsSinceLastEventType(.combinedSessionState, eventType: CGEventType(rawValue: ~0)!)
  print(String(format: "%.0f", t))
default:
  print("usage: click x y | clip png | pastekey | pastetext TEXT | key vk modifiers | activate bundleid | frontapp | winbounds owner | ocr png | px png x y | stats png x y w h | idle")
}
