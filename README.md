# Michael Van Camp

Senior Director, Operations & AI-First Software Development. Sunnyvale, CA.

**Live hub:** https://exophile.github.io/mike/

| What | Link |
| :--- | :--- |
| 1-page executive brief (PDF) | [Michael-Van-Camp-Executive-Hook-OnePager.pdf](Michael-Van-Camp-Executive-Hook-OnePager.pdf) |
| Full resume, 2 pages (PDF) | [Michael-Van-Camp-Resume-2026.pdf](Michael-Van-Camp-Resume-2026.pdf) |
| Contact card | [Michael-Van-Camp.vcf](Michael-Van-Camp.vcf) |
| LinkedIn | https://www.linkedin.com/in/mikevc |
| 3D-printable NFC + QR token | [token/](token/) |

HTML and Markdown twins of both documents sit next to the PDFs.

## What is public and what is not

My 45+ enterprise AI repositories from 2026 live in private enterprise GitHub and are not mirrored here. This repository publishes two things only: the public executive briefs above, and an MIT-licensed parametric 3D NFC + QR token generator.

## The token

[`token/generate_cartridge.py`](token/generate_cartridge.py) builds a wallet-size (85.6 x 54.0 x 2.40 mm) two-colour card: a matte black body with a sealed pocket for a 25 mm NTAG215 sticker, and a matte white inlay carrying block text and a QR code printed as real geometry. One script produces the 3MF, both STL files and two verification renders, then checks its own output:

- 0 boundary edges and 0 non-manifold edges on both meshes
- the top-down render of the final meshes decodes to `https://exophile.github.io/mike/`

Print settings, the pause and swap heights, and the NFC write steps are in [`token/PRINT-AND-NFC-GUIDE.md`](token/PRINT-AND-NFC-GUIDE.md).

![Top-down render of the token](token/render-top.png)

## Rebuild and verify

```
pip install -r requirements.txt
python token/generate_cartridge.py
python tools/build.py
python tools/verify.py
```

`tools/build.py` inlines the QR code and preview data, then prints both PDFs with headless Chrome or Edge. `tools/verify.py` runs the voice check, the privacy scan, the PDF page counts and the optical QR decodes, and exits non-zero on any failure. `tools/publish.ps1` runs that gate, pushes `main` and turns on GitHub Pages.

## License

MIT. See [LICENSE](LICENSE).
