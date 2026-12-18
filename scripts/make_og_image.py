#!/usr/bin/env python3
"""生成网站社交分享卡片 static/img/og-cover.jpg（1200x630）

用法:
    python3 scripts/make_og_image.py

改文案 / 配色时修改下方常量后重新运行即可。
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "static" / "img" / "og-cover.jpg"

W, H = 1200, 630

BG_TOP = (11, 18, 32)        # #0b1220
BG_BOTTOM = (24, 38, 64)     # #182640
ACCENT = (99, 179, 237)      # #63b3ed
TEXT = (237, 242, 247)       # #edf2f7
SUBTEXT = (203, 213, 224)    # #cbd5e0
MUTED = (148, 163, 184)      # #94a3b8

NAME = "Zhuang Yan"
TITLE = "Senior AI-Powered Full-Stack Engineer"
CHIPS = ["Python", "Cloud-Native", "LLM"]
SITE = "www.zhuangyan.cn"
FOOTNOTE = "writing since 2015"

FONT_BOLD = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"
FONT_MONO = "/usr/share/fonts/liberation/LiberationMono-Regular.ttf"


def vertical_gradient(size, top, bottom):
    """竖直线性渐变背景"""
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    for y in range(size[1]):
        t = y / (size[1] - 1)
        c = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom))
        d.line([(0, y), (size[0], y)], fill=c)
    return img


def draw_grid(img):
    """低对比度网格，增加技术感"""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    step = 44
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 10))
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 10))
    img.alpha_composite(overlay)


def draw_code_glyph(img):
    """右上角低透明度 </> 装饰"""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    f = ImageFont.truetype(FONT_MONO, 150)
    d.text((1120, 40), "</>", font=f, anchor="ra", fill=ACCENT + (36,))
    img.alpha_composite(overlay)


def draw_chips(img, draw, font):
    x, y = 132, 366
    h, gap, pad = 56, 16, 28
    for chip in CHIPS:
        bbox = draw.textbbox((0, 0), chip, font=font)
        tw = bbox[2] - bbox[0]
        w = tw + 2 * pad
        draw.rounded_rectangle(
            [x, y, x + w, y + h], radius=h // 2, outline=ACCENT, width=2
        )
        draw.text((x + w / 2, y + h / 2 - 1), chip, font=font, anchor="mm",
                  fill=ACCENT)
        x += w + gap


def main():
    img = vertical_gradient((W, H), BG_TOP, BG_BOTTOM).convert("RGBA")
    draw_grid(img)
    draw_code_glyph(img)

    d = ImageDraw.Draw(img)

    # 左侧强调竖线
    d.rounded_rectangle([92, 148, 100, 330], radius=4, fill=ACCENT)

    name_font = ImageFont.truetype(FONT_BOLD, 86)
    title_font = ImageFont.truetype(FONT_REG, 33)
    chip_font = ImageFont.truetype(FONT_BOLD, 24)
    small_mono = ImageFont.truetype(FONT_MONO, 22)
    small_reg = ImageFont.truetype(FONT_REG, 21)

    d.text((132, 138), NAME, font=name_font, fill=TEXT)
    d.text((136, 272), TITLE, font=title_font, fill=SUBTEXT)

    draw_chips(img, d, chip_font)

    # 底部信息栏
    d.line([(132, 520), (1068, 520)], fill=(255, 255, 255, 22), width=1)
    d.text((132, 552), SITE, font=small_mono, fill=MUTED)
    d.text((1068, 555), FOOTNOTE, font=small_reg, anchor="ra", fill=MUTED)

    img.convert("RGB").save(OUT, "JPEG", quality=90, optimize=True,
                            progressive=True)
    print(f"saved {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
