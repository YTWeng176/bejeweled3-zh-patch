# Bejeweled 3 简体中文补丁

Steam 版《宝石迷阵3》的汉化补丁、工具链与完整逆向笔记。

## 给玩家：下载即用

**不需要 Python，不需要编译，不需要下载游戏资源。**

1. 到 [Releases](../../releases) 下载 `Bejeweled3-zh-patch-v1.0.zip`（约 35 MB）
2. 解压到任意位置（整个文件夹一起解压）
3. 完全退出游戏，双击 `bj3tool.exe`
4. 看到「完成」按回车，从 Steam 启动

程序会自动找到游戏目录（查 Steam 注册表 + 扫常见路径），备份
`main.pak` 为 `main.pak.zhbak`，然后把中文写进去。找不到目录会让你
粘贴路径。

**还原英文**：把 `main.pak.zhbak` 改名成 `main.pak` 覆盖回去。
**存档安全**：存档在 `%LOCALAPPDATA%\Steam\Bejeweled3\users\`，和 pak
完全无关，装补丁、还原、重装游戏都不受影响。

### 为什么是 35 MB 而不是 120 MB

补丁只包含**被改动过的 359 个文件**（字体位图、重绘按钮图、四个配置），
不重复打包没动过的资源。运行时读取你本机的 `main.pak`，把差异写进去。

两个附带好处：

- **不绑定版本**。整包替换时代，游戏小版本更新就会崩；现在是往你自己的
  pak 里注入，结构能对上就能用。
- **下载量小 3 倍**。

<p align="center">
  <img src="assets/screenshot-poker.png" width="280" alt="Poker 模式计分板已汉化">
</p>

> 上图 Poker 模式的计分表（同花 / 四条 / 葫芦 / 三条 / 两对 / 同色 / 一对）
> 原本是烧在图片里的英文像素，无法通过文本层解决，只能擦掉重画。

## 给开发者：这个仓库里有什么

**有**

- PopCap PAK 容器格式的完整说明（异或混淆、表结构、数据区布局）
- 四类资源的修改方法：字符串表、配置文件、位图字体、精灵图
- 可直接使用的命令行工具，含打包好的 exe
- 531 条界面文本的翻译表（`patches/ui_strings.zh.json`）
- 全套踩坑记录，包括每一个导致崩溃的尝试

**没有**

- 汉化后的 `main.pak` 本体（120 MB，含全部游戏原始资源）
- 字体与图片资源（`.gitignore` 拦掉了二进制；它们随 Release 的数据包走）

仓库本体只放工具、文档和纯文本，二进制成品放在 Release。

## 命令行工具

`tools/bj3tool.py` 是单文件入口，可独立运行，也可打成 exe：

```bash
python tools/bj3tool.py list    main.pak                # 列出包内文件
python tools/bj3tool.py extract main.pak outdir         # 解包
python tools/bj3tool.py build --base 原版.pak --data 补丁目录 --out 新.pak
```

无参数运行则进入交互式安装。打成 exe：

```bash
pip install pyinstaller
pyinstaller --onefile --console --name bj3tool --paths tools tools/bj3tool.py
```

补丁目录（`--data`）的约定：**相对路径直接对应 pak 内路径**，斜杠换成反斜杠。

```
patchdata/
  strings.json                    按 <String id> 注入，不整文件替换
  properties/quest.cfg            -> properties\quest.cfg
  fonts/1200/humanst19.txt        -> fonts\1200\humanst19.txt
  images/1200/ingameui/x.jp2      -> images\1200\ingameui\x.jp2
```

哪个文件在 pak 里找不到就跳过并记一笔，不会写坏包；条目数发生变化会直接
报错中止。

### 依赖（只有改图片才需要）

```
Python 3.9+
Pillow      # 图片处理，需带 openjpeg 支持（写 jp2 用）
numpy       # 扩散填充
```

纯文本层和构建不需要任何第三方库。

### 手工构建流程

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

需要注意 `.cfg` / `.txt` 必须带 **UTF-8 BOM**，否则引擎按系统代码页解码，
中文全变生僻字、整段空白。细节见 [docs/02-text.md](docs/02-text.md)。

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
│   ├── 02-text.md              字符串表注入 + BOM 陷阱
│   ├── 03-fonts.md             位图字体三件套，为什么必须带 .cfw2
│   ├── 04-images.md            精灵图擦除重绘、帧布局、扩散填充
│   ├── 05-save-migration.md    3DM 版存档迁移到 Steam 版
│   └── 06-pitfalls.md          崩溃排查顺序 + 完整踩坑清单
├── tools/
│   ├── bj3tool.py              单文件入口（可打包 exe）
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
├── install/install.bat         旧的一键安装脚本（整包替换用）
└── assets/
```

## 汉化范围

已覆盖：

- 界面文案 531 条（菜单、设置、成就、统计、提示、宝石说明）
- 任务模式 92 个字段（标题、描述、帮助、教程）
- 任务标题 40 个 + 隐藏模式标题 4 个（`TitleText` 字段，见
  [docs/02-text.md](docs/02-text.md#titletext任务标题的真正来源)）
- 隐藏模式描述与收藏品名（约 55 条）
- 段位名 131 个
- 加载提示 12 条
- 像素按钮：提示 / 菜单 / 重置 / 返回（三档分辨率全覆盖）
- Poker 计分表：同花 / 四条 / 葫芦 / 三条 / 两对 / 同色 / 一对

有意保留英文：

- **INSTANT REPLAY 按钮** —— 文字几乎撑满整个扁椭圆按钮，任何矩形擦除都会
  破坏按钮形状，宁可留一处英文

## 已知限制

- 针对 **1.1.12.4196**（Steam 当前版本）制作。虽然改成注入后对版本宽松了
  不少，但 pak 结构大改仍会失败——失败时程序会中止，不会写坏文件
- exe 是 64 位的，32 位 Windows 无法运行（可以改用 Python 版）
- 字体资源无法自制，必须有官方中文版游戏才能完整复现
- 坐标标定是人工的，换字体或改分辨率后需重新标定

## 免责

本项目仅用于学习游戏资源打包格式与本地化技术。使用前请确认你拥有该游戏的
合法副本。所有游戏素材版权归 PopCap Games / Electronic Arts 所有。

仓库本体（代码与文档）以 MIT 提供，翻译文本（`patches/`）以
CC BY-NC-SA 4.0 提供。Release 中的数据包仅供个人汉化使用，请勿二次分发
或用于商业用途。
