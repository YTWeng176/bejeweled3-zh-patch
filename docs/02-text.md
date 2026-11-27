# 02 · 文本汉化：字符串表与配置文件

界面上能看到的文字分两处：**字符串表** `properties\default.xml` 和
**若干配置文件**。两处的改法完全不同。

## 2.1 字符串表 default.xml

它是一张扁平表，每行一条，共 587 条：

```xml
<String id="1">^FF6600^Bronze^FFAACC^</String><!-- Badge::GetBadgeLevelName:136 -->
<String id="10">Clear %s Lightning gems&cr;^FFFF00^Highest Level</String>
```

### 为什么不能整包替换

最直觉的做法是拿官方中文版的 `default.xml` 覆盖进去。**实测直接崩**
（Access Violation 0xc0000005，卡在 PopCap Fatal Error 框，启动 4 秒退出）。

失败组合试过很多种：只换 `properties\` 全 13 个文件、`properties + fonts`、
`properties + fonts + 全部中文独有文件`——全部崩溃。而只要**逐条替换
`<String>` 的文本内容**、文件其余结构（注释、顺序、属性、BOM）完全不动，
就正常。

推测是引擎对该文件做了某种校验或按行号索引，替换内容不改变结构所以安全。
具体机制没有查证，但「只改内容、不动结构」这条规则在多次试验里稳定成立。

### 注入实现

```python
RE_STRING = re.compile(r'<String id="(\d+)">(.*?)</String>', re.S)

def repl(m):
    sid = m.group(1)
    return f'<String id="{sid}">{table[sid]}</String>' if sid in table else m.group(0)

new_xml = RE_STRING.sub(repl, old_xml)
```

正则用非贪婪 `(.*?)` 且开启 `re.S`——条目是单行的，但文本里可能出现被转义
过的内容，非贪婪更稳。

### 编码：别把 BOM 弄丢

Steam 英文原版的 `default.xml` **没有 BOM**（`<?xml` 直接开头），而用中文包
做对照时会发现它有 BOM。这是个容易忽略的细节：用
`.decode("utf-8-sig")` 会把 BOM 吃掉，写回时文件就少 3 字节。

想让输出严格保持与输入一致，用裸 `utf-8` 解码——BOM 会作为 `\ufeff` 留在
字符串开头，正则替换不碰它，`encode("utf-8")` 时自动还原：

```python
xml = pak.get("properties\\default.xml").decode("utf-8")
...
pak.set("properties\\default.xml", RE_STRING.sub(repl, xml).encode("utf-8"))
```

`default.xml` 带不带 BOM 都能加载（它的编码由 XML 声明决定），但如果目标是
「重建结果与原来逐字节一致」，这个细节必须处理。

而 `quest.cfg` / `secret.cfg` / `tips.txt` / `ranks.txt` 这类**纯文本**配置
**必须带 BOM**，否则中文全部显示为空白——详见下一节的实测记录。

### 导出翻译表

```bash
# 从中文版 pak 导出，并与英文原版比对，只保留真正变化的条目
python tools/strings.py export 中文版.pak zh.json --base 英文原版.pak
# -> 531 条有变化

