// so no Mac: devolve arquivos do OneDrive/iCloud pra nuvem (libera o disco, nao apaga). uso: evict arquivo [arquivo...]
import Foundation
for p in CommandLine.arguments.dropFirst() {
    do { try FileManager.default.evictUbiquitousItem(at: URL(fileURLWithPath: p)); print("ok \(p)") }
    catch { FileHandle.standardError.write("erro \(p): \(error)\n".data(using: .utf8)!) }
}
