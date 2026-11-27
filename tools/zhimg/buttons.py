# -*- coding: utf-8 -*-
"""重绘烧在图片里的英文按钮文字。

为什么需要这一步：界面文案分两类，``default.xml`` 里的是文本，
可以直接换；而按钮上的 HELP / MENU / RESET / BACK、Poker 模式的
计分表，是**直接烧进精灵图**的像素，只能在图上擦掉再重画。

坐标全部是 1200 档（最大分辨率）的实测值。768 / 600 两档不单独标定，
而是由 1200 档 LANCZOS 缩放生成——在缩略图上重新检测文字框必然偏差，
结果是英文残留一半，这是踩过的坑。

用法::

    python buttons.py --src 导出目录 --out 输出目录 [--only hint] [--list]
"""
from __future__ import annotations

import argparse
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paint as P  # noqa: E402
from fill import fill_box  # noqa: E402

WHITE = (255, 255, 255)
DARK = (86, 16, 52)       # 战斗内按钮：深酒红描边
CRIMSON = (176, 6, 66)    # 返回按钮第二帧

SIZES = (1200, 768, 600)

# key: (中文, 帧数, 排列, 1200 档单帧宽, 单帧高, 文字框)
# 排列 'h' = 帧横向排布，'v' = 纵向排布
# 帧数必须对：lightning 系列是 3 帧，其余 2 帧。切错帧擦除位置会整体错位。
SPEC = {
    "ingameui_hint button quest":      ("提示", 2, "v", 196, 165, (44, 57, 152, 108)),
    "ingameui_hint button classic":    ("提示", 2, "h", 186, 186, (40, 66, 146, 118)),
    "ingameui_hint button lightning":  ("提示", 3, "v", 168, 167, (45, 57, 132, 96)),
    "ingameui_menu button quest":      ("菜单", 2, "v", 111, 74,  (18, 23, 102, 53)),
    "ingameui_menu button classic":    ("菜单", 2, "h", 104, 105, (19, 29, 85, 64)),
    "ingameui_menu button lightning":  ("菜单", 3, "h", 94, 94,   (17, 18, 78, 58)),
    "ingameui_reset button quest":     ("重置", 2, "v", 113, 74,  (17, 23, 107, 53)),
    "ingameui_reset button lightning": ("重置", 3, "h", 94, 94,   (16, 18, 83, 58)),
    "overworld_back button":           ("返回", 2, "v", 203, 97,  (16, 16, 188, 82)),
}

# Poker 计分板：7 行，从上到下
BOARD_ROWS = ("同花", "四条", "葫芦", "三条", "两对", "同色", "一对")
BOARD_KEY = "poker_score board"


def _name(size: int, key: str) -> str:
    """pak 内路径 -> 导出后的扁平文件名（见 export.py 的命名规则）。"""
    return f"images_{size}_{key}"


def process_button(src: str, out: str, key: str) -> str:
    text, frames, orient, _fw0, _fh0, box = SPEC[key]
    path = os.path.join(src, _name(1200, key) + ".jp2")
    im = Image.open(path).convert("RGB")
    W, H = im.size
    fw, fh = (W // frames, H) if orient == "h" else (W, H // frames)

    out_im = im.copy()
    for k in range(frames):
        ox, oy = (k * fw, 0) if orient == "h" else (0, k * fh)
        fr = im.crop((ox, oy, ox + fw, oy + fh))
        fr = fill_box(fr, box)

        cx = (box[0] + box[2]) // 2
        cy = (box[1] + box[3]) // 2
        bw = box[2] - box[0]
        bh = box[3] - box[1]

        # 返回按钮两帧配色相反：帧0 白字深红边，帧1 深红字白边
        if key == "overworld_back button":
            fill, dark = (WHITE, CRIMSON) if k == 0 else (CRIMSON, WHITE)
        else:
            fill, dark = WHITE, DARK

        fr, _ = P.draw_cn(fr, (cx, cy), text, bw * 0.94, bh * 1.06,
                          fill=fill, dark=dark)
        out_im.paste(fr, (ox, oy))

    out_im.save(os.path.join(out, _name(1200, key) + ".jp2"),
                quality=92, irreversible=True)
    lines = [f"{key:<34} 1200 {W}x{H} ({frames} frames, {orient})"]

    for r in (768, 600):
        nm = _name(r, key)
        target = Image.open(os.path.join(src, nm + ".jp2")).size
        out_im.resize(target, Image.LANCZOS).save(
            os.path.join(out, nm + ".jp2"), quality=92, irreversible=True)
        lines.append(f"{'':<34} {r} {target[0]}x{target[1]} scaled")
    return "\n".join(lines)


def process_board(src: str, out: str) -> list[str]:
    """计分板：7 行等分，逐行擦除左半部分文字后重绘。

    注意 ``poker\\score board`` 这个条目同时存在 ``.jp2`` 和 ``_.gif``，
    而这里的 ``_.gif`` **不是遮罩而是完整彩色图**，会和 jp2 叠加渲染。
    只改 jp2 的话英文会重新盖在中文上面——必须两个都替换。
    """
    path = os.path.join(src, _name(1200, BOARD_KEY) + ".jp2")
    base = Image.open(path).convert("RGB")
    W, H = base.size
    rowh = H / len(BOARD_ROWS)

    out_im = base.copy()
    for i, cn in enumerate(BOARD_ROWS):
        y0, y1 = int(i * rowh), int((i + 1) * rowh)
        fr = out_im.crop((0, y0, W, y1))
        fr = fill_box(fr, (5, 4, 128, max(1, fr.height - 4)))
        fr, _ = P.draw_cn(fr, (10, fr.height // 2), cn,
                          W * 0.60, rowh * 0.62,
                          fill=WHITE, dark=(18, 34, 16), mode="left")
        out_im.paste(fr, (0, y0))

    out_im.save(os.path.join(out, _name(1200, BOARD_KEY) + ".jp2"),
                quality=92, irreversible=True)
    res = [f"{BOARD_KEY:<34} 1200 {W}x{H} (7 rows)"]

    for r in (768, 600):
        nm = _name(r, BOARD_KEY)
        target = Image.open(os.path.join(src, nm + ".jp2")).size
        out_im.resize(target, Image.LANCZOS).save(
            os.path.join(out, nm + ".jp2"), quality=92, irreversible=True)
        res.append(f"{'':<34} {r} {target[0]}x{target[1]} scaled")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="重绘按钮精灵图里的英文")
    ap.add_argument("--src", required=True, help="export.py 导出目录")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--only", default="", help="只处理 key 含该子串的按钮")
    ap.add_argument("--board", action="store_true", help="同时处理 Poker 计分板")
    ap.add_argument("--all", action="store_true", help="处理全部按钮 + 计分板")
    ap.add_argument("--list", action="store_true", help="只列出 SPEC")
    args = ap.parse_args()

    if args.list:
        for k, (cn, fr, o, w, h, box) in SPEC.items():
            print(f"{k:<34} {cn}  frames={fr} {o} {w}x{h} box={box}")
        print(f"{BOARD_KEY:<34} 计分板 / {len(BOARD_ROWS)} 行")
        return 0

    os.makedirs(args.out, exist_ok=True)
    keys = [k for k in SPEC if not args.only or args.only.lower() in k.lower()]
    if args.all:
        args.board = True

    for k in keys:
        print(process_button(args.src, args.out, k))
    if args.board:
        for line in process_board(args.src, args.out):
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