# 应用到英文版
python tools/strings.py apply 英文原版.pak zh.json 输出.pak
```

仓库里的 `patches/ui_strings.zh.json` 就是这么来的，键是 id，值是文本。

### 文本里的控制符

| 标记 | 含义 |
|---|---|
| `^RRGGBB^` | 切换文字颜色，后面所有文字变成该色，直到下一个标记 |
| `&cr;` | 换行 |
| `&nbsp;` | 不换行空格 |
| `%s` `%i` `%d` | 格式化占位符，**顺序和数量必须保留** |

翻译时最常犯的错是漏掉 `^XXXXXX^` 配对，导致后半句颜色串掉；或者漏掉
`%s`，运行时格式化直接把字符串吞掉。

## 2.2 配置文件

| 文件 | 内容 | 条数 |
|---|---|---|
| `properties\quest.cfg` | 任务模式的标题、描述、帮助文本、教程 | 92 个字段 |
| `properties\secret.cfg` | 隐藏模式描述、收藏品名 | 约 55 条 |
| `properties\tips.txt` | 加载界面的提示语 | 12 条 |
| `properties\ranks.txt` | 段位名 | 131 条 |

这些是**整文件替换**——它们不做编译校验，结构一致就能直接换。
文件放在 `patches/properties/` 下，目录结构对应 pak 内路径。

### BOM：cfg / txt 不带 BOM，中文全是空白

这是本项目耗费最久的一个坑，症状极具迷惑性：

- 任务弹窗的标题、描述**只剩数字**，中文一个字都不显示（英文原版正常）
- 同一个弹窗里的按钮「确认」却是中文，一切正常
- 菜单、设置、成就等界面文字全部正常

原因不在字体：把字体图集里的字形裁出来看，`humanst19`、`flaregothicbold42`
里「冰风暴」三个字都在，`.cfw2` 缓存也是中文版（182 KB vs 英文版 18 KB）。

真正的原因在**文件开头 3 个字节**。官方中文版的 `quest.cfg` 以
`EF BB BF`（UTF-8 BOM）开头，而脚本生成的补丁文件没有 BOM：

```
官方中文 quest.cfg : ef bb bf ...   CRLF
自己生成的 quest.cfg: 0a 23 20 ...   LF      ← 中文全空白
```

引擎对 `.xml` 靠 XML 声明判断编码，对 `.cfg` / `.txt` 只能靠 BOM 判断。
没有 BOM 就按系统代码页（GBK）解码，UTF-8 的中文字节被解成
`鍐版毊` 这类生僻字——它们不在字体子集（1092 字）里，于是逐字画不出来，
整段变成空白。数字和空格是 ASCII，两种解码结果一致，所以永远正常显示。

这解释了为什么「按钮正常、正文空白」：按钮文案来自 `default.xml`（带 BOM），
正文来自 `quest.cfg`（没 BOM）。

修法只有一条：**所有中文纯文本配置写作 UTF-8 with BOM，行尾 CRLF**。

```python
b = open(path, 'rb').read()
if b.startswith(b'\xef\xbb\xbf'):
    b = b[3:]
b = b.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
open(path, 'wb').write(b'\xef\xbb\xbf' + b)
```

写入 pak 时用原始字节 `pak.set(path, data)`，不要经过任何 decode/encode，
否则 BOM 会被悄悄吃掉。

### quest.cfg 的坑

官方中文版的 `quest.cfg` 和 Steam 新版的 `defaultquest.cfg` **结构不同**
（新版拆了文件、加了字段）。所以不能整个覆盖，要按 `Quest "..."` 块对齐，
逐字段替换。当时是脚本按块解析、字段名匹配后替换值，92 个字段全部对上。

### 一条重要原则：以官方译法为准

翻译 `secret.cfg` 时曾把 `Goal = "..."` 这类字段也译了，结果游戏里逻辑
异常。原因是 `Goal` 不是显示文本，而是**内部标识**。

判断标准：看官方中文版有没有译这个字段。官方译过就跟着译，没译就保持。

### TitleText：任务标题的真正来源

`Quest "Ice Storm"` 里的名字**不是显示名**，是内部标识。官方中文版给每个
任务额外加了一行 `TitleText`，这才是界面上看到的标题：

```
Quest "Ice Storm"
TitleText = "冰风暴"          ← 显示这个
Description = "在冰层到达\n棋盘顶端之前匹配\n150颗宝石"
```

**缺 `TitleText` 时，引擎回退显示 `Quest` 的内部名**，于是所有任务标题都是
英文的 Ice Storm / Poker / Butterflies —— 看起来像「官方就是这么设计的」，
其实只是漏了一个字段。

官方中文 `quest.cfg` 的 40 个任务块**全部**带 `TitleText`，`secret.cfg` 的
隐藏模式也有（Poker → 牌局、Ice Storm → 冰风暴）。补上之后标题就是中文。

这一点也纠正了一个曾经的误判：早期以为「Poker 标题保持英文是官方行为」，
实际官方显示的是「牌局」，只是我们的包缺了 `TitleText` 字段。


## 2.3 无法通过文本层解决的部分

改完上面这些,界面文案基本全中文了,但截图里 Poker 模式的计分表
（Flush / Four of a Kind / Full House …）依然是英文。

去 `secret.cfg` 里找,只有一行注释提到 Flush,没有任何计分表文案。因为这些
文字**直接烧在图片像素里**。见 [04-images.md](04-images.md)。
