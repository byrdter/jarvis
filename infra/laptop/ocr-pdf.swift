// ocr-pdf.swift: read an image-only PDF with macOS text recognition. Build: swiftc -O ocr-pdf.swift -o ocr-pdf; run: ./ocr-pdf file.pdf > file.txt
import Foundation
import PDFKit
import Vision
let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
var pages = [String](repeating: "", count: doc.pageCount)
DispatchQueue.concurrentPerform(iterations: doc.pageCount) { i in
  autoreleasepool {
    let d = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
    let p = d.page(at: i)!; let b = p.bounds(for: .mediaBox); let s: CGFloat = 2.5
    let c = CGContext(data: nil, width: Int(b.width*s), height: Int(b.height*s), bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
    c.setFillColor(.white); c.fill(CGRect(x:0,y:0,width:b.width*s,height:b.height*s)); c.scaleBy(x:s,y:s); p.draw(with: .mediaBox, to: c)
    let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.usesLanguageCorrection = true
    try? VNImageRequestHandler(cgImage: c.makeImage()!).perform([r])
    let t = (r.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: "\n")
    pages[i] = "\n\n[page \(i+1)]\n" + t
  }
}
print(pages.joined())
