// 動画を一定の間隔で静止画にして、一覧画像(1枚に20コマ)を作る
// 使い方: swift frames.swift <動画> <出力フォルダ(絶対パス)> [間隔秒=1] [開始秒=0] [終了秒=最後]
import AVFoundation
import AppKit

let a = CommandLine.arguments
guard a.count >= 3 else { print("使い方: swift frames.swift 動画 出力フォルダ [間隔] [開始] [終了]"); exit(1) }
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let duration = CMTimeGetSeconds(asset.duration)
let step = a.count > 3 ? Double(a[3])! : 1.0
let start = a.count > 4 ? Double(a[4])! : 0.0
let end = a.count > 5 ? min(Double(a[5])!, duration) : duration

let g = AVAssetImageGenerator(asset: asset)
g.appliesPreferredTrackTransform = true
g.requestedTimeToleranceBefore = .zero
g.requestedTimeToleranceAfter = .zero
g.maximumSize = CGSize(width: 270, height: 480)

let times = Array(stride(from: start, to: end, by: step))
let cols = 5, W = 270, H = 480
print(String(format: "長さ %.2f秒 / %dコマ", duration, times.count))

for (sheet, from) in stride(from: 0, to: times.count, by: 20).enumerated() {
    let part = Array(times[from..<min(from + 20, times.count)])
    let rows = (part.count + cols - 1) / cols
    let img = NSImage(size: NSSize(width: W * cols, height: H * rows))
    img.lockFocus()
    NSColor.black.setFill()
    NSRect(x: 0, y: 0, width: W * cols, height: H * rows).fill()
    for (i, t) in part.enumerated() {
        guard let cg = try? g.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { continue }
        let x = (i % cols) * W, y = (rows - 1 - i / cols) * H
        NSImage(cgImage: cg, size: NSSize(width: W, height: H)).draw(in: NSRect(x: x, y: y, width: W, height: H))
        (String(format: "%.1f", t) as NSString).draw(at: NSPoint(x: x + 4, y: y + 4),
            withAttributes: [.foregroundColor: NSColor.yellow, .font: NSFont.boldSystemFont(ofSize: 18)])
    }
    img.unlockFocus()
    let rep = NSBitmapImageRep(data: img.tiffRepresentation!)!
    let out = "\(a[2])/sheet\(sheet).jpg"
    try! rep.representation(using: .jpeg, properties: [.compressionFactor: 0.8])!.write(to: URL(fileURLWithPath: out))
    print(out)
}
