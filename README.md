# photo-poem-plate

把一张照片做成 **色块诗卡**：上半部分是铺满画面的原图，下半部分是从照片里取色得到的**纯色块**，色块中间放一句中文诗和它的英文翻译。文字黑白灰自动判断，永远看得清。

一个给 AI Agent 用的 Skill（技能包）：`SKILL.md` 教 Agent 怎么读图、怎么取色、怎么写这两行字；`scripts/compose.py` 负责确定性出图——原图不被重绘，文字不会糊。

![示例](examples/example-reed-plate.jpg)

> 示例由本仓库脚本渲染。照片是逆光的芦苇，脚本自动取到 `#D1863D` 作为底色，判断出用白字。

## 它解决什么问题

"照片 + 一块颜色 + 两行字"看起来简单，但每次都要重新决定：底色取哪个颜色？这块颜色跟照片配不配？字该白还是该黑？字多大、放哪儿？

这里的做法是：**颜色从照片里算，版面由代码排，文字由 Agent 写**。

- 取色：把照片量化成 10 个颜色簇，按「面积 × 饱和度 × 中间调」打分选出主色，再把饱和度和明度夹到适合印刷的区间，得到一块"像颜料"的纯色，而不是随便一个像素。
- 配色校验：底色算出来之后，按相对亮度决定白字还是黑字（阈值 0.55），避免出现"浅底白字"这种一眼废的卡片。
- 版式：画布 3:4，色块占 43.5%，文字块在色块里双向居中。这几个数字是从参考卡片上量出来的，`references/layout.md` 里写了来历。

## 版式

| 区域 | 内容 | 占比 |
|---|---|---|
| 上 | 用户原图，铺满裁切（不裁掉语义，只裁掉多余边缘） | 56.5% |
| 下 | 纯色块，颜色取自照片 | 43.5% |
| 色块内 | 中文诗句 + 英文翻译，居中 | — |

整张卡片没有白边，照片贴三条边，色块贴三条边。

## 安装

把整个目录放进技能目录即可：

```bash
git clone https://github.com/<your-name>/photo-poem-plate.git
cp -r photo-poem-plate ~/workspace/.user_skills/
```

依赖只有一个 Pillow：

```bash
python -m pip install --upgrade pillow
```

中文字体和一款英文字体需要系统里已有，Windows 自带即可；macOS / Linux 的字体对照与回退见 `references/type.md`。

## 用法

```bash
python scripts/compose.py \
  --image photo.jpg \
  --zh "一片毛茸茸的阳光" \
  --en "A stretch of fluffy sunlight" \
  --out card.png
```

| 参数 | 作用 |
|---|---|
| `--ratio 3:4 / 4:5 / 9:16 / 1:1` | 画布比例 |
| `--width 1800` | 画布宽度，其余等比放大 |
| `--panel 0.5` | 色块占画面高度（默认 0.435） |
| `--panel-pos top` | 色块放到上面、照片放下面 |
| `--focus 0.35` | 照片纵向裁切位置（0=保头，1=保脚） |
| `--color-mode auto/photo/average/sky/ground` | 底色怎么取 |
| `--panel-color "#ED3302"` | 手动指定底色 |
| `--saturation 1.15` / `--brightness 0.92` | 底色的饱和度 / 明度微调 |
| `--preset plate/serif/kai` | 字体搭配 |
| `--ink auto` / `--ink "#FFFFFF"` | 文字颜色 |
| `--zh "上半句\|下半句"` | `\|` 强制换行，`--en` 同理 |
| `--spec cards.json` | 批量出图 |

批量示例：

```json
[
  {"image": "a.jpg", "zh": "窗外一整个夏天", "en": "A whole summer outside the window", "out": "a.png", "preset": "serif"},
  {"image": "b.jpg", "zh": "风把草穗吹成一片阳光", "en": "the wind turns reeds into sunlight", "out": "b.png", "color_mode": "sky"}
]
```

## 三种字体气质

| 预设 | 中文 | 英文 | 适合 |
|---|---|---|---|
| `plate` | 微软雅黑 Bold | Segoe UI Light | 街拍、纪实、天气，最接近参考卡片 |
| `serif` | 华文中宋 | Georgia Italic | 建筑、静物、室内，偏杂志感 |
| `kai` | 华文楷体 | Edwardian Script | 乡野、花、食物，手写感 |

## 目录结构

```
photo-poem-plate/
├── SKILL.md                  # Agent 执行说明：读图、取色、写句、质检
├── scripts/compose.py        # 确定性排版与取色脚本
├── references/
│   ├── color.md              # 取色算法与调法
│   ├── layout.md             # 版式数字的来源
│   └── type.md               # 字体栈与跨平台回退
└── examples/
```

## English

A Skill that turns one photo into a vertical card: the photograph in full bleed on top, a flat colour plate underneath holding a poetic Chinese line and its English translation. The plate colour is quantised out of the photo itself (dominant cluster, print-clamped), and the ink flips between white and near-black by measured luminance. Layout is composed in code with Pillow, so the photo is never redrawn and the type is real type.

```bash
python scripts/compose.py --image photo.jpg --zh "一片毛茸茸的阳光" \
  --en "A stretch of fluffy sunlight" --out card.png
```

## License

MIT