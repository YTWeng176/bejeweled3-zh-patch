# -*- coding: utf-8 -*-
"""把扁平命名的图片写回 pak。

和 ``export.py`` 互为逆操作：``images_1200_poker_score board_.gif``
还原成 ``images\\1200\\poker\\score board_.gif``。

用法::

    python repack.py 原版.pak 图片目录 输出.pak
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bejpak import Pak  # noqa: E402

EXTS = ("*.jp2", "*.gif")


def unflatten(fn: str) -> str:
    base, ext = os.path.splitext(fn)
    parts = base.split("_", 3)
    if len(parts) != 4 or parts[0] != "images":
        raise ValueError(f"文件名不符合 images_<res>_<dir>_<name> 规则：{fn}")
    _, res, sub, name = parts
    return f"images\\{res}\\{sub}\\{name}{ext}".lower()


def main() -> int:
    ap = argparse.ArgumentParser(description="把图片写回 pak")
    ap.add_argument("base")
    ap.add_argument("imgdir")
    ap.add_argument("out")
    args = ap.parse_args()

    todo = {}
    for pat in EXTS:
        for p in sorted(glob.glob(os.path.join(args.imgdir, pat))):
            todo[unflatten(os.path.basename(p))] = p

    pak = Pak.read(args.base)
    hit, miss = 0, []
    for key, path in todo.items():
        with open(path, "rb") as f:
            data = f.read()
        if pak.set(key, data):
            hit += 1
        else:
            miss.append(key)

    size = pak.save(args.out)
    print(f"replaced={hit}  missed={len(miss)}  entries={len(pak)}  out={size:,} bytes")
    for m in miss:
        print("  [miss] " + m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
