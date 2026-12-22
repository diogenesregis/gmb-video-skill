// Mascara de pessoa (Vision, accurate) quadro a quadro: le o video com AVAssetReader e escreve
// cada mascara 8-bit (1080x1920, cinza) crua no stdout, para o ffmpeg empacotar sem perda.
import Foundation
import AVFoundation
import Vision
import CoreImage

let url = URL(fileURLWithPath: CommandLine.arguments[1])
let asset = AVURLAsset(url: url)
let sem = DispatchSemaphore(value: 0)
var trilha: AVAssetTrack!
Task { trilha = try! await asset.loadTracks(withMediaType: .video).first!; sem.signal() }
sem.wait()
let leitor = try! AVAssetReader(asset: asset)
let saida = AVAssetReaderTrackOutput(track: trilha, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
saida.alwaysCopiesSampleData = false
leitor.add(saida)
leitor.startReading()
let ctx = CIContext(options: [.workingColorSpace: NSNull()])
let W = 1080, H = 1920
var buf = [UInt8](repeating: 0, count: W * H)
let out = FileHandle.standardOutput
var n = 0
let req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .accurate
req.outputPixelFormat = kCVPixelFormatType_OneComponent8
while let amostra = saida.copyNextSampleBuffer() {
    guard let px = CMSampleBufferGetImageBuffer(amostra) else { continue }
    let h = VNImageRequestHandler(cvPixelBuffer: px, options: [:])
    try! h.perform([req])
    let m = req.results!.first!.pixelBuffer
    let im = CIImage(cvPixelBuffer: m)
    let esc = im.transformed(by: CGAffineTransform(scaleX: CGFloat(W) / im.extent.width, y: CGFloat(H) / im.extent.height))
    ctx.render(esc, toBitmap: &buf, rowBytes: W, bounds: CGRect(x: 0, y: 0, width: W, height: H), format: .L8, colorSpace: nil)
    out.write(Data(buf))
    n += 1
    if n % 100 == 0 { FileHandle.standardError.write("\(n)\n".data(using: .utf8)!) }
}
FileHandle.standardError.write("total \(n)\n".data(using: .utf8)!)
