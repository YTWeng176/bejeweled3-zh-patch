# Bejeweled 3 简体中文补丁

Steam 版《宝石迷阵3》的汉化工具链与完整逆向笔记。

不依赖任何第三方汉化包，从游戏原版 `main.pak` 出发，自己注入文本、替换
字体、重绘按钮图，产出一个可直接替换的汉化包。

<p align="center">
  <img src="assets/screenshot-poker.png" width="280" alt="Poker 模式计分板已汉化">
</p>

> 上图 Poker 模式的计分表（同花 / 四条 / 葫芦 / 三条 / 两对 / 同色 / 一对）
> 原本是烧在图片里的英文像素，无法通过文本层解决，只能擦掉重画。

## 这个仓库有 / 没有什么

**有**

- PopCap PAK 容器格式的完整说明（异或混淆、表结构、数据区布局）
- 四类资源的修改方法：字符串表、配置文件、位图字体、精灵图
- 可直接使用的命令行工具（读写 / 导出 / 注入 / 图片重绘）
- 531 条界面文本的翻译表（`patches/ui_strings.zh.json`）
- 全套踩坑记录，包括每一个导致崩溃的尝试

**没有**

- ❌ 汉化后的 `main.pak` 本体（含游戏原始资源，不适合进版本库）
- ❌ 游戏字体资源（`.cfw2` 是引擎编译产物，无法自制，需从官方中文版提取）
- ❌ 游戏原版文件

本仓库只包含**工具、文档和纯文本翻译**。想得到可用的汉化包，按下面
「自己构建」走一遍，或者用 Releases 里的成品（如果已发布）。

## 给玩家：怎么装上

拿到汉化包（`main.pak`）后：

1. 完全退出游戏
2. 把 `main.pak` 改名成 `main.pak.bak`（备份）
3. 把汉化包复制进去，改名 `main.pak`
4. 从 Steam 启动

仓库里的 `install/install.bat` 可以自动做这件事（自动找游戏目录 + 备份 +
覆盖）。

还原英文：删掉 `main.pak`，把 `main.pak.bak` 改回来。

**存档不受影响**——存档在 `%LOCALAPPDATA%\Steam\Bejeweled3\users\`，
和 pak 完全分离。

## 给开发者：自己构建

### 依赖

```
Python 3.9+
Pillow      # 图片处理，需带 openjpeg 支持（写 jp2 用）
numpy       # 扩散填充
```

```bash
pip install pillow numpy
python tools/dump.py info main.pak     # 先确认能读
```

### 三步

```bash
# 1. 只做文本层（不需要任何外部资源）
python tools/strings.py apply main.pak patches/ui_strings.zh.json step1.pak

# 2. 加文本配置（任务/隐藏模式/提示/段位）
python tools/build.py --base main.pak --patches patches --out step2.pak

# 3. 加字体（需要官方中文版的字体资源，见 docs/03-fonts.md）
python tools/build.py --base main.pak --patches patches \
                      --fonts fonts_dump --out main.zh.pak
```

只做第 1、2 步的话，界面文案基本全中文，但**中文会显示成方块**——因为
位图字体没有中文字形。字体这一步绕不过去。

### 图片汉化（可选，工程量最大）

```bash
# 导出图片为扁平命名
python tools/zhimg/export.py main.pak img_src

# 重绘按钮（只处理 1200 档，其余自动缩放）
python tools/zhimg/buttons.py --src img_src --out img_out --all

# 写回 pak
python tools/zhimg/repack.py step3.pak img_out main.zh.pak
```

## 仓库结构

```
bejeweled3-zh-patch/
├── docs/
│   ├── 01-pak-format.md        PAK 容器：异或、表结构、零替换自校验
│   ├── 02-text.md              字符串表注入 + 配置文件整换
│   ├── 03-fonts.md             位图字体三件套，为什么必须带 .cfw2
│   ├── 04-images.md            精灵图擦除重绘、帧布局、扩散填充
│   ├── 05-save-migration.md    3DM 版存档迁移到 Steam 版
│   └── 06-pitfalls.md          崩溃排查顺序 + 完整踩坑清单
├── tools/
│   ├── bejpak.py               PAK 读写核心库
│   ├── dump.py                 info / list / extract
│   ├── strings.py              字符串表 export / apply
│   ├── inject.py               按路径替换文件
│   ├── build.py                一键流水线
│   └── zhimg/
│       ├── export.py           导出图片为扁平命名
│       ├── repack.py           写回 pak
│       ├── buttons.py          按钮/计分板重绘（含标定坐标表）
│       ├── paint.py            擦除与绘制
│       └── fill.py             扩散填充
├── patches/
│   ├── ui_strings.zh.json      531 条界面文本（id -> 中文）
│   └── properties/             quest.cfg / secret.cfg / tips.txt / ranks.txt
├── install/install.bat         一键安装脚本
└── assets/
```

## 汉化范围

已覆盖：

- 界面文案 531 条（菜单、设置、成就、统计、提示、宝石说明）
- 任务模式 92 个字段（标题、描述、帮助、教程）
- 隐藏模式描述与收藏品名（约 55 条）
- 段位名 131 个
- 加载提示 12 条
- 像素按钮：提示 / 菜单 / 重置 / 返回（三档分辨率全覆盖）
- Poker 计分表：同花 / 四条 / 葫芦 / 三条 / 两对 / 同色 / 一对

有意保留英文：

- **Poker 模式的标题「Poker」** —— 这是 `secret.cfg` 里的内部标识字段，
  官方中文版同样保持英文（Butterflies / Gold Rush / Alchemy 全都一样）
- **INSTANT REPLAY 按钮** —— 文字几乎撑满整个扁椭圆按钮，任何矩形擦除都会
  破坏按钮形状，宁可留一处英文

## 已知限制

- 汉化包针对 **1.1.12.4196**（Steam 当前版本）。版本不同可能导致崩溃，
  应对方法见 [docs/06-pitfalls.md](docs/06-pitfalls.md#64-版本变更后的应对)
- 字体资源无法自制，必须有官方中文版游戏才能完整复现
- 坐标标定是人工的，换字体或改分辨率后需重新标定

## 免责

本项目仅用于学习 PE 平台游戏的资源打包格式与本地化技术。使用前请确认你
拥有该游戏的合法副本。所有游戏素材版权归 PopCap Games / Electronic Arts
所有，本仓库不分发任何游戏原始资源。

翻译文本（`patches/`）由本项目整理，以 CC BY-NC-SA 4.0 提供；代码以
MIT 提供。
