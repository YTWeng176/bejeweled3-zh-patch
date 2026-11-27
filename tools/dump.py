# -*- coding: utf-8 -*-
"""查看 / 导出 pak 内容。

用法::

    python dump.py info    main.pak
    python dump.py list    main.pak [--filter properties]
    python dump.py extract main.pak outdir [--filter properties\\]
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bejpak import Pak  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="PopCap PAK 查看工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="概要信息")
    p_info.add_argument("pak")

    p_list = sub.add_parser("list", help="列出条目")
    p_list.add_argument("pak")
    p_list.add_argument("--filter", default="", help="只显示路径包含该子串的条目")

    p_ex = sub.add_parser("extract", help="导出到目录")
    p_ex.add_argument("pak")
    p_ex.add_argument("outdir")
    p_ex.add_argument("--filter", default="", help="只导出路径包含该子串的条目")

    args = ap.parse_args()
    pak = Pak.read(args.pak)

    if args.cmd == "info":
        total = sum(len(e.data) for e in pak.entries)
        print(f"version : {pak.version}")
        print(f"entries : {len(pak.entries)}")
        print(f"payload : {total:,} bytes")
        print(f"file    : {os.path.getsize(args.pak):,} bytes")
        sizes = sorted(pak.entries, key=lambda e: -len(e.data))[:10]
        print("\n最大的 10 个条目：")
        for e in sizes:
            print(f"  {len(e.data):>10,}  {e.name}")

    elif args.cmd == "list":
        needle = args.filter.lower()
        for e in pak.entries:
            if needle and needle not in e.name.lower():
                continue
            print(f"{len(e.data):>10,}  {e.name}")

    elif args.cmd == "extract":
        needle = args.filter.lower()
        n = 0
        for e in pak.entries:
            if needle and needle not in e.name.lower():
                continue
            dst = os.path.join(args.outdir, e.name.replace("\\", os.sep))
            os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
            with open(dst, "wb") as f:
                f.write(e.data)
            n += 1
        print(f"导出 {n} 个文件到 {args.outdir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
