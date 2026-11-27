# -*- coding: utf-8 -*-
"""一键构建汉化 pak。

把三步串起来：字符串表注入 -> 文本/字体整文件替换 -> 图片替换。
每一步都会打印命中数量，任何一步命中数为 0 都说明输入不对，别再往下走。

用法::

    python build.py --base main.pak --patches ../patches --out main.zh.pak
    python build.py --base main.pak --patches ../patches --fonts 字体目录 --images 图片目录 --out main.zh.pak
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bejpak import Pak  # noqa: E402

STRING_FILE = "properties\\default.xml"
RE_STRING = re.compile(r'<String id="(\d+)">(.*?)</String>', re.S)


def apply_strings(pak: Pak, json_path: str) -> tuple[int, int]:
    with open(json_path, encoding="utf-8") as f:
        table = json.load(f)
    # 用裸 utf-8 解码：BOM 会作为 \ufeff 留在字符串开头，写回时原样保留。
    # 用 utf-8-sig 会把 BOM 吃掉，输出就和原文件差 3 字节。
    xml = pak.get(STRING_FILE).decode("utf-8")
    hit = [0]

    def repl(m: re.Match) -> str:
        sid = m.group(1)
        if sid in table:
            hit[0] += 1
            return f'<String id="{sid}">{table[sid]}</String>'
        return m.group(0)

    pak.set(STRING_FILE, RE_STRING.sub(repl, xml).encode("utf-8"))
    return hit[0], len(table)


def apply_dir(pak: Pak, root: str, prefix: str) -> tuple[int, list[str]]:
    """把 root 下的文件按 <prefix>\\<相对路径> 注入 pak。"""
    if not root or not os.path.isdir(root):
        return 0, []
    hit, miss = 0, []
    for dirpath, _d, files in os.walk(root):
        for fn in files:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "\\")
            key = f"{prefix}\\{rel}" if prefix else rel
            with open(full, "rb") as f:
                data = f.read()
            if pak.set(key, data):
                hit += 1
            else:
                miss.append(key)
    return hit, miss


def main() -> int:
    ap = argparse.ArgumentParser(description="构建汉化 pak")
    ap.add_argument("--base", required=True, help="游戏原版 main.pak")
    ap.add_argument("--patches", default=os.path.join(os.path.dirname(__file__), "..", "patches"),
                    help="补丁目录（含 ui_strings.zh.json 与 properties/）")
    ap.add_argument("--fonts", help="字体目录（从官方中文版导出，含 .ttf 位图集与 .cfw2）")
    ap.add_argument("--images", help="图片目录（images_<res>_... 扁平命名）")
    ap.add_argument("--out", required=True, help="输出 pak")
    args = ap.parse_args()

    pak = Pak.read(args.base)
    print(f"base: {len(pak)} entries")

    js = os.path.join(args.patches, "ui_strings.zh.json")
    if os.path.exists(js):
        hit, want = apply_strings(pak, js)
        print(f"[1/3] 字符串表  {hit}/{want} 条")
        if hit == 0:
            print("      没有一条命中，请确认 base 是否为同版本 pak")
    else:
        print("[1/3] 跳过（未找到 ui_strings.zh.json）")

    hit, miss = apply_dir(pak, os.path.join(args.patches, "properties"), "properties")
    print(f"[2/3] 文本配置  {hit} 个文件")
    for m in miss:
        print(f"      [miss] {m}")

    if args.fonts:
        hit, miss = apply_dir(pak, args.fonts, "fonts")
        print(f"[3/3] 字体      {hit} 个文件（必须含 .cfw2，否则游戏崩溃）")
        for m in miss:
            print(f"      [miss] {m}")
    else:
        print("[3/3] 跳过字体")

    if args.images:
        hit, miss = apply_dir(pak, args.images, "images")
        print(f"[+]   图片      {hit} 个文件")
        for m in miss:
            print(f"      [miss] {m}")
    size = pak.save(args.out)
    print(f"\n完成 -> {args.out}  ({size:,} bytes, {len(pak)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
