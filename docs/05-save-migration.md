# 05 · 存档迁移：从 3DM 版到 Steam 版

如果你以前玩的是 2012 年的官方中文版（3DM 流传的那个 build），换到 Steam
版后进度会「消失」——因为两个版本的存档目录根本不在一个地方。

## 5.1 位置对比

| 版本 | 存档目录 |
|---|---|
| 3DM / 官方中文版（2012 build） | `%LOCALAPPDATA%\PopCap Games\Bejeweled3\users\` |
| Steam 版（1.1.12.4196） | `%LOCALAPPDATA%\Steam\Bejeweled3\users\` |

注意是 `%LOCALAPPDATA%`（`C:\Users\<你>\AppData\Local`），不是文档目录。

## 5.2 一个隐蔽的问题：文件名带空格

3DM 版的存档文件名后面**多了一个空格**：

```
 users.dat       ← 开头一个空格
profile .dat     ← profile 和 .dat 之间一个空格
```

这是那个 build 的打包失误，但在 Windows 上能正常工作（Win32 API 不 trim）。
迁移时必须**同时**放一份带空格的原名和一份标准名的副本，否则新版本找不到
文件、直接把进度清空。

## 5.3 步骤

1. **先彻底退出游戏**（两个版本都要关，包括后台进程）

2. 备份两边的原存档

   ```powershell
   Copy-Item "$env:LOCALAPPDATA\PopCap Games\Bejeweled3\users" "$env:USERPROFILE\Desktop\save_3dm"  -Recurse
   Copy-Item "$env:LOCALAPPDATA\Steam\Bejeweled3\users"        "$env:USERPROFILE\Desktop\save_steam" -Recurse
   ```

3. 把 3DM 版的整个 `users` 目录**树**复制到 Steam 版的 `users` 下

4. 每个 `.dat` 文件放两份：原名（带空格）+ 去掉空格的规范名

5. 启动 Steam 版，进游戏确认用户名和进度

## 5.4 怎么确认迁移成功

启动游戏后看文件变化：

```
迁移前  profile.dat    481 B
启动后  profile.dat    688 B     ← 被新版重写
```

481 是旧格式，688 是新格式。数字变了说明新版读到了旧档并成功升级。如果
启动后文件大小没变、或者目录被清空，说明路径/文件名不对。

另外，进游戏后用户名（比如存档里的 `666`）能正常显示，就是最直接的证据。

## 5.5 迁移后要清理什么

3DM 版会在 `PopCap Games` 目录下留很多东西：

```
%LOCALAPPDATA%\PopCap Games\Bejeweled3\
    cached\      68 MB   旧版渲染缓存，没用
    userdata\            旧版临时数据，没用
    users\       18 KB   存档本体，迁移完可以删
```

确认 Steam 版能正常读档后，整个 `PopCap Games` 目录都可以删。**但一定要
先备份**——这是迁移前原始存档的唯一副本。

## 5.6 汉化包和存档无关

替换 `main.pak` **不影响存档**。存档在 `%LOCALAPPDATA%` 下的独立目录，
和 pak 完全分离。所以装/卸汉化、Steam 校验完整性，都不会动你的进度。
