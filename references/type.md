# Type presets and font stacks

Each preset pairs a Chinese face with a Latin face and fixes tracking plus the English-to-Chinese size ratio. The first font file that exists on the machine wins.

## `plate` — the reference look

- zh: `msyhbd.ttc` (微软雅黑 Bold), `Dengb.ttf` (等线 Bold), `PingFang.ttc` (苹方 Semibold), `NotoSansSC-VF.ttf`, `simhei.ttf`
- en: `segoeuil.ttf` (Segoe UI Light), `segoeui.ttf`, `calibril.ttf`, `PingFang.ttc`, `arial.ttf`
- tracking zh 0.10 em, en 0.06 em, `en_ratio` 0.54

Heavy sans Chinese over light sans Latin, wide tracking. Use for documentary photos, streets, cities, weather, anything where the image is the story.

## `serif` — editorial

- zh: `STZHONGS.TTF` (华文中宋), `simsunb.ttf` (宋体 Bold), `NotoSerifSC-VF.ttf`, `Songti.ttc`, `simsun.ttc`
- en: `georgiai.ttf` (Georgia Italic), `palai.ttf` (Palatino Italic), `constani.ttf`, `timesi.ttf`
- tracking zh 0.06 em, en 0.03 em, `en_ratio` 0.56

Quieter and more literary. Use for architecture, still life, interiors, museum-like subjects.

## `kai` — handwritten

- zh: `STKAITI.TTF` (华文楷体), `simkai.ttf`, `Kaiti.ttc`, `STXINGKA.TTF` (行楷, a stronger brush)
- en: `ITCEDSCR.TTF` (Edwardian Script), `PALSCRI.TTF` (Palace Script), `segoeuil.ttf` fallback
- tracking zh 0.04 em, en 0.00 em, `en_ratio` 0.66

Soft, personal. Use for rural scenes, flowers, food, anything that wants a handwritten note.

## Font directories searched

`%WINDIR%\Fonts`, `%LOCALAPPDATA%\Microsoft\Windows\Fonts`, `/System/Library/Fonts`, `/System/Library/Fonts/Supplemental`, `/Library/Fonts`, `~/Library/Fonts`, `/usr/share/fonts`, `/usr/local/share/fonts`, `~/.fonts`, `~/.local/share/fonts`. A bare filename passed to `--zh-font` / `--en-font` is resolved through the same list.

## Cross-platform

- **macOS**: `PingFang.ttc`, `Songti.ttc`, `Kaiti.ttc`, `Baoli.ttc` cover the Chinese side; `Georgia Italic` and `Apple Chancery` cover the Latin side. Presets already list them.
- **Linux**: install `fonts-noto-cjk` for Chinese and `fonts-liberation` or `fonts-urw-base35` for Latin. `Noto Sans SC` and `Noto Serif SC` map to `plate` and `serif`; for `kai`, pass a real Kai face explicitly — there is no reliable default.
- If a Chinese face is missing entirely, the script exits with the candidate list rather than silently rendering boxes. Fix the font; do not switch the text to English to work around it.

## Sizing behaviour

- Chinese size is solved from `zh_target × width`, clamped to 0.026–0.062 W, so a short line never explodes and a long one never overflows.
- English size is `zh_size × en_ratio`, then shrunk further if the line would cross the 0.82 W cap.
- Vertical rhythm: 0.55 em between Chinese lines, 1.00 em between the Chinese and English blocks. Both scale with the Chinese em, so the type hierarchy holds at any canvas width.