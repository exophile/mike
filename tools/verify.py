#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Repository gate: voice, privacy, PDF page counts, QR decodes, vCard, 3MF.

Run from anywhere:  python tools/verify.py      (exit code 0 = all pass)
"""
import codecs
import re
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pymupdf
import pypdf

ROOT = Path(__file__).resolve().parent.parent
URL = "https://exophile.github.io/mike/"
TEXT_EXT = {".html", ".md", ".py", ".ps1", ".vcf", ".txt", ".json", ".xml", ".model", ""}
SKIP_DIRS = {".git", "__pycache__", ".claude"}

# The word list is stored ROT13 so this file passes its own scan.
BANNED = codecs.decode(
    "qryir gncrfgel grfgnzrag cvibgny frnzyrff tnzr-punatre cnenqvtz flaretl "
    "rpbflfgrz wbhearl hacnpx ynaqfpncr pnqrapr npgvbanoyr ubyvfgvp hgvyvmr "
    "snpvyvgngr rafher rafhevat shegurezber zberbire nqqvgvbanyyl", "rot13").split()
BANNED += [codecs.decode(p, "rot13") for p in ("qrrc qvir", "va pbapyhfvba")]
APOS = "['\u2019]"
PAIRS = [("I", "m"), ("I", "ll"), ("I", "ve"), ("it", "s"), ("that", "s"), ("we", "re"),
         ("we", "ll"), ("we", "ve"), ("you", "re"), ("they", "re"), ("let", "s")]
CONTRACTIONS = re.compile(r"\b(?:" + "|".join(a + APOS + b for a, b in PAIRS) + r")\b", re.I)
BANNED_RE = re.compile(r"\b(?:" + "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in BANNED) + r")\b", re.I)
EM_DASH = "\u2014"

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\d.])(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?![\d.])")
SEP = "/"
BS = "\\\\"
OS_PATHS = re.compile("|".join([
    "[A-Za-z]:" + BS + r"[A-Za-z][\w .-]{2,}" + BS, "file:" + SEP * 2, SEP + "Users" + SEP,
    SEP + "home" + SEP, "App" + "Data", BS + "Users" + BS]))

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail else ""))


def repo_files():
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            yield p


def pdf_text(path):
    reader = pypdf.PdfReader(str(path))
    meta = " ".join(str(v) for v in (reader.metadata or {}).values())
    return meta + "\n" + "\n".join(page.extract_text() or "" for page in reader.pages)


def corpus():
    """(label, text) for every text file plus text extracted from binaries."""
    for p in repo_files():
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix.lower() in TEXT_EXT:
            yield rel, p.read_text(encoding="utf-8", errors="replace")
        elif p.suffix.lower() == ".pdf":
            yield rel + " (text+metadata)", pdf_text(p)
            yield rel + " (raw bytes)", p.read_bytes().decode("latin-1")
        elif p.suffix.lower() == ".3mf":
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    yield f"{rel}!{n}", z.read(n).decode("utf-8", errors="replace")
        elif p.suffix.lower() == ".stl":
            yield rel + " (header)", p.read_bytes()[:80].decode("latin-1")


def decode(img):
    det = cv2.QRCodeDetector()
    for k in (1, 2, 3):
        scaled = img if k == 1 else cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
        text, _, _ = det.detectAndDecode(scaled)
        if text:
            return text
    return ""


def pix_to_gray(pix):
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY) if pix.n >= 3 else arr[:, :, 0]


def main():
    docs = list(corpus())
    voice_docs = [(n, t) for n, t in docs if "(raw bytes)" not in n]

    hits = [(n, t.count(EM_DASH)) for n, t in voice_docs if EM_DASH in t]
    check("voice: 0 em-dashes", not hits, str(hits) if hits else f"{len(voice_docs)} sources")
    hits = [(n, sorted(set(CONTRACTIONS.findall(t)))) for n, t in voice_docs if CONTRACTIONS.search(t)]
    check("voice: 0 pronoun+auxiliary contractions", not hits, str(hits) if hits else "")
    hits = [(n, sorted(set(m.lower() for m in BANNED_RE.findall(t)))) for n, t in voice_docs if BANNED_RE.search(t)]
    check(f"voice: 0 banned words ({len(BANNED)} terms)", not hits, str(hits) if hits else "")

    hits = [(n, sorted(set(EMAIL.findall(t)))) for n, t in docs if EMAIL.search(t)]
    check("privacy: 0 email addresses", not hits, str(hits) if hits else f"{len(docs)} sources")
    hits = [(n, sorted(set(m.group(0) for m in PHONE.finditer(t)))) for n, t in voice_docs if PHONE.search(t)]
    check("privacy: 0 phone numbers", not hits, str(hits) if hits else "")
    hits = [(n, sorted(set(OS_PATHS.findall(t)))) for n, t in docs if OS_PATHS.search(t)]
    check("privacy: 0 local OS paths", not hits, str(hits) if hits else "")

    for stem, want in (("Michael-Van-Camp-Executive-Hook-OnePager", 1), ("Michael-Van-Camp-Resume-2026", 2)):
        reader = pypdf.PdfReader(str(ROOT / f"{stem}.pdf"))
        box = reader.pages[0].mediabox
        size = (round(float(box.width)), round(float(box.height)))
        check(f"pdf: {stem}.pdf pages == {want}, US Letter",
              len(reader.pages) == want and size == (612, 792), f"pages={len(reader.pages)} size={size}pt")

    page = pymupdf.open(str(ROOT / "Michael-Van-Camp-Executive-Hook-OnePager.pdf"))[0]
    got = decode(pix_to_gray(page.get_pixmap(dpi=200)))
    check("qr: one-pager PDF raster decodes to URL", got == URL, repr(got))

    for name in ("Michael-Van-Camp-Executive-Hook-OnePager.html", "index.html"):
        html = (ROOT / name).read_text(encoding="utf-8")
        m = re.search(r"<!--QR-START-->(<svg.*?</svg>)<!--QR-END-->", html, re.S)
        got = ""
        if m:
            svg = pymupdf.open(stream=m.group(1).encode(), filetype="svg")
            got = decode(pix_to_gray(svg[0].get_pixmap(matrix=pymupdf.Matrix(8, 8))))
        check(f"qr: inline SVG in {name} decodes to URL", got == URL, repr(got))

    got = decode(cv2.imread(str(ROOT / "token" / "render-top.png"), cv2.IMREAD_GRAYSCALE))
    check("qr: token mesh render decodes to URL", got == URL, repr(got))
    check("qr: URL is 32 bytes", len(URL.encode()) == 32, str(len(URL.encode())))

    vcf = (ROOT / "Michael-Van-Camp.vcf").read_text(encoding="utf-8")
    need = ["VERSION:3.0", "FN:Michael Van Camp", "URL:https://www.linkedin.com/in/mikevc",
            "URL:" + URL, "ADR:;;Sunnyvale;CA;;USA"]
    missing = [n for n in need if n not in vcf]
    banned_props = [k for k in ("EMAIL", "TEL") if re.search(rf"^{k}[;:]", vcf, re.M)]
    check("vcard: required fields, no EMAIL or TEL", not missing and not banned_props,
          f"missing={missing} forbidden={banned_props}" if missing or banned_props else "")

    with zipfile.ZipFile(ROOT / "token" / "mvc-nfc-qr-cartridge.3mf") as z:
        model = z.read("3D/3dmodel.model").decode()
    names = re.findall(r'<object id="\d+" name="([^"]+)"', model)
    check("3mf: Body_Matte_Black + Inlay_Matte_White objects",
          names == ["Body_Matte_Black", "Inlay_Matte_White"], str(names))

    for req in ("index.html", ".nojekyll", "README.md", "LICENSE", "token/generate_cartridge.py",
                "token/PRINT-AND-NFC-GUIDE.md", "token/mvc-nfc-qr-cartridge-body-black.stl",
                "token/mvc-nfc-qr-cartridge-inlay-white.stl"):
        if not (ROOT / req).exists():
            check(f"file present: {req}", False)

    print(f"\n{sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
