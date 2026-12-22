#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Rebuild generated assets: inline QR SVGs, the 3D preview data and both PDFs.

Run from anywhere:  python tools/build.py
Requires segno and a Chromium-family browser (Chrome or Edge) for printing.
All paths are resolved relative to the repository root.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import segno

ROOT = Path(__file__).resolve().parent.parent
URL = "https://exophile.github.io/mike/"
PDFS = ["Michael-Van-Camp-Executive-Hook-OnePager", "Michael-Van-Camp-Resume-2026"]
QR_PAGES = ["Michael-Van-Camp-Executive-Hook-OnePager.html", "index.html"]


def qr_svg(url):
    """Vector QR as one <path>, 4-module quiet zone, no external references."""
    matrix = segno.make(url, error="m", micro=False).matrix
    n, q = len(matrix), 4
    d = "".join(f"M{c + q} {r + q}h1v1h-1z" for r in range(n) for c in range(n) if matrix[r][c])
    size = n + 2 * q
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
            f'shape-rendering="crispEdges" role="img" aria-label="QR code for {url}">'
            f'<rect width="{size}" height="{size}" fill="#FFFFFF"/>'
            f'<path fill="#000000" d="{d}"/></svg>')


def replace_block(text, start, end, payload):
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        raise SystemExit(f"marker {start} not found")
    return pattern.sub(lambda _: start + payload + end, text)


def find_browser():
    names = ["chrome", "google-chrome", "chromium", "chromium-browser", "msedge"]
    for name in names:
        hit = shutil.which(name)
        if hit:
            return hit
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if not base:
            continue
        for rel in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            cand = Path(base) / rel
            if cand.exists():
                return str(cand)
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if mac.exists():
        return str(mac)
    raise SystemExit("No Chrome or Edge found for PDF printing")


def main():
    svg = qr_svg(URL)
    for name in QR_PAGES:
        page = ROOT / name
        if page.exists():
            page.write_text(replace_block(page.read_text(encoding="utf-8"),
                                          "<!--QR-START-->", "<!--QR-END-->", svg),
                            encoding="utf-8", newline="\n")
    index = ROOT / "index.html"
    data = ROOT / "token" / "preview-data.json"
    if index.exists() and data.exists():
        index.write_text(replace_block(index.read_text(encoding="utf-8"),
                                       "/*TOKEN-START*/", "/*TOKEN-END*/",
                                       data.read_text(encoding="utf-8")),
                         encoding="utf-8", newline="\n")

    browser = find_browser()
    for stem in PDFS:
        src, dst = ROOT / f"{stem}.html", ROOT / f"{stem}.pdf"
        with tempfile.TemporaryDirectory() as profile:
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                            f"--user-data-dir={profile}", f"--print-to-pdf={dst}", src.as_uri()],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("printed", dst.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
