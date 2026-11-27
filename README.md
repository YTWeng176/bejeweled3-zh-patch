# Bejeweled 3 简体中文补丁

Steam 版《宝石迷阵3》的汉化补丁、工具链与逆向笔记。

Steam 指南：[《宝石迷阵3》简体中文汉化补丁](https://steamcommunity.com/sharedfiles/filedetails/?id=3846856359)

<p align="center">
  <img src="assets/screenshot-poker.png" width="280" alt="Poker 模式计分板已汉化">
</p>

## 安装

1. 下载 [Releases](../../releases) 里的 `Bejeweled3-zh-patch-v1.0.zip`，解压
2. 完全退出游戏，双击 `bj3tool.exe`
3. 看到「完成」按回车，从 Steam 启动

程序自动查找游戏目录，把 `main.pak` 备份为 `main.pak.zhbak` 后写入中文。
没找到会让你粘贴路径。

还原英文：把 `main.pak.zhbak` 改名回 `main.pak`。存档在
`%LOCALAPPDATA%\Steam\Bejeweled3\users\`，与 pak 无关。

## 覆盖范围

- 界面文案 531 条（菜单、设置、成就、统计、提示、宝石说明）
- 任务标题 40 个，任务字段 92 个（描述、帮助、教程）
- 隐藏模式标题 4 个，描述与收藏品名约 55 条
- 段位名 131 个，加载提示 12 条
- 像素按钮：提示 / 菜单 / 重置 / 返回（1200 / 768 / 600 三档）
- Poker 计分表：同花 / 四条 / 葫芦 / 三条 / 两对 / 同色 / 一对

INSTANT REPLAY 按钮保留英文：文字撑满整个按钮，擦除会破坏形状。

## 工具

`tools/bj3tool.py` 是单文件入口，无参数运行进入交互式安装。

```bash
python tools/bj3tool.py list    main.pak
python tools/bj3tool.py extract main.pak outdir
python tools/bj3tool.py build --base 原版.pak --data patchdata --out 新.pak
```

补丁目录的相对路径直接对应 pak 内路径（斜杠换反斜杠）：

```
patchdata/
  strings.json                按 <String id> 注入，不整文件替换
  properties/quest.cfg        -> properties\quest.cfg
  fonts/1200/humanst19.txt    -> fonts\1200\humanst19.txt
  images/1200/ingameui/x.jp2  -> images\1200\ingameui\x.jp2
```

找不到的文件跳过并记录；条目数变化会直接报错中止。

打成 exe：

```bash
pip install pyinstaller
pyinstaller --onefile --console --name bj3tool --paths tools tools/bj3tool.py
```

改图片需要 `pip install pillow numpy`，构建与文本层只用标准库。

### 手工构建

```bash
python tools/strings.py apply main.pak patches/ui_strings.zh.json step1.pak
python tools/build.py --base main.pak --patches patches --out step2.pak
python tools/build.py --base main.pak --patches patches --fonts fonts_dump --out main.zh.pak
```

第 3 步需要官方中文版的字体资源（见 [docs/03-fonts.md](docs/03-fonts.md)）。
只做前两步则中文显示为方块——位图字体没有中文字形。

`.cfg` / `.txt` 必须带 UTF-8 BOM，否则中文整段空白，见
[docs/02-text.md](docs/02-text.md)。

### 图片汉化

```bash
python tools/zhimg/export.py main.pak img_src
python tools/zhimg/buttons.py --src img_src --out img_out --all
python tools/zhimg/repack.py step3.pak img_out main.zh.pak
```

## 文档

| 文件 | 内容 |
|---|---|
| [01-pak-format.md](docs/01-pak-format.md) | PAK 容器：异或、表结构、零替换自校验 |
| [02-text.md](docs/02-text.md) | 字符串注入、配置文件、BOM 陷阱 |
| [03-fonts.md](docs/03-fonts.md) | 位图字体三件套，为什么必须带 .cfw2 |
| [04-images.md](docs/04-images.md) | 精灵图擦除重绘、帧布局、扩散填充 |
| [05-save-migration.md](docs/05-save-migration.md) | 3DM 版存档迁移到 Steam 版 |
| [06-pitfalls.md](docs/06-pitfalls.md) | 崩溃排查顺序与踩坑清单 |

## 仓库结构

```
docs/           六篇格式与流程笔记
tools/
  bj3tool.py    单文件入口（可打包 exe）
  bejpak.py     PAK 读写核心
  dump.py       info / list / extract
  strings.py    字符串表 export / apply
  inject.py     按路径替换文件
  build.py      流水线
  zhimg/        导出、重绘、回写、填充、绘制
patches/
  ui_strings.zh.json    531 条界面文本
  properties/           quest.cfg / secret.cfg / tips.txt / ranks.txt
install/install.bat     整包替换用的一键脚本
assets/
```

## 已知限制

- 针对 Steam 版 1.1.12.4196 制作，需要 64 位 Windows
- 字体资源需从官方中文版提取，无法自制
- 坐标标定是人工的，换字体或改分辨率后需重新标定

## 免责

仅用于学习游戏资源打包格式与本地化技术。请确认拥有该游戏的合法副本。
游戏素材版权归 PopCap Games / Electronic Arts 所有。

代码以 MIT 提供，翻译文本（`patches/`）以 CC BY-NC-SA 4.0 提供。
Release 中的数据包仅供个人汉化使用。
