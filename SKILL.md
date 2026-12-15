---
name: photo-poem-plate
description: "Turn a photograph into a vertical card with the photo in full bleed on top and a flat colour plate underneath carrying a poetic Chinese line plus its English translation, where the plate colour is read out of the photo's own palette and the lettering flips between white and ink for contrast. Use when the user wants 照片+纯色块+诗句 的卡片 / 色块诗卡 / 图片下方留色块写中英文 / 情绪色卡 / 拍立得式色卡 / 一句诗加翻译的图片 / a photo poster with a tonal colour block, a colour-matched caption card, or a repeatable colour plate series from a set of photos."
---

# Photo Poem Plate

## What this skill produces

One vertical card, edge to edge, no white margin anywhere:

| Zone | Content | Share of canvas |
|---|---|---|
| Top | the user's photograph, full bleed, cropped to fill | 56.5% |
| Bottom | a flat solid plate in a colour sampled from that photo | 43.5% |
| Inside the plate | one poetic Chinese line, then its English rendering, stacked and centred | — |

The plate is not a random accent colour: it is the photograph's dominant hue, cleaned up for print. Because of that, the two halves read as one object instead of a photo pasted above a poster. Lettering is white or near-black, whichever survives on the plate.

**Composite in code, never by image generation.** An image model would redraw the photo and corrupt the glyphs; `scripts/compose.py` pastes the real photograph and renders real type.

## Workflow

1. **Read the photo.** Name the subject, the hour, the light, and the dominant colour family before writing anything.
2. **Write the pair.** Chinese first (6–14 characters, one concrete image), then English as its poetic translation (≤ 7 words). See the caption rules below.
3. **Choose a type preset** — `plate` for the reference look, `serif` or `kai` for a softer register.
4. **Render** with the script. Default 1200×1600, ratio 3:4, plate at the bottom.
5. **Check the result** against the Quality Gate, then deliver the file.

Do not ask which colour the user wants; sample it and show them the card. Only ask when the photo is missing or unreadable.

## The plate colour

The default `--color-mode auto` quantises the photo to ten clusters, scores them by area × saturation × mid-tone, keeps the winning hue, then clamps saturation to 0.62–0.95 and lightness to 0.34–0.62 so the colour looks like paint rather than a random pixel.

Other modes, when the photo's dominant cluster is not the colour the user means:

| Mode | Reads the colour from | Use when |
|---|---|---|
| `auto` (default) | dominant cluster, print-cleaned | almost always |
| `photo` | dominant cluster, untouched | the photo is already flat and graphic |
| `average` | mean of the whole frame | hazy, low-contrast scenes |
| `sky` / `top` | mean of the top 22% | sky, sea horizon, backlit haze |
| `ground` / `bottom` | mean of the bottom 25% | grass, road, sand, water line |

`--panel-color "#ED3302"` overrides everything. `--saturation 1.1` and `--brightness 0.9` nudge the sampled colour without leaving its family.

Text colour: `--ink auto` (default) measures the plate's relative luminance and picks white below 0.55, near-black above. Pass `--ink "#FFFFFF"` only when the user insists.

## Type presets

| Preset | Chinese | English | Character |
|---|---|---|---|
| `plate` (default) | 微软雅黑 Bold / Noto Sans SC Bold | Segoe UI Light | the reference look: heavy sans, wide tracking |
| `serif` | 华文中宋 / Noto Serif SC | Georgia Italic | editorial, quieter, good with architecture and still life |
| `kai` | 华文楷体 | Edwardian Script | handwritten warmth, best on soft or rural scenes |

## Caption rules

- Chinese: a noun phrase with one physical detail — `一片毛茸茸的阳光`, `窗外一整个夏天`. Ban stock phrases (`岁月静好`, `治愈系`, `温柔了时光`) and exclamation marks.
- English: the same image re-said in English, not a gloss. `一片毛茸茸的阳光` → `A stretch of fluffy sunlight`.
- Both lines must point at something visible in the photo; if it contains people, describe light or gesture, never appearance.
- Long lines are allowed: break with `|` at a breath point, and keep the same number of fragments in both languages when possible.

## Render

```bash
python scripts/compose.py --image photo.jpg \
  --zh "一片毛茸茸的阳光" --en "A stretch of fluffy sunlight" --out card.png
```

Flags worth knowing:

- `--ratio 4:5|9:16|1:1` — canvas proportion; `--width 1800` scales everything up
- `--panel 0.5` — plate share of the height (0.435 default)
- `--panel-pos top` — flip the plate to the top, photo below
- `--focus 0.35` — vertical crop bias for the photo (0 = keep the top, 1 = keep the bottom); use it when faces or horizons get cut
- `--preset serif|kai` — typography
- `--color-mode sky|ground|average|photo`, `--panel-color #RRGGBB`, `--saturation`, `--brightness`
- `--zh-font PATH` / `--en-font PATH` — override a face on machines without the Windows CJK set
- `--spec cards.json` — batch, each entry `{"image","zh","en","out","preset"}`
- `--list-presets`

## Quality Gate

- Canvas matches the requested ratio; the photo runs edge to edge with no white seam.
- The plate colour is visibly related to the photo, and it is one flat colour (no gradient, no texture).
- Both lines are horizontally centred, vertically centred in the plate, and don't touch the plate edges.
- Text contrast against the plate is strong; no white text on pale plates.
- The Chinese and English say the same thing; no typos, no invented words.
- Nothing is cut off at the canvas edge, and the photo's subject is not decapitated by the crop.

If a check fails, fix the argument and re-render; do not retouch the bitmap.

## Troubleshooting

- `Pillow is required` → `python -m pip install --upgrade pillow`
- `No usable font among ...` → pass `--zh-font` / `--en-font`; macOS and Linux alternatives are in `references/type.md`
- Plate colour feels wrong → try `--color-mode sky` or `ground`, or pin it with `--panel-color`
- Plate too heavy or too pale → `--brightness 1.12` / `--brightness 0.92`, or `--saturation 0.85` for a quieter card
- Face or horizon cut off → change `--focus`; the crop is centred at 0.5 by default
- Text overflows the plate → shorten the line, or split it with `|`

## References

- `references/color.md` — how the plate colour is chosen, and how to steer it
- `references/layout.md` — the measured geometry and how to adjust it
- `references/type.md` — preset anatomy and cross-platform font stacks