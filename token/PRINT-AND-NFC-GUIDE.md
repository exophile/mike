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

## Buy the right NFC tag (read before ordering)

The pocket in this card is 26.6 mm across and 0.40 mm deep. It takes one thing: a **25 mm round NTAG215 sticker on thin PET film**. Many listings sold as "RFID/NFC" are a different frequency, a different chip, or too thick, and the seller photos look the same.

### What to order

| Spec | Value to look for in the listing |
| :--- | :--- |
| Chip | `NXP NTAG215` (NFC Forum Type 2) |
| Frequency | `13.56 MHz`, `ISO/IEC 14443A` |
| Memory | 504 bytes usable (540 bytes total) |
| Shape and size | Round, 25 mm (1 inch) |
| Construction | Wet-inlay sticker on PET film, about 0.15 to 0.25 mm thick, adhesive back |
| Metal shielding | Standard. The listing should **not** say on-metal or anti-metal |

Search phrase that finds them: `NTAG215 NFC stickers 25mm round`. Sellers such as Timeskey, THONSEN and YARONGTECH list this format, but stock changes, so check the spec lines above on the listing instead of trusting the brand name. A pack of 10 or more is worth it: test one, keep spares for failed prints.

Why this format suits a mid-print pause:

- The adhesive holds the tag flat on the pocket floor, so the part-cooling fan cannot lift it into the nozzle path.
- At about 0.20 mm thick it sits about 0.20 mm below the next layer, so the nozzle bridges over it without touching.
- With no ferrite backing it reads from both faces of the card. There is 0.80 mm of plastic under the tag and 1.20 mm above it.

### Buy this, avoid that

| Spec | Buy | Avoid, and why |
| :--- | :--- | :--- |
| Chip and frequency | `NTAG215` at `13.56 MHz`. `NTAG213` (144 bytes) and `NTAG216` (888 bytes) also hold this URL | `125 kHz` RFID (`EM4100`, `T5577`): phones cannot read it at all. `MIFARE Classic 1K`: not an NFC Forum tag type, and iPhones do not open a URL from it |
| Metal shielding | Standard clear or white PET inlay | On-metal / anti-metal tags with a ferrite layer: about 0.6 mm thick, so they stand proud of a 0.40 mm pocket, and the ferrite blocks reading from one face |
| Diameter and shape | 25 mm round | 30 mm and larger discs, or rectangular card inlays: they do not fit a 26.6 mm pocket |
| Thickness | PET sticker, 0.15 to 0.25 mm | PVC coin tags and epoxy tags (about 0.85 mm and up): three times too thick for the pocket, and PVC softens near 75 C under a hot bridging pass |
| Filament | PLA, matte PLA or PETG | Carbon-fibre (`PLA-CF`, `PETG-CF`) and metal-filled filaments: conductive filler can detune or shield the antenna and cut read range |

This model has no rear recess for a rigid coin tag. A thick tag needs a different pocket, which means editing `NFC_D`, `NFC_Z0` and `NFC_Z1` in the generator and re-running it so the mesh checks run again.

### Test one tag before printing

1. Install NFC Tools (free, iOS and Android).
2. Scan one tag from the pack with `Read`. Confirm the chip reads as `NXP NTAG215` with 504 bytes writable. If it reports anything else, the pack is the wrong part.
3. Write the URL record now (see "Program the NFC tag" below) and tap it with the phones you care about. A tag that fails here would have failed inside the card too.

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
2. **Pause 1 at Z = 1.20 mm, before layer 7.** Add a pause at the start of layer 7 (`M600` or the slicer's pause command). Peel a 25 mm round NTAG215 wet-inlay sticker (13.56 MHz, PET, about 0.20 mm thick; see the buying section above) and press it adhesive side down into the pocket. It sits about 0.20 mm below the nozzle path. Resume. Layer 7 bridges 26.6 mm over the sticker and seals it.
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
2. `Write`, `Add a record`, `URL/URI`, then enter the full address including the scheme: `https://exophile.github.io/mike/`. With `https://` present, a phone opens the page in one tap and no app.
3. Read it back to confirm. NTAG215 holds 504 bytes; this record uses under 40.
4. Test on both platforms. On an iPhone, tap the top edge of the phone near the camera to the left bay. On most Android phones, tap the centre of the back.
5. While prototyping, protect the tag with `Set password`, which you can remove later. `Lock tag` is a permanent write-protect and cannot be undone, so use it only on finished handouts whose URL you have verified.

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
