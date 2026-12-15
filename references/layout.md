# Layout geometry

All numbers are fractions of the canvas; the canvas keeps whatever ratio is requested (3:4 by default).

| Constant | Value | Meaning |
|---|---|---|
| `panel` | 0.435 | plate height |
| `text_center` | 0.500 | text block centre inside the plate |
| `zh_gap` | 0.55 em | gap between stacked Chinese lines |
| `block_gap` | 1.00 em | gap between the Chinese block and the English block |
| `max_w` | 0.820 W | hard width cap for any single line |
| `zh_target` | 0.42 W | optical width the Chinese line aims for |
| `en_ratio` | 0.54–0.66 | English em size, as a fraction of the Chinese em |

## Why these numbers

- **0.435 plate** comes from measuring the reference cards (both are exactly 43.5% of a 3:4 canvas). It is the smallest share that still lets two lines of type breathe, and the largest that still leaves the photo as the subject.
- **Full bleed, no margins.** Unlike a print card, this design has no white border: the photo touches three edges, the plate touches three edges. Any margin instantly turns it into a different, softer object.
- **Text centred in the plate**, both axes. Measured reference cards put the block centre at 0.45–0.55 of the plate; 0.50 is the neutral choice and keeps the card stable when the caption length changes between cards in a series.
- **0.42 W Chinese width** is roughly the reference's optical density while allowing a 6–14 character line. Shorter lines hit the clamp (0.062 W maximum em) so a two-character title cannot balloon to poster size; longer lines shrink instead of running into the edges.
- **English at 0.54 of the Chinese em** keeps the pair hierarchical: the Chinese is the title, the English is the translation, and the reference cards behave the same way (their second line is about 0.6 of the first).
- **Tracking** (0.10 em for `plate`, less for the serif and script faces) is what makes a short Chinese line look typeset rather than typed. Do not remove it on the sans preset.
- **Crop** uses `ImageOps.fit` with a vertical focus of 0.5. Because the photo area is only 56.5% of the canvas, a portrait photo loses its top and bottom; set `--focus` when a face or horizon matters.

## Tuning

- Want a poster feel: `--panel 0.50` and `--preset serif`.
- Want a wallpaper feel: `--ratio 9:16`, `--panel 0.40`, `--width 1440`.
- Want a square social crop: `--ratio 1:1`, `--panel 0.46` — the plate then needs slightly more room for two lines.
- Keep one set of numbers across a series. Changing the plate ratio between cards breaks the series faster than changing the text.