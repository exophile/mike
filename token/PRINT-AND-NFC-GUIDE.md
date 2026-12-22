# Print and NFC Guide

A two-colour, single-nozzle print with one pause and one filament swap. No supports, no AMS required.

![Top view](render-top.png)

![Section through the NFC pocket](render-nfc-section.png)

## Files

| File | Use |
| :--- | :--- |
| `mvc-nfc-qr-cartridge.3mf` | Both solids in one file: `Body_Matte_Black` and `Inlay_Matte_White` |
| `mvc-nfc-qr-cartridge-body-black.stl` | Body only |
| `mvc-nfc-qr-cartridge-inlay-white.stl` | Inlay only |
| `generate_cartridge.py` | Regenerates everything; change the URL or text at the top |

When the slicer asks whether to load the 3MF as one object with multiple parts, answer yes. The two solids share an origin and must not be re-arranged.

## Geometry

| Feature | Value |
| :--- | :--- |
| Footprint | 85.6 x 54.0 x 2.40 mm (ISO ID-1) |
| Layers | 12 at 0.20 mm |
| Corners | 4.0 mm radius on three corners, 7.0 x 7.0 mm 45-degree key chamfer top-right |
| Rim | 1.8 mm wide, black, rises to Z = 2.40 mm around a floor at Z = 2.00 mm |
| Grip grooves | Three 45-degree grooves, 1.2 mm wide, across the lower-left rim |
| NFC pocket | 26.6 mm diameter x 0.40 mm, Z = 0.80 to 1.20 mm, centred in the left bay |
| QR pad | 42.0 x 42.0 mm white, Z = 2.00 to 2.40 mm |
| QR code | Version 2, ECC L, 25 x 25 modules, 1.40 mm pitch (3.5 nozzle widths) |
| Text stroke | 0.90 mm |

## Slicer recipe

| Setting | Value |
| :--- | :--- |
| Nozzle | 0.4 mm |
| Layer height | 0.20 mm, first layer 0.20 mm |
| Walls | 3 |
| Top / bottom layers | 4 / 4 (the part is solid in practice) |
| Infill | 100% rectilinear |
| Supports | None |
| Brim | None; the part is flat and wide |
| Ironing | Off. Ironing drags white into the black QR openings |
| Filament 1 | Matte black PLA or PETG |
| Filament 2 | Matte white, same material family |

Matte filament matters. Glossy black reflects phone flash and lowers QR contrast.

## Print sequence

1. **Layers 1 to 6, black (Z = 0.00 to 1.20 mm).** Layers 5 and 6 leave the round pocket open.
2. **Pause 1 at Z = 1.20 mm, before layer 7.** Add a pause at the start of layer 7 (`M600` or the slicer's pause command). Peel a 25 mm round NTAG215 wet-inlay sticker (13.56 MHz, PET, about 0.20 mm thick) and press it adhesive side down into the pocket. It sits about 0.20 mm below the nozzle path. Resume. Layer 7 bridges 26.6 mm over the sticker and seals it.
3. **Layers 7 to 10, black (Z = 1.20 to 2.00 mm).** These close the pocket and form the floor.
4. **Filament swap at Z = 2.00 mm, before layer 11.** Change black to white and purge until the extrusion is clean white.
5. **Layers 11 and 12 (Z = 2.00 to 2.40 mm).** The inlay prints white: icon, text and the QR pad. The rim is part of the black body and shares these two layers.

### About the rim on a single-nozzle printer

The rim is black and the inlay is white on the same two layers. Two ways to handle that:

- **Multi-material unit (AMS, MMU, toolchanger):** assign filament 1 to the body and filament 2 to the inlay. No manual swap. This is the cleanest result.
- **Single nozzle, one manual swap:** assign both parts to one filament and swap at layer 11. The rim prints white too. The QR and text read the same; only the border colour changes.

The rim protects the white face from wallet wear in either case.

## Program the NFC tag

1. Install NFC Tools (iOS or Android) or any NDEF writer.
2. Write one record of type URL / URI: `https://exophile.github.io/mike/`
3. Read it back to confirm. NTAG215 holds 504 bytes; this record uses under 40.
4. Optional: lock the tag read-only once you are sure of the URL. Locking is permanent.

You can write the tag before or after sealing it. PLA and PETG do not block 13.56 MHz. Writing before the print lets you discard a dead sticker.

## Check the print

- Scan the QR from 15 to 30 cm in normal room light. Version 2 at ECC L recovers about 7% damage, so stringing inside the openings matters. Clear it with a pick.
- Tap the left bay to the top-back of a phone. The antenna sits under the text, not under the QR.
- The card should slide into a standard wallet slot. If it binds, check for elephant foot on layer 1.

## What the generator verifies

`python generate_cartridge.py` prints and enforces:

- boundary edges = 0 and non-manifold edges = 0 for both meshes
- bounding box 85.6 x 54.0 x 2.4 mm for the body, inlay confined to Z = 2.00 to 2.40 mm
- zero overlap volume between body and inlay
- URL length of 32 bytes (the Version 2, ECC L byte-mode limit)
- an optical decode of `render-top.png`, which is rasterised from the final triangles

## Text on the card

The left bay is about 35 mm wide. At a 0.90 mm stroke that fits ten characters per line, so the longer phrases are shortened: `AI // SRE`, `45+ REPOS`, `27.8B TOK`, `24 FILINGS`, `TAP/SCAN >`. Edit `TEXT_LINES` in the generator to change them; any line over ten characters will run into the rim or the QR pad.

## License

MIT. See the repository `LICENSE`.
