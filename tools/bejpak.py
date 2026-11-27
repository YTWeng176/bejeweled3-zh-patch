# -*- coding: utf-8 -*-
"""PopCap PAK 容器读写。

格式（全部字节与 0xF7 异或）::

    header      magic:u32 = 0xBAC04AC0   version:u32 = 0
    entry * N   flags:u8  namelen:u8  name[namelen]
                size:u32  mtime:u32  unk:u32
    end         0x80
    data        entry 内容按表顺序首尾相接，不存 offset

因为数据区没有 offset 字段，size 一旦变化就必须整包重写，
所以本模块只做「读进内存 → 改 → 整体写回」，不做原地补丁。
"""
from __future__ import annotations

import struct

MAGIC = 0xBAC04AC0
XOR_KEY = 0xF7
END_MARK = 0x80

_U32 = struct.Struct("<III")
_HEAD = struct.Struct("<II")


def _xor(buf: bytes) -> bytes:
    return bytes(b ^ XOR_KEY for b in buf)


class Entry:
    """pak 内一个文件。name 保留原始大小写。"""

    __slots__ = ("name", "data", "mtime", "flags", "unk")

    def __init__(self, name: str, data: bytes, mtime: int = 0, flags: int = 0, unk: int = 0):
        self.name = name
        self.data = data
        self.mtime = mtime
        self.flags = flags
        self.unk = unk

    def __repr__(self) -> str:
        return f"<Entry {self.name} {len(self.data)}B>"


class Pak:
    """一个 pak 文件的内存表示。entry 顺序即数据区顺序，必须保持。"""

    def __init__(self, entries=None, version: int = 0):
        self.version = version
        self.entries: list[Entry] = list(entries or [])

    # ---------- 读 ----------
    @classmethod
    def read(cls, path: str) -> "Pak":
        with open(path, "rb") as f:
            raw = _xor(f.read())

        magic, version = _HEAD.unpack_from(raw, 0)
        if magic != MAGIC:
            raise ValueError(f"不是 PopCap PAK 文件（magic={magic:#x}）")

        off = _HEAD.size
        table = []
        n = len(raw)
        while off < n:
            flags = raw[off]
            off += 1
            if flags == END_MARK:
                break
            namelen = raw[off]
            off += 1
            name = raw[off:off + namelen].decode("latin-1")
            off += namelen
            size, mtime, unk = _U32.unpack_from(raw, off)
            off += _U32.size
            table.append((name, size, mtime, flags, unk))

        pak = cls(version=version)
        seq = off
        for name, size, mtime, flags, unk in table:
            pak.entries.append(Entry(name, raw[seq:seq + size], mtime, flags, unk))
            seq += size
        if seq != n:
            raise ValueError(f"数据区长度不符：表内 {seq} / 实际 {n}，文件可能已损坏")
        return pak

    # ---------- 写 ----------
    def to_bytes(self) -> bytes:
        table = bytearray(_HEAD.pack(MAGIC, self.version))
        body = bytearray()
        for e in self.entries:
            nb = e.name.encode("latin-1")
            if len(nb) > 0xFF:
                raise ValueError(f"文件名过长：{e.name}")
            table.append(e.flags & 0xFF)
            table.append(len(nb))
            table += nb
            table += _U32.pack(len(e.data), e.mtime, e.unk)
            body += e.data
        table.append(END_MARK)
        return _xor(bytes(table) + bytes(body))

    def save(self, path: str) -> int:
        blob = self.to_bytes()
        with open(path, "wb") as f:
            f.write(blob)
        return len(blob)

    # ---------- 查改 ----------
    def find(self, name: str) -> Entry | None:
        key = name.replace("/", "\\").lower()
        for e in self.entries:
            if e.name.lower() == key:
                return e
        return None

    def get(self, name: str) -> bytes:
        e = self.find(name)
        if e is None:
            raise KeyError(name)
        return e.data

    def set(self, name: str, data: bytes) -> bool:
        """替换已有文件；返回 False 表示 pak 里没有这个条目。"""
        e = self.find(name)
        if e is None:
            return False
        e.data = data
        return True

    def add(self, name: str, data: bytes, mtime: int = 0) -> None:
        self.entries.append(Entry(name, data, mtime))

    def __len__(self) -> int:
        return len(self.entries)

    def __iter__(self):
        return iter(self.entries)
