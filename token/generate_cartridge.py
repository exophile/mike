#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Michael Van Camp
"""Parametric NFC + QR "model cartridge" wallet token generator.

Builds two watertight solids for a two-colour FDM print:

  Body_Matte_Black   ISO ID-1 plate with a raised rim, a sealed internal
                     pocket for a 25 mm NTAG215 sticker, a keyed corner
                     chamfer and three grip grooves.
  Inlay_Matte_White  Top two layers: contactless icon, block text and a QR
                     pad whose dark modules are openings down to the black
                     floor.

Outputs (written next to this script): a multi-object 3MF, one STL per
solid, a top-down render, a cross-section render and preview-data.json.

Requires: numpy, manifold3d, segno, pillow. Optional: opencv-python (used
only to decode the rendered QR as a self-test).

Usage:  python generate_cartridge.py [--url URL] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
import segno
from manifold3d import CrossSection, JoinType, Manifold, OpType
from PIL import Image, ImageDraw

# ----------------------------------------------------------------------------
# Parameters (millimetres)
# ----------------------------------------------------------------------------
URL = "https://exophile.github.io/mike/"

CARD_W, CARD_H = 85.6, 54.0          # ISO/IEC 7810 ID-1
LAYER = 0.20
Z_FLOOR = 2.00                       # top of black floor, start of layer 11
Z_TOP = 2.40                         # 12 layers
CORNER_R = 4.0
KEY_CHAMFER = 7.0                    # top-right 45 degree key
RIM = 1.8

NFC_D = 26.6                         # pocket for a 25 mm round sticker
NFC_Z0, NFC_Z1 = 0.80, 1.20          # pause at Z = 1.20 (start of layer 7)

PAD = 42.0                           # white QR pad
MODULE = 1.40                        # 3.5 nozzle widths at 0.4 mm
QR_VERSION, QR_ECC = 2, "l"          # 25 x 25 modules
HOLE_RELIEF = 0.05                   # keeps diagonal modules manifold
PAD_X0 = CARD_W - RIM - 2.4 - PAD
PAD_Y0 = (CARD_H - PAD) / 2

BAY_X0, BAY_X1 = RIM + 1.0, PAD_X0 - 1.0   # left text bay
STROKE = 0.90
GLYPH_W, GLYPH_H = 2.0, 3.2          # stroke centreline box
ADVANCE = GLYPH_W + STROKE + 0.6
LINE_PITCH = 5.4
TEXT_BASE_Y = 40.0
ICON_Y = 47.9

GROOVE_W = 1.2
GROOVE_OFFSETS = (8.0, 11.0, 14.0)   # x + y = c, lower-left corner

TEXT_LINES = [
    "MIKE",
    "VAN CAMP",
    "AI // SRE",
    "45+ REPOS",
    "27.8B TOK",
    "24 FILINGS",
    "TAP/SCAN >",
]

# Single-stroke block font on a 2 x 4 unit grid.
_C = [(2, 3.5), (1.5, 4), (0.5, 4), (0, 3.5), (0, 0.5), (0.5, 0), (1.5, 0), (2, 0.5)]
_P = [(0, 0), (0, 4), (1.5, 4), (2, 3.5), (2, 2.5), (1.5, 2), (0, 2)]
FONT = {
    "A": [[(0, 0), (0, 3), (1, 4), (2, 3), (2, 0)], [(0, 1.5), (2, 1.5)]],
    "B": [_P, [(1.5, 2), (2, 1.5), (2, 0.5), (1.5, 0), (0, 0)]],
    "C": [_C],
    "D": [[(0, 0), (0, 4), (1.2, 4), (2, 3), (2, 1), (1.2, 0), (0, 0)]],
    "E": [[(2, 4), (0, 4), (0, 0), (2, 0)], [(0, 2), (1.5, 2)]],
    "F": [[(2, 4), (0, 4), (0, 0)], [(0, 2), (1.5, 2)]],
    "G": [_C + [(2, 2), (1, 2)]],
    "I": [[(1, 0), (1, 4)], [(0.3, 4), (1.7, 4)], [(0.3, 0), (1.7, 0)]],
    "K": [[(0, 0), (0, 4)], [(2, 4), (0, 2), (2, 0)]],
    "L": [[(0, 4), (0, 0), (2, 0)]],
    "M": [[(0, 0), (0, 4), (1, 2), (2, 4), (2, 0)]],
    "N": [[(0, 0), (0, 4), (2, 0), (2, 4)]],
    "O": [_C + [(2, 3.5)]],
    "P": [_P],
    "R": [_P, [(1, 2), (2, 0)]],
    "S": [[(2, 3.5), (1.5, 4), (0.5, 4), (0, 3.5), (0, 2.5), (0.5, 2), (1.5, 2),
           (2, 1.5), (2, 0.5), (1.5, 0), (0.5, 0), (0, 0.5)]],
    "T": [[(0, 4), (2, 4)], [(1, 4), (1, 0)]],
    "U": [[(0, 4), (0, 0.5), (0.5, 0), (1.5, 0), (2, 0.5), (2, 4)]],
    "V": [[(0, 4), (1, 0), (2, 4)]],
    "2": [[(0, 3.5), (0.5, 4), (1.5, 4), (2, 3.5), (2, 2.5), (0, 0), (2, 0)]],
    "4": [[(1.5, 0), (1.5, 4), (0, 1.2), (2, 1.2)]],
    "5": [[(2, 4), (0, 4), (0, 2.2), (1.5, 2.2), (2, 1.7), (2, 0.5), (1.5, 0),
           (0.5, 0), (0, 0.5)]],
    "7": [[(0, 4), (2, 4), (0.7, 0)]],
    "8": [[(0.5, 2), (0, 2.5), (0, 3.5), (0.5, 4), (1.5, 4), (2, 3.5), (2, 2.5),
           (1.5, 2), (0.5, 2), (0, 1.5), (0, 0.5), (0.5, 0), (1.5, 0), (2, 0.5),
           (2, 1.5), (1.5, 2)]],
    "+": [[(0.2, 2), (1.8, 2)], [(1, 1), (1, 3)]],
    "-": [[(0.3, 2), (1.7, 2)]],
    "/": [[(0, 0), (2, 4)]],
    ".": [[(1, 0), (1, 0.02)]],
    ">": [[(0.2, 3.5), (1.8, 2), (0.2, 0.5)]],
    " ": [],
}


# ----------------------------------------------------------------------------
# 2D profiles
# ----------------------------------------------------------------------------
def arc(cx, cy, r, a0, a1, n=16):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


def card_outline():
    """Counter-clockwise outline: three rounded corners plus the key chamfer."""
    r, w, h, k = CORNER_R, CARD_W, CARD_H, KEY_CHAMFER
    pts = []
    pts += arc(r, r, r, 180, 270)            # bottom-left
    pts += arc(w - r, r, r, 270, 360)        # bottom-right
    pts += [(w, h - k), (w - k, h)]          # keyed top-right
    pts += arc(r, h - r, r, 90, 180)         # top-left
    return pts


def stroke_paths():
    """All text and icon centrelines as lists of (x, y) polylines."""
    paths = []
    cx = (BAY_X0 + BAY_X1) / 2
    for i, line in enumerate(TEXT_LINES):
        width = len(line) * ADVANCE - (ADVANCE - GLYPH_W)
        x0 = cx - width / 2
        y0 = TEXT_BASE_Y - i * LINE_PITCH
        for j, ch in enumerate(line):
            for poly in FONT[ch]:
                paths.append([(x0 + j * ADVANCE + px * GLYPH_W / 2,
                               y0 + py * GLYPH_H / 4) for px, py in poly])
    # contactless icon: dot with two arcs on each side
    paths.append([(cx, ICON_Y), (cx, ICON_Y + 0.02)])
    for r in (2.0, 3.6):
        paths.append(arc(cx, ICON_Y, r, -50, 50, 10))
        paths.append(arc(cx, ICON_Y, r, 130, 230, 10))
    return paths


def strokes_to_section(paths):
    dot = CrossSection.circle(STROKE / 2, 16)
    caps = []
    for path in paths:
        for a, b in zip(path, path[1:]):
            caps.append(CrossSection.batch_hull([dot.translate(a), dot.translate(b)]))
    return CrossSection.batch_boolean(caps, OpType.Add)


def qr_matrix(url):
    qr = segno.make(url, version=QR_VERSION, error=QR_ECC, mode="byte",
                    micro=False, boost_error=False)
    m = [[int(v) for v in row] for row in qr.matrix]
    assert len(m) == 25 and len(m[0]) == 25
    return m


def qr_pad_section(matrix):
    n = len(matrix)
    qx0 = PAD_X0 + (PAD - n * MODULE) / 2
    qy0 = PAD_Y0 + (PAD - n * MODULE) / 2
    cell = CrossSection.square((MODULE, MODULE))
    dark = [cell.translate((qx0 + c * MODULE, qy0 + (n - 1 - r) * MODULE))
            for r in range(n) for c in range(n) if matrix[r][c]]
    holes = CrossSection.batch_boolean(dark, OpType.Add)
    # Shrinking the merged openings separates modules that only touch at a
    # corner, so the white pad stays a valid manifold solid.
    holes = holes.offset(-HOLE_RELIEF, JoinType.Miter, 4.0)
    pad = CrossSection.square((PAD, PAD)).translate((PAD_X0, PAD_Y0))
    return pad - holes


# ----------------------------------------------------------------------------
# Solids
# ----------------------------------------------------------------------------
def build(url):
    outline = CrossSection([card_outline()])
    inner = outline.offset(-RIM, JoinType.Round, 2.0, 64)
    plate = Manifold.extrude(outline, Z_FLOOR)
    rim = Manifold.extrude(outline - inner, Z_TOP - Z_FLOOR).translate((0, 0, Z_FLOOR))
    body = plate + rim

    nfc_c = ((BAY_X0 + BAY_X1) / 2, CARD_H / 2)
    pocket = Manifold.cylinder(NFC_Z1 - NFC_Z0, NFC_D / 2, NFC_D / 2, 128)
    body -= pocket.translate((nfc_c[0], nfc_c[1], NFC_Z0))

    for c in GROOVE_OFFSETS:
        slot = CrossSection.square((40.0, GROOVE_W), True).rotate(-45).translate((c / 2, c / 2))
        body -= Manifold.extrude(slot, 1.0).translate((0, 0, Z_FLOOR))

    matrix = qr_matrix(url)
    paths = stroke_paths()
    art = strokes_to_section(paths) + qr_pad_section(matrix)
    inlay = Manifold.extrude(art, Z_TOP - Z_FLOOR).translate((0, 0, Z_FLOOR))

    preview = {
        "url": url, "card": [CARD_W, CARD_H], "z": [Z_FLOOR, Z_TOP],
        "outline": [[round(x, 3), round(y, 3)] for x, y in card_outline()],
        "inner": [[round(float(x), 3), round(float(y), 3)] for x, y in inner.to_polygons()[0]],
        "pad": [PAD_X0, PAD_Y0, PAD], "module": MODULE,
        "qr": ["".join(str(v) for v in row) for row in matrix],
        "strokes": [[[round(x, 2), round(y, 2)] for x, y in p] for p in paths],
        "stroke": STROKE,
        "nfc": [round(nfc_c[0], 3), nfc_c[1], NFC_D / 2, NFC_Z0, NFC_Z1],
        "grooves": list(GROOVE_OFFSETS), "grooveWidth": GROOVE_W, "rim": RIM,
    }
    return body, inlay, preview


def mesh_arrays(solid):
    mesh = solid.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    return verts, tris


def edge_report(tris):
    """Return (boundary_edges, non_manifold_edges) for an indexed mesh."""
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    e.sort(axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    return int((counts == 1).sum()), int((counts > 2).sum())


# ----------------------------------------------------------------------------
# Writers
# ----------------------------------------------------------------------------
def write_stl(path, verts, tris):
    v = verts[tris]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    with open(path, "wb") as f:
        f.write(b"mvc-nfc-qr-cartridge".ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for normal, tri in zip(n.astype("<f4"), v.astype("<f4")):
            f.write(normal.tobytes() + tri.tobytes() + b"\x00\x00")


def write_3mf(path, objects):
    """objects: list of (name, colour_hex, verts, tris)."""
    ns = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<model unit="millimeter" xml:lang="en-US" xmlns="{ns}">',
           ' <metadata name="Title">MVC NFC + QR Cartridge Token</metadata>',
           ' <metadata name="Designer">Michael Van Camp</metadata>',
           ' <metadata name="LicenseTerms">MIT</metadata>',
           ' <metadata name="Application">generate_cartridge.py</metadata>',
           ' <resources>', '  <basematerials id="1">']
    for name, colour, _, _ in objects:
        out.append(f'   <base name="{name}" displaycolor="{colour}"/>')
    out.append('  </basematerials>')
    for i, (name, _, verts, tris) in enumerate(objects):
        out.append(f'  <object id="{i + 2}" name="{name}" type="model" pid="1" pindex="{i}">')
        out.append('   <mesh><vertices>')
        out.extend(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in verts)
        out.append('   </vertices><triangles>')
        out.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
        out.append('   </triangles></mesh></object>')
    out.append(' </resources>')
    out.append(' <build>')
    out.extend(f'  <item objectid="{i + 2}"/>' for i in range(len(objects)))
    out.append(' </build>')
    out.append('</model>')
    types = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
             '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
            '</Relationships>')
    stamp = (2026, 1, 1, 0, 0, 0)    # fixed, so the archive is reproducible
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in (("[Content_Types].xml", types), ("_rels/.rels", rels),
                           ("3D/3dmodel.model", "\n".join(out))):
            z.writestr(zipfile.ZipInfo(name, stamp), data, zipfile.ZIP_DEFLATED)


# ----------------------------------------------------------------------------
# Renders (drawn from the final triangle meshes, not from the 2D inputs)
# ----------------------------------------------------------------------------
def render_top(path, parts, scale=20, margin=4.0):
    """Orthographic top view. Every upward face is horizontal, so painting
    faces in ascending Z is an exact hidden-surface solution."""
    w = int((CARD_W + 2 * margin) * scale)
    h = int((CARD_H + 2 * margin) * scale)
    img = Image.new("RGB", (w, h), (236, 238, 241))
    draw = ImageDraw.Draw(img)
    faces = []
    for verts, tris, shade in parts:
        v = verts[tris]
        nz = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])[:, 2]
        for tri in v[nz > 1e-9]:
            faces.append((round(float(tri[:, 2].max()), 4), tri, shade))
    faces.sort(key=lambda f: f[0])
    for z, tri, shade in faces:
        pts = [((x + margin) * scale, h - (y + margin) * scale) for x, y, _ in tri]
        draw.polygon(pts, fill=shade(z))
    img.save(path)
    return img


def render_section(path, body, inlay, y_cut, scale=18, zscale=8.0, margin=3.0):
    """Vertical cut at Y = y_cut, Z exaggerated so the layers are readable."""
    w = int((CARD_W + 2 * margin) * scale)
    h = int((Z_TOP * zscale + 2 * margin + 6) * scale)
    img = Image.new("RGB", (w, h), (236, 238, 241))
    draw = ImageDraw.Draw(img)
    base = h - margin * scale

    def to_px(x, z):
        return ((x + margin) * scale, base - z * zscale * scale)

    for solid, fill in ((body, (24, 26, 30)), (inlay, (250, 250, 250))):
        contours = solid.rotate((90, 0, 0)).slice(y_cut).to_polygons()
        signed = []
        for c in contours:
            c = np.asarray(c)
            area = 0.5 * float(np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]))
            signed.append((area, c))
        for area, c in sorted(signed, key=lambda s: -s[0]):
            pts = [to_px(x, -yy) for x, yy in c]
            draw.polygon(pts, fill=fill if area > 0 else (120, 200, 255),
                         outline=(90, 96, 104))
    for z, label in ((NFC_Z1, "PAUSE 1  Z=1.20  insert NTAG215"),
                     (Z_FLOOR, "SWAP  Z=2.00  black -> white")):
        x0, y0 = to_px(-1.5, z)
        x1, _ = to_px(CARD_W + 1.5, z)
        draw.line([(x0, y0), (x1, y0)], fill=(220, 60, 50), width=2)
        draw.text((x0 + 6, y0 - 14), label, fill=(170, 30, 30))
    draw.text((margin * scale, 10),
              f"Section at Y = {y_cut:.1f} mm, Z drawn at {zscale:.0f}x. "
              f"Blue = sealed pocket D{NFC_D} x {NFC_Z1 - NFC_Z0:.2f} mm.", fill=(40, 44, 52))
    img.save(path)


def decode_qr(img):
    try:
        import cv2
    except ImportError:
        return None
    arr = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2GRAY)
    text, _, _ = cv2.QRCodeDetector().detectAndDecode(arr)
    return text


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=URL)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    body, inlay, preview = build(args.url)
    bv, bt = mesh_arrays(body)
    iv, it = mesh_arrays(inlay)

    ok = True
    for name, v, t in (("Body_Matte_Black", bv, bt), ("Inlay_Matte_White", iv, it)):
        boundary, non_manifold = edge_report(t)
        lo, hi = v.min(axis=0), v.max(axis=0)
        print(f"{name}: {len(v)} verts, {len(t)} tris, boundary_edges={boundary}, "
              f"non_manifold_edges={non_manifold}, "
              f"bbox={np.round(hi - lo, 3).tolist()} z=[{lo[2]:.2f},{hi[2]:.2f}]")
        ok &= boundary == 0 and non_manifold == 0
    print(f"overlap volume body/inlay: {(body ^ inlay).volume():.6f} mm^3")
    print(f"url bytes: {len(args.url.encode())}, layers: {round(Z_TOP / LAYER)}")

    write_stl(out / "mvc-nfc-qr-cartridge-body-black.stl", bv, bt)
    write_stl(out / "mvc-nfc-qr-cartridge-inlay-white.stl", iv, it)
    write_3mf(out / "mvc-nfc-qr-cartridge.3mf",
              [("Body_Matte_Black", "#16181C", bv, bt),
               ("Inlay_Matte_White", "#F5F5F2", iv, it)])
    (out / "preview-data.json").write_text(json.dumps(preview, separators=(",", ":")))

    top = render_top(out / "render-top.png", [
        (bv, bt, lambda z: (22, 24, 28) if z < Z_TOP - 1e-3 else (52, 56, 64)),
        (iv, it, lambda z: (246, 246, 243)),
    ])
    render_section(out / "render-nfc-section.png", body, inlay, CARD_H / 2)

    decoded = decode_qr(top)
    if decoded is None:
        print("render decode: skipped (opencv-python not installed)")
    else:
        print(f"render decode: {decoded!r} match={decoded == args.url}")
        ok &= decoded == args.url
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
