# -*- coding: utf-8 -*-
"""矩形区域扩散填充：从四周已知像素向内逐层平均，保留渐变。"""
import numpy as np
from PIL import Image


def shift(a, dy, dx):
    out = np.roll(np.roll(a, dy, axis=0), dx, axis=1)
    if dy > 0: out[:dy] = 0
    elif dy < 0: out[dy:] = 0
    if dx > 0: out[:, :dx] = 0
    elif dx < 0: out[:, dx:] = 0
    return out


def fill_box(im, box, extra=0):
    """把 box 内像素用四周扩散填补；box 外的黑色背景保持原样。"""
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    h, w = a.shape[:2]
    orig = a.copy()
    solid = orig.max(axis=2) > 10        # 按钮实体（非黑色背景）
    x0, y0, x1, y1 = box
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(w, x1); y1 = min(h, y1)
    mask = np.zeros((h, w), bool)
    mask[y0:y1, x0:x1] = True
    known = ~mask
    if not known.any():
        return im
    a = np.where(mask[:, :, None], 0.0, a)
    rounds = 0
    while mask.any() and rounds < 400:
        acc = np.zeros_like(a)
        cnt = np.zeros((h, w), np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                k = shift(known.astype(np.float32), dy, dx)
                v = shift(a, dy, dx)
                acc += v * k[:, :, None]
                cnt += k
        frontier = mask & (cnt > 0)
        if not frontier.any():
            break
        c = cnt[frontier][:, None]
        a[frontier] = acc[frontier] / c
        known |= frontier
        mask &= ~frontier
        rounds += 1
    a = np.where(solid[:, :, None], a, orig)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
