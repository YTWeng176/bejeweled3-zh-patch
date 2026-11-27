# -*- coding: utf-8 -*-
"""在按钮精灵图上擦除英文并用中文重绘。

字型选微软雅黑 Bold，是因为它和游戏原按钮字（一款无衬线粗体）最接近：
笔画粗细、字面比例都对得上，缩小到 600 档仍能辨认。想换字体可以设
环境变量 ``BJ3_FONT`` 指向任意 .ttf/.ttc。
"""
import os

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

FONT_BD = os.environ.get("BJ3_FONT", r"C:\Windows\Fonts\msyhbd.ttc")
if not os.path.exists(FONT_BD):
    raise FileNotFoundError(
        f"找不到字体 {FONT_BD}，请设置环境变量 BJ3_FONT 指向一个中文字体")


def erase_box(im, box, mode='v'):
    """在 box 内用周边像素插值重建背景。mode='v' 逐列垂直插值，'h' 逐行水平插值。"""
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    h, w = a.shape[:2]
    x0, y0, x1, y1 = box
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(w, x1); y1 = min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return im
    if mode == 'v':
        for x in range(x0, x1):
            top = a[y0 - 1, x].copy() if y0 - 1 >= 0 else None
            bot = a[y1, x].copy() if y1 < h else None
            if top is None and bot is None:
                continue
            if top is None: top = bot
            if bot is None: bot = top
            n = y1 - y0
            for i, y in enumerate(range(y0, y1)):
                t = (i + 1) / (n + 1)
                a[y, x] = top * (1 - t) + bot * t
    else:
        for y in range(y0, y1):
            left = a[y, x0 - 1].copy() if x0 - 1 >= 0 else None
            right = a[y, x1].copy() if x1 < w else None
            if left is None: left = right
            if right is None: right = left
            n = x1 - x0
            for i, x in enumerate(range(x0, x1)):
                t = (i + 1) / (n + 1)
                a[y, x] = left * (1 - t) + right * t
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def metrics(text, size, stroke=0):
    f = ImageFont.truetype(FONT_BD, size)
    bb = f.getbbox(text, stroke_width=stroke)
    return bb, bb[2] - bb[0], bb[3] - bb[1], f


def fit_size(text, max_w, max_h, stroke_ratio=1 / 16):
    """用真实字形包围盒求最大可用字号。"""
    size = min(int(max_h), 160)
    while size > 6:
        st = max(1, int(round(size * stroke_ratio)))
        _, w, h, _ = metrics(text, size, st)
        if w <= max_w and h <= max_h:
            return size
        size -= 1
    return 7


def draw_cn(im, anchor_point, text, max_w, max_h, fill=(255, 255, 255),
            dark=(78, 18, 48), shadow=True, stroke_ratio=1 / 16, mode='center'):
    """写中文：深色描边 + 白色主体 + 柔和阴影。mode='center' 居中，'left' 左对齐。"""
    size = fit_size(text, max_w, max_h, stroke_ratio)
    stroke = max(1, int(round(size * stroke_ratio)))
    bb, w, h, font = metrics(text, size, stroke)
    ax, ay = anchor_point
    if mode == 'center':
        px = int(ax - w / 2)
        py = int(ay - h / 2)
    else:
        px = int(ax)
        py = int(ay - h / 2)
    # 用未加描边的包围盒对齐，避免描边影响居中
    bb0, w0, h0, f0 = metrics(text, size, 0)
    px = px - (bb0[0] - bb[0])
    py = py - (bb0[1] - bb[1])

    out = im.convert('RGBA')
    layer = Image.new('RGBA', out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if shadow:
        sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        off = max(1, size // 20)
        sd.text((px + off, py + off), text, font=font, fill=(26, 0, 14, 120),
                stroke_width=stroke, stroke_fill=(26, 0, 14, 120))
        sh = sh.filter(ImageFilter.GaussianBlur(max(1, size // 20)))
        layer.alpha_composite(sh)
    d.text((px, py), text, font=font, fill=dark + (255,),
           stroke_width=stroke + 1, stroke_fill=dark + (255,))
    d.text((px, py), text, font=font, fill=fill + (255,))
    out.alpha_composite(layer)
    return out.convert('RGB'), (size, stroke, w, h)
