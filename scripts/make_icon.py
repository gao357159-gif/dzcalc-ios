#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成测试用 App 图标（1024×1024，无 alpha），并导出 iOS AppIcon.appiconset。

在本机跑一次即可，产物提交进仓库；CI 只做拷贝，不需要 Pillow/字体。

    python scripts/make_icon.py
"""
from __future__ import annotations

import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 4  # 超采样倍数，先画 4096 再缩到 1024
W = 1024 * S
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TOP = (46, 140, 255)
BOT = (8, 72, 189)
SCREEN_TOP = (125, 138, 127)
SCREEN_BOT = (77, 90, 80)
AMBER = (226, 135, 60)
TEAL = (127, 180, 164)
BLUE = (109, 159, 196)
GREY = (185, 185, 185)


def sc(v: float) -> int:
    return int(round(v * S))


def rrect(draw, box, radius, fill):
    draw.rounded_rectangle([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
                           radius=sc(radius), fill=fill)


def vertical_gradient(box, top, bot):
    x0, y0, x1, y1 = (int(sc(v)) for v in box)
    h = max(1, y1 - y0)
    t = np.linspace(0.0, 1.0, h)[:, None, None]
    arr = (np.array(top) * (1 - t) + np.array(bot) * t).astype(np.uint8)
    arr = np.repeat(arr, max(1, x1 - x0), axis=1)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def main() -> int:
    # 背景渐变
    t = np.linspace(0.0, 1.0, W)[:, None, None]
    arr = (np.array(TOP) * (1 - t) + np.array(BOT) * t).astype(np.uint8)
    arr = np.repeat(arr, W, axis=1)
    img = Image.fromarray(arr, "RGB").convert("RGBA")

    # 计算器投影
    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    rrect(ImageDraw.Draw(shadow), (182, 158, 842, 918), 104, (0, 0, 0, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(sc(26)))
    img = Image.alpha_composite(img, shadow)

    # 机身
    body = vertical_gradient((182, 132, 842, 892), (253, 253, 253), (214, 214, 214))
    bmask = Image.new("L", body.size, 0)
    ImageDraw.Draw(bmask).rounded_rectangle(
        [0, 0, body.size[0] - 1, body.size[1] - 1], radius=sc(104), fill=255)
    img.paste(body, (sc(182), sc(132)), bmask)
    ImageDraw.Draw(img).rounded_rectangle(
        [sc(182), sc(132), sc(842), sc(892)], radius=sc(104), outline=(150, 150, 150, 90), width=sc(2))

    # 屏幕
    screen = vertical_gradient((212, 162, 812, 352), SCREEN_TOP, SCREEN_BOT)
    smask = Image.new("L", screen.size, 0)
    ImageDraw.Draw(smask).rounded_rectangle(
        [0, 0, screen.size[0] - 1, screen.size[1] - 1], radius=sc(26), fill=255)
    img.paste(screen, (sc(212), sc(162)), smask)

    # 屏幕文字：丁真
    font_path = r"C:\Windows\Fonts\msyhbd.ttc"
    if not os.path.exists(font_path):
        font_path = r"C:\Windows\Fonts\msyh.ttc"
    if os.path.exists(font_path):
        font = ImageFont.truetype(font_path, sc(132))
        ImageDraw.Draw(img).text((sc(512), sc(257)), "丁真",
                                 font=font, fill=(238, 242, 236), anchor="mm")

    # 按键 3 列 × 4 行
    d = ImageDraw.Draw(img)
    area_x0, area_x1 = 212, 812
    area_y0, area_y1 = 386, 862
    gap = 26
    kw = (area_x1 - area_x0 - 2 * gap) / 3
    kh = (area_y1 - area_y0 - 3 * gap) / 4
    colors = [AMBER, TEAL, BLUE] + [GREY] * 9
    for r in range(4):
        for c in range(3):
            x0 = area_x0 + c * (kw + gap)
            y0 = area_y0 + r * (kh + gap)
            rrect(d, (x0, y0, x0 + kw, y0 + kh), 24, colors[r * 3 + c] + (255,))

    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    icon_path = os.path.join(ROOT, "resources", "icon.png")
    os.makedirs(os.path.dirname(icon_path), exist_ok=True)
    out.save(icon_path, "PNG", optimize=True)
    print(f"icon: {icon_path}  mode={out.mode}  size={out.size}")

    # iOS AppIcon.appiconset
    set_dir = os.path.join(ROOT, "resources", "ios-icons", "AppIcon.appiconset")
    os.makedirs(set_dir, exist_ok=True)
    for name in os.listdir(set_dir):
        os.remove(os.path.join(set_dir, name))

    iphone = [
        ("20x20", "2x", 40), ("20x20", "3x", 60),
        ("29x29", "2x", 58), ("29x29", "3x", 87),
        ("40x40", "2x", 80), ("40x40", "3x", 120),
        ("60x60", "2x", 120), ("60x60", "3x", 180),
    ]
    images = []
    for size, scale, px in iphone:
        fn = f"AppIcon-{size.replace('x', 'x')}@{scale}.png"
        out.resize((px, px), Image.LANCZOS).save(os.path.join(set_dir, fn), "PNG", optimize=True)
        images.append({"size": size, "idiom": "iphone", "filename": fn, "scale": scale})

    fn = "AppIcon-1024.png"
    out.resize((1024, 1024), Image.LANCZOS).save(os.path.join(set_dir, fn), "PNG", optimize=True)
    images.append({"size": "1024x1024", "idiom": "ios-marketing", "filename": fn, "scale": "1x"})

    with open(os.path.join(set_dir, "Contents.json"), "w", encoding="utf-8") as f:
        json.dump({"images": images, "info": {"author": "xcode", "version": 1}}, f, indent=2)
    print(f"iconset: {set_dir}  ({len(images)} 张)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
