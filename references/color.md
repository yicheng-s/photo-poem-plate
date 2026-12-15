# The plate colour

The plate must look like it was mixed from the photograph, not picked from a swatch book. Everything below is what `scripts/compose.py` does, so you can predict and steer the result.

## Pipeline

1. **Downsample** the photo to 160×160. This kills noise and JPEG artefacts; only the large colour masses survive.
2. **Quantise** to 10 colours with median cut, so a gradient sky collapses into a few clusters.
3. **Score** every cluster:

   ```
   score = area^0.55 × (0.30 + saturation) × (0.35 + midtone)
   midtone = 1 − |lightness − 0.52| / 0.46
   ```

   Area matters, but sub-linearly: a huge pale sky should not beat a smaller saturated mass. Saturation counts because flat plates want chroma. The mid-tone term rules out near-white and near-black clusters, which produce plates that look like paper or ink rather than colour.
4. **Clean for print** (mode `auto`): keep the winning hue, clamp saturation into 0.62–0.95 and lightness into 0.34–0.62. A plate that follows the photo's darkest shadow would be a black card; the clamp keeps it a colour.
5. **Pick the ink**: relative luminance (sRGB, gamma-corrected) below 0.55 → white text, above → near-black `#121212`.

## What this yields

| Photo | Plate | Note |
|---|---|---|
| sunset over the sea | `#E93505` | reference card used `#ED3302` — visually the same colour |
| summer foliage through a window | `#69A904` | reference card used `#4F8002` |
| backlit reeds, warm afternoon | `#D1863D` | a toned-down tan, not the literal hay colour |
| pale blue sky | `#BAC6CB` | `--color-mode sky`, flips the ink to near-black |

## Steering it

- The dominant cluster is a *mass*, not a highlight. If the user means "the colour of that red door in the corner", pass `--panel-color` with a picked hex instead.
- Photos with a strong subject on a neutral background often yield a grey plate. Reach for `--color-mode sky` or `ground` in that case, or `--saturation 1.25`.
- Very dark night shots: raise `--brightness 1.2` so the plate reads as colour rather than black; the ink stays white.
- Snow, fog, white walls: the clamp keeps the plate light, and the ink flips to near-black automatically. Verify it — a pale plate with white text is the one failure that ruins the card.
- Two cards in one series must not fight: keep one colour family per set. If the photos disagree, consider one shared `--panel-color` across the series.

## What not to do

- Do not add gradients, textures, noise, duotone or a vignette to the plate. It is one flat colour, that is the whole idea.
- Do not use a colour outside the photo's family for "pop"; the card's calm comes from the match.
- Do not let the text sit on the photo. The photo is full bleed, the text lives in the plate, always.