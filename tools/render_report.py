"""Render the report locally with Chromium, then rasterize every PDF page for QA.

Run: python -m tools.render_report
Requires pypdfium2 installed in out/pdf-deps (not the global Python environment).
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
sys.path.insert(0, str(OUT / "pdf-deps"))

from markdown_it import MarkdownIt
from pypdf import PdfReader


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-size", type=float, default=9.5)
    args = parser.parse_args()
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    source = (ROOT / "REPORT.md").read_text(encoding="utf-8")
    for dash in ("\u2011", "\u2013", "\u2014"):
        source = source.replace(dash, "-")
    body = md.render(source)
    css = f"""
    @page {{ size: A4; margin: 12mm 14mm 13mm; @bottom-right {{ content: counter(page) ' / ' counter(pages); font: 8pt Arial; }} }}
    body {{ font: {args.font_size}pt/1.25 Arial, sans-serif; color: #17212b; margin: 0; }}
    h1 {{ font-size: 16pt; margin: 0 0 6pt; }}
    h2 {{ font-size: 11pt; margin: 10pt 0 4pt; break-after: avoid; }}
    p {{ margin: 4pt 0; orphans: 3; widows: 3; }}
    table {{ border-collapse: collapse; width: 100%; margin: 5pt 0; font-size: 8.3pt; line-height: 1.2; break-inside: avoid; }}
    th, td {{ border: 0.5pt solid #cbd5df; padding: 3pt 4pt; vertical-align: top; overflow-wrap: anywhere; }}
    th {{ background: #eaf0f5; text-align: left; }}
    tr {{ break-inside: avoid; }} thead {{ display: table-header-group; }}
    table:has(thead th:nth-child(3):last-child) {{ table-layout: fixed; }}
    table:has(thead th:nth-child(3):last-child) :is(th,td):first-child {{ width: 15%; }}
    table:has(thead th:nth-child(3):last-child) :is(th,td):last-child {{ width: 8%; white-space: nowrap; overflow-wrap: normal; }}
    blockquote {{ margin: 5pt 0; padding: 3pt 8pt; border-left: 2pt solid #64748b; background: #f5f7f9; font-size: 8.5pt; }}
    a {{ color: #174d72; text-decoration: none; }}
    """
    html_path = OUT / "REPORT.html"
    pdf_path = OUT / "REPORT.pdf"
    remote = subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8").stdout.strip()
    parsed = urlsplit(remote)
    path = parsed.path.removesuffix(".git").strip("/")
    base = f"https://github.com/{path}/blob/main/" if parsed.hostname == "github.com" else ROOT.as_uri() + "/"
    html_path.write_text("<!doctype html><html lang='vi'><meta charset='utf-8'>"
                         "<base href='" + html.escape(base, quote=True) + "'>"
                         "<title>Lab Day 17 - Tran Xuan Truong</title><style>" + css + "</style><body>" + body + "</body></html>",
                         encoding="utf-8")
    candidates = [Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                  Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")]
    browser = next((p for p in candidates if p.exists()), None)
    if browser is None:
        raise SystemExit("Chromium browser unavailable")
    command = [str(browser), "--headless=new", "--disable-gpu", "--disable-background-networking",
               "--no-first-run", "--no-pdf-header-footer", f"--user-data-dir={OUT / 'report-browser-profile'}",
               f"--print-to-pdf={pdf_path}", html_path.as_uri()]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if result.returncode or not pdf_path.exists():
        raise SystemExit("Local PDF printing failed")
    reader = PdfReader(pdf_path)
    print(f"PDF pages: {len(reader.pages)} (require <= 4)")
    sys.path.insert(0, str(OUT / "pdf-deps"))
    import pypdfium2 as pdfium
    document = pdfium.PdfDocument(str(pdf_path))
    images = OUT / "pdf-qa"
    images.mkdir(exist_ok=True)
    for i in range(len(document)):
        page = document[i]
        bitmap = page.render(scale=1.5)
        bitmap.to_pil().save(images / f"page-{i+1:02d}.png")
        bitmap.close()
        page.close()
    document.close()
    if len(reader.pages) > 4:
        raise SystemExit("Report exceeds four pages; shorten it before delivery")
    (OUT / "report_render_manifest.json").write_text(json.dumps({
        "report_sha256": hashlib.sha256((ROOT / "REPORT.md").read_bytes()).hexdigest(),
        "pdf_sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
        "pages": len(reader.pages), "font_size_pt": args.font_size,
        "renderer": "Chromium print + PDFium rasterization"}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
