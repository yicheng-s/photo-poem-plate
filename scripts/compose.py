#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photo Poem Plate — a photo card with a colour plate beside it.

    +-------------------------------+
    |                               |
    |        photograph             |   full bleed, cropped to the frame
    |                               |
    +-------------------------------+
    |          中文诗句               |   flat colour read out of the photo
    |        english line           |
    +-------------------------------+

The plate colour is not decoration: by default it is the dominant hue of the
photograph, cleaned up for print, so the card stays in the image's tonal
family. Text colour follows the plate luminance, so the pair stays legible.

Usage:
    python compose.py --image photo.jpg --zh "一片毛茸茸的阳光" \
        --en "A stretch of fluffy sunlight" --out card.png
    python compose.py --list-presets
    python compose.py --spec cards.json
"""

import argparse
import colorsys
import json
import os
import sys

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: python -m pip install --upgrade pillow")

RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS
BOX = getattr(Image, "Resampling", Image).BOX
MEDIANCUT = getattr(Image, "Quantize", Image).MEDIANCUT


# --------------------------------------------------------------------------- #
# Typography presets
# --------------------------------------------------------------------------- #
PRESETS = {
    # reference look: heavy sans Chinese, light sans Latin, wide tracking
    "plate": {
        "zh_fonts": ["msyhbd.ttc", "Dengb.ttf", "PingFang.ttc", "NotoSansSC-VF.ttf", "simhei.ttf"],
        "en_fonts": ["segoeuil.ttf", "segoeui.ttf", "calibril.ttf", "PingFang.ttc", "arial.ttf"],
        "zh_track": 0.10,
        "en_track": 0.06,
        "zh_target": 0.420,
        "en_ratio": 0.54,
    },
    "serif": {
        "zh_fonts": ["STZHONGS.TTF", "simsunb.ttf", "NotoSerifSC-VF.ttf", "Songti.ttc", "simsun.ttc"],
        "en_fonts": ["georgiai.ttf", "palai.ttf", "constani.ttf", "timesi.ttf"],
        "zh_track": 0.06,
        "en_track": 0.03,
        "zh_target": 0.420,
        "en_ratio": 0.56,
    },
    "kai": {
        "zh_fonts": ["STKAITI.TTF", "simkai.ttf", "Kaiti.ttc", "STXINGKA.TTF"],
        "en_fonts": ["ITCEDSCR.TTF", "PALSCRI.TTF", "segoeuil.ttf"],
        "zh_track": 0.04,
        "en_track": 0.00,
        "zh_target": 0.420,
        "en_ratio": 0.66,
    },
}

DEFAULT_PRESET = "plate"

FONT_DIRS = [
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts"),
    "/System/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
    "/Library/Fonts",
    os.path.expanduser("~/Library/Fonts"),
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    os.path.expanduser("~/.fonts"),
    os.path.expanduser("~/.local/share/fonts"),
]

# Geometry as fractions of the canvas, measured from the reference cards.
GEO = {
    "panel": 0.435,        # height of the colour plate
    "text_center": 0.500,  # text block centre inside the plate
    "zh_gap": 0.55,        # gap between stacked lines, in Chinese em
    "block_gap": 1.00,     # gap between the Chinese block and the English block, in em
    "max_w": 0.820,        # no line may exceed this width
}


# --------------------------------------------------------------------------- #
# text helpers
# --------------------------------------------------------------------------- #
def find_font(candidates, override=None):
    if override:
        if os.path.isfile(override):
            return override
        candidates = [override] + list(candidates)
    for name in candidates:
        for d in FONT_DIRS:
            if d and os.path.isdir(d) and os.path.isfile(os.path.join(d, name)):
                return os.path.join(d, name)
    wanted = [c.lower() for c in candidates]
    for d in FONT_DIRS:
        if not d or not os.path.isdir(d):
            continue
        try:
            entries = os.listdir(d)
        except OSError:
            continue
        for fn in entries:
            if any(w in fn.lower() for w in wanted):
                return os.path.join(d, fn)
    sys.exit("No usable font among: %s\nPass --zh-font / --en-font explicitly."
             % ", ".join(candidates))


def load_font(path, size):
    for index in (0, 1, 2):
        try:
            return ImageFont.truetype(path, max(int(size), 4), index=index)
        except OSError:
            continue
    raise OSError("Cannot load font: %s" % path)


def text_width(text, font, tracking=0.0):
    if not text:
        return 0.0
    return sum(font.getlength(ch) for ch in text) + tracking * font.size * (len(text) - 1)


def fit_size(text, path, target_px, lo_px, hi_px, tracking=0.0):
    probe = load_font(path, hi_px)
    w = text_width(text, probe, tracking)
    if w <= 0:
        return hi_px
    return max(lo_px, min(hi_px, hi_px * (target_px / w)))


def render_line(text, path, size, tracking, ink, max_w):
    """Render one line into a tight RGBA ink box, shrinking it if it overflows."""
    for _ in range(6):
        size = int(round(size))
        w = text_width(text, load_font(path, max(size, 6)), tracking)
        if w <= max_w or size <= 6:
            break
        size = max(6, size * (max_w / w) * 0.995)

    font = load_font(path, max(int(round(size)), 6))
    track = tracking * font.size
    pad = int(font.size * 0.5)
    total = text_width(text, font, tracking)
    ascent, descent = font.getmetrics()
    layer = Image.new("RGBA", (int(total) + pad * 2, ascent + descent + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x = float(pad)
    for ch in text:
        d.text((x, pad), ch, font=font, fill=ink)
        x += font.getlength(ch) + track
    box = layer.getbbox()
    return layer.crop(box) if box else Image.new("RGBA", (1, 1), (0, 0, 0, 0))


def split_text(value):
    if not value:
        return []
    return [ln.strip() for ln in str(value).replace("\r", "").split("|") if ln.strip()]


# --------------------------------------------------------------------------- #
# colour
# --------------------------------------------------------------------------- #
def hex_rgb(value, alpha=255):
    v = str(value).strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), alpha)


def rgb_hex(rgb):
    return "#%02X%02X%02X" % (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(rgb[0]) + 0.7152 * ch(rgb[1]) + 0.0722 * ch(rgb[2])


def _shift(rgb, saturation=1.0, brightness=1.0):
    h, l, s = colorsys.rgb_to_hls(*[c / 255.0 for c in rgb])
    r, g, b = colorsys.hls_to_rgb(h, min(1.0, max(0.0, l * brightness)), min(1.0, max(0.0, s * saturation)))
    return (int(r * 255), int(g * 255), int(b * 255))


def _clusters(im, colors=10):
    small = im.convert("RGB").resize((160, 160), BOX)
    q = small.quantize(colors=colors, method=MEDIANCUT)
    palette = q.getpalette() or []
    out = []
    for count, idx in (q.getcolors() or []):
        r, g, b = palette[idx * 3: idx * 3 + 3]
        out.append((count, (r, g, b)))
    return out


def sample_color(im, mode="auto", saturation=1.0, brightness=1.0):
    """Read the plate colour out of the photograph."""
    rgb_im = im.convert("RGB")

    if mode in ("sky", "top", "ground", "bottom", "average"):
        w, h = rgb_im.size
        if mode in ("sky", "top"):
            band = rgb_im.crop((0, 0, w, max(1, int(h * 0.22))))
        elif mode in ("ground", "bottom"):
            band = rgb_im.crop((0, int(h * 0.75), w, h))
        else:
            band = rgb_im
        base = tuple(ImageStat.Stat(band.resize((60, 60), BOX)).mean[:3])
        return _shift(base, saturation, brightness)

    clusters = _clusters(rgb_im)
    if not clusters:
        return _shift((128, 128, 128), saturation, brightness)

    total = sum(c for c, _ in clusters) or 1
    best, best_score = clusters[0][1], -1.0
    for count, rgb in clusters:
        _, light, sat = colorsys.rgb_to_hls(*[c / 255.0 for c in rgb])
        share = count / total
        mid = 1.0 - min(1.0, abs(light - 0.52) / 0.46)
        score = (share ** 0.55) * (0.30 + sat) * (0.35 + mid)
        if score > best_score:
            best, best_score = rgb, score

    if mode == "photo":
        return _shift(best, saturation, brightness)

    # auto: keep the hue, clean saturation and value up for a flat print colour
    h, l, s = colorsys.rgb_to_hls(*[c / 255.0 for c in best])
    s = min(0.95, max(0.62, s)) * saturation
    v = min(0.62, max(0.34, l)) * brightness
    r, g, b = colorsys.hls_to_rgb(h, min(1.0, max(0.0, v)), min(1.0, max(0.0, s)))
    return (int(r * 255), int(g * 255), int(b * 255))


def auto_ink(panel_rgb):
    return (255, 255, 255, 255) if luminance(panel_rgb) < 0.55 else (18, 18, 18, 255)


def parse_ratio(value):
    if ":" in str(value):
        a, b = str(value).split(":", 1)
        return float(a) / float(b)
    return float(value)


# --------------------------------------------------------------------------- #
# composition
# --------------------------------------------------------------------------- #
def compose(image_path, zh, en, out_path, preset=DEFAULT_PRESET, width=1200,
            ratio="3:4", panel=GEO["panel"], panel_pos="bottom",
            color_mode="auto", panel_color=None, ink="auto",
            saturation=1.0, brightness=1.0, focus=0.5,
            zh_font=None, en_font=None, quality=95, verbose=False):
    if preset not in PRESETS:
        sys.exit("Unknown preset %r. Available: %s" % (preset, ", ".join(sorted(PRESETS))))
    if panel_pos not in ("bottom", "top"):
        sys.exit("--panel-pos must be bottom or top")

    P = PRESETS[preset]
    zh_path = find_font(P["zh_fonts"], zh_font)
    en_path = find_font(P["en_fonts"], en_font)

    src = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")
    W = int(width)
    H = int(round(W / parse_ratio(ratio)))
    panel_h = int(round(H * panel))
    photo_h = H - panel_h

    plate = hex_rgb(panel_color)[:3] if panel_color else \
        sample_color(src, mode=color_mode, saturation=saturation, brightness=brightness)
    ink_rgb = hex_rgb(ink) if ink and ink.lower() != "auto" else auto_ink(plate)

    card = Image.new("RGB", (W, H), plate)

    scale = max(W / src.width, photo_h / src.height)
    photo = ImageOps.fit(src, (W, max(photo_h, 1)), RESAMPLE, centering=(0.5, float(focus)))
    if scale >= 1.02:
        photo = photo.filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=3))
    photo_top = panel_h if panel_pos == "top" else 0
    card.paste(photo, (0, photo_top))

    plate_top = 0 if panel_pos == "top" else photo_h

    # ---- captions -------------------------------------------------------- #
    max_w = GEO["max_w"] * W
    zh_lines, en_lines = split_text(zh), split_text(en)

    zh_size = None
    blocks = []
    if zh_lines:
        zh_size = fit_size(max(zh_lines, key=len), zh_path, P["zh_target"] * W,
                           0.026 * W, 0.062 * W, P["zh_track"])
        layers = [render_line(l, zh_path, zh_size, P["zh_track"], ink_rgb, max_w) for l in zh_lines]
        blocks.append((layers, int(round(GEO["zh_gap"] * zh_size))))
    if en_lines:
        if zh_size:
            en_size = zh_size * P["en_ratio"]
        else:
            en_size = fit_size(max(en_lines, key=len), en_path, 0.30 * W,
                               0.013 * W, 0.034 * W, P["en_track"])
        layers = [render_line(l, en_path, en_size, P["en_track"], ink_rgb, max_w) for l in en_lines]
        blocks.append((layers, int(round(0.30 * en_size))))

    if blocks:
        heights = [sum(l.size[1] for l in ls) + g * (len(ls) - 1) for ls, g in blocks]
        gap_between = int(round(GEO["block_gap"] * (zh_size or 24)))
        total = sum(heights) + gap_between * (len(blocks) - 1)
        # keep the block inside the plate even with many lines
        total = min(total, panel_h * 0.86)
        y = plate_top + panel_h * GEO["text_center"] - total / 2

        cursor = y
        for i, (layers, g) in enumerate(blocks):
            for l in layers:
                card.paste(l, (round((W - l.size[0]) / 2), round(cursor)), l)
                cursor += l.size[1] + g
            if i != len(blocks) - 1:
                cursor += gap_between - (g if layers else 0)

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    if out_path.lower().endswith((".jpg", ".jpeg")):
        card.save(out_path, "JPEG", quality=quality, subsampling=0)
    else:
        card.save(out_path, "PNG")

    if verbose:
        print("plate %s  ink %s  panel %.1f%%  canvas %dx%d"
              % (rgb_hex(plate), rgb_hex(ink_rgb[:3]), panel * 100, W, H))
    return out_path


def main():
    ap = argparse.ArgumentParser(
        description="Compose a photo card: photograph on top, colour plate with a bilingual poem below.")
    ap.add_argument("--image", help="source photograph")
    ap.add_argument("--zh", help="Chinese line; use | to force a line break")
    ap.add_argument("--en", help="English line; use | to force a line break")
    ap.add_argument("--out", help="output path (.png or .jpg)")
    ap.add_argument("--preset", default=DEFAULT_PRESET, help="type preset: " + ", ".join(sorted(PRESETS)))
    ap.add_argument("--width", type=int, default=1200, help="canvas width in px")
    ap.add_argument("--ratio", default="3:4", help="canvas ratio, e.g. 3:4, 4:5, 9:16, 1:1")
    ap.add_argument("--panel", type=float, default=GEO["panel"], help="plate height as a fraction of the canvas")
    ap.add_argument("--panel-pos", default="bottom", choices=["bottom", "top"], help="which side the plate sits on")
    ap.add_argument("--color-mode", default="auto",
                    choices=["auto", "photo", "average", "sky", "top", "ground", "bottom"],
                    help="how the plate colour is read from the photo")
    ap.add_argument("--panel-color", help="manual plate colour, e.g. #ED3302")
    ap.add_argument("--ink", default="auto", help="text colour: auto or #RRGGBB")
    ap.add_argument("--saturation", type=float, default=1.0, help="plate saturation multiplier")
    ap.add_argument("--brightness", type=float, default=1.0, help="plate brightness multiplier")
    ap.add_argument("--focus", type=float, default=0.5, help="vertical crop focus, 0=top 1=bottom")
    ap.add_argument("--zh-font", help="override the Chinese font file")
    ap.add_argument("--en-font", help="override the English font file")
    ap.add_argument("--quality", type=int, default=95, help="JPEG quality")
    ap.add_argument("--list-presets", action="store_true", help="print presets and exit")
    ap.add_argument("--spec", help="JSON file with a list of cards for batch rendering")
    args = ap.parse_args()

    if args.list_presets:
        for name in sorted(PRESETS):
            print("%-6s zh=%-18s en=%s" % (name, PRESETS[name]["zh_fonts"][0], PRESETS[name]["en_fonts"][0]))
        return

    if args.spec:
        with open(args.spec, "r", encoding="utf-8") as f:
            cards = json.load(f)
        if isinstance(cards, dict):
            cards = [cards]
        for i, c in enumerate(cards, 1):
            path = compose(
                c["image"], c.get("zh", ""), c.get("en", ""), c["out"],
                preset=c.get("preset", args.preset),
                width=int(c.get("width", args.width)),
                ratio=c.get("ratio", args.ratio),
                panel=float(c.get("panel", args.panel)),
                panel_pos=c.get("panel_pos", args.panel_pos),
                color_mode=c.get("color_mode", args.color_mode),
                panel_color=c.get("panel_color", args.panel_color),
                ink=c.get("ink", args.ink),
                saturation=float(c.get("saturation", args.saturation)),
                brightness=float(c.get("brightness", args.brightness)),
                focus=float(c.get("focus", args.focus)),
                zh_font=c.get("zh_font", args.zh_font),
                en_font=c.get("en_font", args.en_font),
                verbose=True,
            )
            print("[%d/%d] %s" % (i, len(cards), path))
        return

    missing = [k for k in ("image", "out") if not getattr(args, k)]
    if missing:
        sys.exit("Missing required argument(s): " + ", ".join("--" + m for m in missing))

    print(compose(
        args.image, args.zh or "", args.en or "", args.out,
        preset=args.preset, width=args.width, ratio=args.ratio,
        panel=args.panel, panel_pos=args.panel_pos, color_mode=args.color_mode,
        panel_color=args.panel_color, ink=args.ink,
        saturation=args.saturation, brightness=args.brightness, focus=args.focus,
        zh_font=args.zh_font, en_font=args.en_font, quality=args.quality, verbose=True,
    ))


if __name__ == "__main__":
    main()