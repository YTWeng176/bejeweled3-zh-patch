# -*- coding: utf-8 -*-
"""从 pak 里的字符串表导出 / 注入文本。

游戏 UI 的全部文案都在 ``properties\\default.xml``，形如::

    <String id="1">^FF6600^Bronze^FFAACC^</String>

**不要整个文件替换** —— 该版本引擎会做编译期校验，整包换掉会崩。
只按 id 逐条替换 ``<String>`` 的文本内容，文件其余部分（注释、顺序、
属性）一律保持原样，这是唯一稳定的做法。

用法::

    # 从中文版 pak 导出翻译表
    python strings.py export 中文版.pak ui_strings.zh.json

    # 应用到英文版 pak
    python strings.py apply 英文原版.pak ui_strings.zh.json 输出.pak

    # 对比两个 pak 的差异，只导出真正变了的条目
    python strings.py export 中文版.pak zh.json --base 英文原版.pak
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bejpak import Pak  # noqa: E402

DEFAULT_FILE = "properties\\default.xml"
RE_STRING = re.compile(r'<String id="(\d+)">(.*?)</String>', re.S)


def load_table(pak: Pak, member: str) -> dict[str, str]:
    # 裸 utf-8：BOM 作为 \ufeff 保留在字符串里，写回时不会丢
    xml = pak.get(member).decode("utf-8")
    return {m.group(1): m.group(2) for m in RE_STRING.finditer(xml)}


def cmd_export(args) -> int:
    pak = Pak.read(args.pak)
    table = load_table(pak, args.file)

    if args.base:
        base = load_table(Pak.read(args.base), args.file)
        table = {k: v for k, v in table.items() if base.get(k) != v}
        print(f"与 base 比对后保留 {len(table)} 条有变化的文本")

    with open(args.json, "w", encoding="utf-8") as f:
        json.dump(table, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"导出 {len(table)} 条 -> {args.json}")
    return 0


def cmd_apply(args) -> int:
    pak = Pak.read(args.base)
    with open(args.json, encoding="utf-8") as f:
        patch = json.load(f)

    old_xml = pak.get(args.file).decode("utf-8")
    hit = [0]

    def repl(m: re.Match) -> str:
        sid = m.group(1)
        if sid in patch:
            hit[0] += 1
            return f'<String id="{sid}">{patch[sid]}</String>'
        return m.group(0)

    new_xml = RE_STRING.sub(repl, old_xml)
    if hit[0] != len(patch):
        missing = sorted(set(patch) - set(load_table(pak, args.file)), key=int)
        print(f"[warn] 有 {len(missing)} 条 id 在 pak 中不存在：{missing[:20]}")

    pak.set(args.file, new_xml.encode("utf-8"))
    size = pak.save(args.out)
    print(f"替换 {hit[0]}/{len(patch)} 条  out={size:,} bytes -> {args.out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="pak 字符串表导出 / 注入")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ex = sub.add_parser("export")
    p_ex.add_argument("pak")
    p_ex.add_argument("json")
    p_ex.add_argument("--file", default=DEFAULT_FILE, help="pak 内字符串表路径")
    p_ex.add_argument("--base", help="只导出与该 pak 不同的条目")

    p_ap = sub.add_parser("apply")
    p_ap.add_argument("base", help="基础 pak")
    p_ap.add_argument("json")
    p_ap.add_argument("out")
    p_ap.add_argument("--file", default=DEFAULT_FILE, help="pak 内字符串表路径")

    args = ap.parse_args()
    return cmd_export(args) if args.cmd == "export" else cmd_apply(args)


if __name__ == "__main__":
    raise SystemExit(main())
