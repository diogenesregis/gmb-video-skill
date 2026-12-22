// rostos numa pasta de JPGs pelo Vision do Mac (sem baixar modelo): imprime "arquivo x y largura" normalizados (origem no alto)
import Vision
import AppKit
let dir = CommandLine.arguments[1]
let files = (try? FileManager.default.contentsOfDirectory(atPath: dir).filter { $0.hasSuffix(".jpg") }.sorted()) ?? []
for f in files {
    let url = URL(fileURLWithPath: dir).appendingPathComponent(f)
    guard let img = NSImage(contentsOf: url), let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("\(f) nan nan nan"); continue }
    let req = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
    var best: CGRect? = nil
    for r in req.results ?? [] { let b = r.boundingBox; if best == nil || b.width * b.height > best!.width * best!.height { best = b } }
    if let b = best { print("\(f) \(b.midX) \(1 - b.midY) \(b.width)") } else { print("\(f) nan nan nan") }
}
