# -*- coding: utf-8 -*-
"""把本地目录树里的文件按相对路径替换进 pak。

这是本项目最常用的一步：只改 pak 里已存在的条目，不新增、不删除，
所以文件表结构完全不动，游戏兼容性最好。

用法::

    python inject.py 原版.pak  补丁目录/  输出.pak
    python inject.py 原版.pak  补丁目录/  输出.pak --only properties --only fonts
    python inject.py 原版.pak  补丁目录/  输出.pak --strict

目录里的相对路径要用 Windows 反斜杠风格对应 pak 内部路径，例如::

    补丁目录/properties/quest.cfg        -> properties\\quest.cfg
    补丁目录/fonts/msyh.cfw2             -> fonts\\msyh.cfw2
    补丁目录/images/1200/ingameui/x.jp2  -> images\\1200\\ingameui\\x.jp2
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bejpak import Pak  # noqa: E402


def walk_files(root: str):
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "\\")
            yield rel, full


def main() -> int:
    ap = argparse.ArgumentParser(description="按路径替换 pak 内的文件")
    ap.add_argument("base", help="基础 pak（一般是游戏原版）")
    ap.add_argument("overlay", help="补丁目录")
    ap.add_argument("out", help="输出 pak")
    ap.add_argument("--only", action="append", default=[],
                    help="只处理以该前缀开头的路径，可重复")
    ap.add_argument("--strict", action="store_true",
                    help="有文件在 pak 里找不到时报错退出")
    args = ap.parse_args()

    pak = Pak.read(args.base)
    prefixes = tuple(p.lower() for p in args.only)

    hit, miss = 0, []
    for rel, full in sorted(walk_files(args.overlay)):
        key = rel.lower()
        if prefixes and not key.startswith(prefixes):
            continue
        with open(full, "rb") as f:
            data = f.read()
        if pak.set(rel, data):
            hit += 1
        else:
            miss.append(rel)

    if miss:
        print(f"[warn] {len(miss)} 个文件在 pak 里不存在：")
        for m in miss[:20]:
            print("       " + m)
        if len(miss) > 20:
            print(f"       ... 还有 {len(miss) - 20} 个")
        if args.strict:
            return 2

    size = pak.save(args.out)
    print(f"replaced={hit}  missed={len(miss)}  entries={len(pak)}  out={size:,} bytes")
    return 0 if not miss or not args.strict else 2


if __name__ == "__main__":
    raise SystemExit(main())
