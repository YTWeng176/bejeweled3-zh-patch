# -*- coding: utf-8 -*-
"""Bejeweled 3 汉化工具 —— 单文件入口，可打包成 exe。

两种用法：

1. 双击（无参数）—— 交互式安装：自动找游戏目录、备份、覆盖。
2. 命令行 —— 给想自己改翻译 / 研究格式的人用::

       bj3tool list    <pak> [--filter 关键字]
       bj3tool extract <pak> <输出目录> [--filter 关键字]
       bj3tool build   --base <pak> --data <补丁目录> --out <输出pak>

补丁目录（``--data``）的约定：相对路径直接对应 pak 内路径，斜杠换反斜杠即可::

    patchdata/
      strings.json                    字符串表（按 <String id> 注入）
      properties/quest.cfg            -> properties\\quest.cfg
      fonts/1200/humanst19.txt        -> fonts\\1200\\humanst19.txt
      images/1200/ingameui/x.jp2      -> images\\1200\\ingameui\\x.jp2

哪个文件在 pak 里找不到就跳过并记一笔，不会写坏包。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bejpak import Pak  # noqa: E402

STRING_KEY = "properties\\default.xml"
STRINGS_JSON = "strings.json"
RE_STRING = re.compile(r'<String id="(\d+)">(.*?)</String>', re.S)

GAME_EXE = "Bejeweled3.exe"
BAK_SUFFIX = ".zhbak"


# ---------------------------------------------------------------- 输出

def _init_console() -> None:
    """让中文在控制台正常显示。

    中文 Windows 的默认代码页是 cp936，直接输出即可。英文/其他语言的
    Windows 代码页撑不住汉字，会全变成问号——这时把控制台切到 UTF-8
    再输出。
    """
    enc = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        "汉".encode(enc)
        ok = True
    except (UnicodeEncodeError, LookupError):
        ok = False

    if not ok:
        try:
            import ctypes
            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        except Exception:
            pass

    for stream in (sys.stdout, sys.stderr):
        try:
            if not ok:
                stream.reconfigure(encoding="utf-8", errors="replace")
            else:
                stream.reconfigure(errors="replace")
        except Exception:
            pass


def say(msg: str = "") -> None:
    print(msg, flush=True)


def rule(char: str = "-", width: int = 58) -> None:
    say(char * width)


# ---------------------------------------------------------------- 构建

def apply_strings(pak: Pak, table: dict[str, str]) -> tuple[int, int]:
    """按 <String id="N"> 逐条替换，保留文件其余部分（整文件替换会崩）。

    写回时统一带 UTF-8 BOM，与官方中文版一致。这个文件有 XML 声明，
    理论上不带 BOM 也能解析；但保持和官方一致，重建结果才能逐字节复现。
    """
    raw = pak.get(STRING_KEY)
    xml = raw.decode("utf-8")
    hit = [0]

    def repl(m: re.Match) -> str:
        sid = m.group(1)
        if sid in table:
            hit[0] += 1
            return f'<String id="{sid}">{table[sid]}</String>'
        return m.group(0)

    out = RE_STRING.sub(repl, xml)
    if not out.startswith("\ufeff"):
        out = "\ufeff" + out
    pak.set(STRING_KEY, out.encode("utf-8"))
    return hit[0], len(table)


def iter_data_files(root: str):
    """遍历补丁目录，产出 (pak 内路径, 本地路径)。"""
    for dirpath, _dirs, files in os.walk(root):
        for fn in files:
            if dirpath == root and fn == STRINGS_JSON:
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            yield rel.replace("/", "\\"), full


def build(base: str, data: str, out: str) -> int:
    pak = Pak.read(base)
    total = len(pak)
    say(f"基底包：{os.path.basename(base)}  条目 {total}")

    js = os.path.join(data, STRINGS_JSON)
    if os.path.exists(js):
        with open(js, encoding="utf-8") as f:
            table = json.load(f)
        hit, want = apply_strings(pak, table)
        say(f"[文本] 字符串表  {hit}/{want} 条")
        if hit == 0:
            say("       [警告] 一条都没命中——基底包可能不是同一版本，中止。")
            return 2
    else:
        say(f"[文本] 跳过（{data} 下没有 {STRINGS_JSON}）")

    hit, miss = 0, []
    for key, path in iter_data_files(data):
        with open(path, "rb") as f:
            blob = f.read()
        if pak.set(key, blob):
            hit += 1
        else:
            miss.append(key)

    say(f"[文件] 替换 {hit} 个", )
    for m in miss:
        say(f"       [未匹配] {m}")

    if len(pak) != total:
        say(f"[警告] 条目数从 {total} 变成 {len(pak)}，这不正常，请检查补丁目录。")
        return 3

    size = pak.save(out)
    say(f"\n完成 -> {out}  ({size:,} 字节, {len(pak)} 条目)")
    return 0


# ---------------------------------------------------------------- 查/解

def cmd_list(pak_path: str, needle: str) -> int:
    pak = Pak.read(pak_path)
    n = 0
    for e in pak:
        if needle and needle.lower() not in e.name.lower():
            continue
        say(f"{len(e.data):>10,}  {e.name}")
        n += 1
    say(f"\n共 {n} 条（全包 {len(pak)} 条）")
    return 0


def cmd_extract(pak_path: str, outdir: str, needle: str) -> int:
    pak = Pak.read(pak_path)
    n = 0
    for e in pak:
        if needle and needle.lower() not in e.name.lower():
            continue
        dest = os.path.join(outdir, e.name.replace("\\", os.sep))
        os.makedirs(os.path.dirname(dest) or outdir, exist_ok=True)
        with open(dest, "wb") as f:
            f.write(e.data)
        n += 1
    say(f"导出 {n} 个文件到 {outdir}")
    return 0


# ---------------------------------------------------------------- 找游戏

def _reg(path: str, value: str) -> str | None:
    try:
        import winreg
    except ImportError:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER if path.startswith("HKCU") else winreg.HKEY_LOCAL_MACHINE,
                            path.split("\\", 1)[1]) as k:
            return winreg.QueryValueEx(k, value)[0]
    except Exception:
        return None


def find_game_dir() -> str | None:
    """依次尝试：当前目录 / Steam 注册表 / 全盘常见路径。"""
    here = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    if os.path.exists(os.path.join(here, GAME_EXE)):
        return here

    candidates: list[str] = []
    steam = _reg(r"HKCU\Software\Valve\Steam", "SteamPath")
    if steam:
        candidates.append(os.path.join(steam, "steamapps", "common", "Bejeweled 3"))
    install = _reg(r"HKLM\SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")
    if install:
        candidates.append(os.path.join(install, "steamapps", "common", "Bejeweled 3"))

    for drive in "CDEFGHIJ":
        candidates.append(f"{drive}:\\SteamLibrary\\steamapps\\common\\Bejeweled 3")
        candidates.append(f"{drive}:\\Steam\\steamapps\\common\\Bejeweled 3")
        candidates.append(f"{drive}:\\Program Files (x86)\\Steam\\steamapps\\common\\Bejeweled 3")
        candidates.append(f"{drive}:\\software\\steam\\steamapps\\common\\Bejeweled 3")
        candidates.append(f"{drive}:\\Games\\Bejeweled 3")

    for c in candidates:
        if os.path.exists(os.path.join(c, GAME_EXE)):
            return c
    return None


def game_running() -> bool:
    try:
        import subprocess
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + GAME_EXE],
                             capture_output=True, text=True, timeout=15).stdout
        return GAME_EXE.lower() in out.lower()
    except Exception:
        return False


# ---------------------------------------------------------------- 交互安装

def interactive() -> int:
    say()
    say("=" * 58)
    say("   Bejeweled 3  汉化安装")
    say("=" * 58)
    say()

    here = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    data = os.path.join(here, "patchdata")

    if not os.path.isdir(data):
        say(f"[错误] 找不到补丁数据目录：{data}")
        say("       请把 exe 和 patchdata 文件夹放在一起（解压整个压缩包）。")
        return 1

    if game_running() and not os.environ.get("BJ3_SKIP_RUNNING_CHECK"):
        say("[错误] 游戏正在运行，请先退出游戏再安装。")
        return 1

    gamedir = find_game_dir()
    if gamedir is None:
        say("没有自动找到游戏目录。")
        say(r"请把 Bejeweled 3 的安装目录粘贴进来")
        say(r"（形如 D:\steam\steamapps\common\Bejeweled 3）：")
        gamedir = input("> ").strip().strip('"')
        if not os.path.exists(os.path.join(gamedir, GAME_EXE)):
            say("[错误] 这个目录里没有 Bejeweled3.exe")
            return 1

    target = os.path.join(gamedir, "main.pak")
    if not os.path.exists(target):
        say(f"[错误] {target} 不存在")
        return 1

    say(f"游戏目录：{gamedir}")
    say(f"当前包  ：{os.path.getsize(target):,} 字节")
    say()
    say("开始处理……")

    tmp = os.path.join(here, "_build_tmp.pak")
    try:
        rc = build(target, data, tmp)
        if rc != 0:
            say("\n构建失败，游戏文件未改动。")
            return rc

        bak = target + BAK_SUFFIX
        if not os.path.exists(bak):
            shutil.copy2(target, bak)
            say(f"已备份 -> {os.path.basename(bak)}")
        else:
            say(f"备份已存在（{os.path.basename(bak)}），保留原始备份不覆盖")

        shutil.copy2(tmp, target)
        say(f"已写入 -> {target}")
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

    say()
    say("=" * 58)
    say("  完成。从 Steam 启动游戏即可。")
    say(f"  想还原英文：把 main.pak{BAK_SUFFIX} 改名成 main.pak")
    say("=" * 58)
    return 0


# ---------------------------------------------------------------- 入口

def main() -> int:
    _init_console()

    if len(sys.argv) == 1:
        try:
            rc = interactive()
        except KeyboardInterrupt:
            say("\n已取消")
            return 130
        try:
            input("\n按回车键退出……")
        except Exception:
            pass
        return rc

    ap = argparse.ArgumentParser(prog="bj3tool", description="Bejeweled 3 汉化工具")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("list", help="列出 pak 内文件")
    p.add_argument("pak")
    p.add_argument("--filter", default="")

    p = sub.add_parser("extract", help="把 pak 导出成目录")
    p.add_argument("pak")
    p.add_argument("outdir")
    p.add_argument("--filter", default="")

    p = sub.add_parser("build", help="把补丁目录应用到 pak")
    p.add_argument("--base", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--out", required=True)

    args = ap.parse_args()
    if args.cmd == "list":
        return cmd_list(args.pak, args.filter)
    if args.cmd == "extract":
        return cmd_extract(args.pak, args.outdir, args.filter)
    if args.cmd == "build":
        return build(args.base, args.data, args.out)
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
