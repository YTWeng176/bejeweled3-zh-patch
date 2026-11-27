# -*- coding: utf-8 -*-
"""把 pak 里的图片素材导出成扁平文件名，便于批量处理。

pak 内路径 ``images\\1200\\ingameui\\hint button quest.jp2``
导出为 ``images_1200_ingameui_hint button quest.jp2``，
这样 ``buttons.py`` 和 ``repack.py`` 只靠文件名就能还原路径。

用法::

    python export.py 原版.pak 导出目录
    python export.py 原版.pak 导出目录 --filter poker --sizes 1200
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bejpak import Pak  # noqa: E402

EXTS = (".jp2", ".gif")


def flatten(name: str) -> str | None:
    """images\\1200\\ingameui\\hint button quest.jp2 -> images_1200_ingameui_hint button quest.jp2"""
    low = name.lower().replace("/", "\\")
    if not low.startswith("images\\"):
        return None
    return low.replace("\\", "_")


def main() -> int:
    ap = argparse.ArgumentParser(description="导出 pak 内的图片素材")
    ap.add_argument("pak")
    ap.add_argument("outdir")
    ap.add_argument("--filter", default="", help="只导出路径包含该子串的条目")
    ap.add_argument("--sizes", default="1200,768,600", help="分辨率前缀，逗号分隔")
    args = ap.parse_args()

    sizes = tuple(s.strip() + "\\" for s in args.sizes.split(","))
    needle = args.filter.lower()
    os.makedirs(args.outdir, exist_ok=True)

    pak = Pak.read(args.pak)
    n = 0
    for e in pak:
        low = e.name.lower().replace("/", "\\")
        if not low.endswith(EXTS):
            continue
        if needle and needle not in low:
            continue
        flat = flatten(e.name)
        if flat is None or not any(("images\\" + s) in low for s in sizes):
            continue
        with open(os.path.join(args.outdir, flat), "wb") as f:
            f.write(e.data)
        n += 1

    print(f"导出 {n} 个图片到 {args.outdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
