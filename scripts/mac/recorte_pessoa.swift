// mascara da pessoa num quadro (Vision do Mac, qualidade alta): uso: recorte_pessoa entrada.png saida_mascara.png
import Foundation
import Vision
import CoreImage
import AppKit
let a = CommandLine.arguments
let ci = CIImage(contentsOf: URL(fileURLWithPath: a[1]))!
let h = VNImageRequestHandler(ciImage: ci, options: [:])
let p = VNGeneratePersonSegmentationRequest()
p.qualityLevel = .accurate
p.outputPixelFormat = kCVPixelFormatType_OneComponent8
try! h.perform([p])
let m = CIImage(cvPixelBuffer: p.results!.first!.pixelBuffer)
let esc = m.transformed(by: CGAffineTransform(scaleX: ci.extent.width / m.extent.width, y: ci.extent.height / m.extent.height))
let ctx = CIContext()
let cg = ctx.createCGImage(esc, from: ci.extent)!
try! NSBitmapImageRep(cgImage: cg).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2]))
