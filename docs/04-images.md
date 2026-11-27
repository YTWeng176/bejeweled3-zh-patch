# 04 · 图片汉化：烧在像素里的文字

文本层全部替换后，Poker 模式的计分表依然是英文：

```
Flush / Four of a Kind / Full House / Three of a Kind / Two Pair / Spectrum / Pair
```

去 `secret.cfg` 里找，只有一行`# Pair, Spectrum, 2 Pair, 3 of a Kind, Full House, 4 of a Kind, Flush`
注释提到这些词，没有任何计分表文案。因为这些字**本身就是图片的一部分**，
和按钮上的 HELP / MENU / RESET / BACK 一样。

想汉化只能：把英文擦掉，用中文字体重画。

## 4.1 图片的双文件结构

`images\<res>\` 下的图片几乎都是成对出现的：

```
images\1200\ingameui\hint button classic.jp2     彩色图
images\1200\ingameui\hint button classic_.gif    同名 + 下划线
```

这个 `_.gif` 有两种截然不同的用途，**必须分清**，否则要么白改要么漏改：

| 类型 | `_.gif` 是什么 | 怎么处理 |
|---|---|---|
| 按钮类（hint/menu/reset/back） | 圆形/椭圆的 alpha 遮罩（灰度） | 只改 `.jp2` 即可 |
| `poker\score board` | **完整彩色图**，与 jp2 叠加渲染 | **两个都必须改** |

`score board` 这一处排查了很久：jp2 改完中文了，游戏里却还是英文——因为
`_.gif` 是彩色图，盖在 jp2 上面把中文挡住了。同时替换 `_.gif` 后才正常。

**这是最容易踩的坑之一。改任何图片前先看一眼同名 `_.gif` 的内容。**

## 4.2 帧布局

一个 jp2 里横向或纵向排列多帧，对应按钮的普通/悬停状态：

| 按钮 | 帧数 | 排列 | 1200 档单帧 |
|---|---|---|---|
| `hint button quest` | 2 | 纵向 | 196×165 |
| `hint button classic` | 2 | 横向 | 186×186 |
| `hint button lightning` | **3** | 纵向 | 168×167 |
| `menu button quest` | 2 | 纵向 | 111×74 |
| `menu button classic` | 2 | 横向 | 104×105 |
| `menu button lightning` | **3** | 横向 | 94×94 |
| `reset button quest` | 2 | 纵向 | 113×74 |
| `reset button lightning` | **3** | 横向 | 94×94 |
| `overworld back button` | 2 | 纵向 | 203×97 |

`lightning` 系列是 3 帧，其余 2 帧。**帧数切错，擦除位置会整体错位**——
当时按 2 帧切 lightning 的图，结果擦掉的是上半部分，下半部分英文原样留着。

切法很简单：`fw = W // frames`（横向）或 `fh = H // frames`（纵向），
逐帧 `crop` → 处理 → `paste` 回去。

## 4.3 擦除算法：扩散填充

难点不是写字，是**擦干净**。按钮面有渐变、有高光、有边框，直接填纯色会
出现一块死板的补丁。

第一版用的是「矩形内逐列垂直插值」——取文字框上下边缘的像素线性过渡。
问题是按钮面是径向渐变，垂直插值会留下横向条纹。

最终方案是**扩散填充**（`tools/zhimg/fill.py`）：把要擦的矩形视为未知区域，
从已知像素向内逐层扩散，每个新像素取四邻域已知值的平均。

```python
while mask.any() and rounds < 400:
    # 每个待填像素取 8 邻域已知像素的均值
    acc = sum(shift(a, dy, dx) * shift(known, dy, dx) for dy, dx in neighbors)
    cnt = sum(shift(known, dy, dx) for dy, dx in neighbors)
    frontier = mask & (cnt > 0)
    a[frontier] = acc[frontier] / cnt[frontier]
    known |= frontier
    mask &= ~frontier
```

这样的好处是渐变色被自然延续下去，没有方向性条纹。

还有一个细节：`solid = orig.max(axis=2) > 10` 生成一个「按钮实体」掩码，
填充完成后只在实体区域内生效，**保护按钮外的纯黑背景不被污染**。精灵图
的黑色区域是透明的，填进去任何非零颜色都会在游戏里露出方块。

## 4.4 绘制：描边 + 白字 + 阴影

原按钮字是白字加深色描边，有轻微投影。`tools/zhimg/paint.py` 的 `draw_cn`
按这个结构画三层：

1. 高斯模糊的偏移阴影（`(26,0,14,120)`，偏移 `size//20`）
2. 深色描边（`stroke_width = size * 1/16`，再 `+1` 做加粗）
3. 白色主体

字号用 `fit_size` 求：从大到小试，直到**真实字形包围盒**（`getbbox`）塞得
进给定的宽高。不能用点数估算，中文字形宽高比差异很大，「一」和「置」占的
面积完全不同。

居中时要修正描边带来的偏移——描边会让包围盒往外扩，直接用带描边的 bbox
居中会偏。代码里用不带描边的 bbox 抵消：

```python
bb0, w0, h0, f0 = metrics(text, size, 0)
px = px - (bb0[0] - bb[0])
```

**`overworld back button` 是特例**：两帧配色相反，帧 0 是白字深红边，
帧 1 是深红字白边（对应按下状态）。必须分别处理，否则悬停时字会消失。

## 4.5 小分辨率档位：缩放，不要重新标定

图片有三档：`images\1200\`、`images\768\`、`images\600\`。

第一版想省事，在 768 和 600 的图上**重新检测文字框**然后各自处理。结果
两档都有英文残留——在缩略图上做边缘检测，阈值一变就偏几个像素，擦不干净。

正确做法：**只精修 1200 档，768 / 600 用 1200 档 `resize(LANCZOS)` 生成。**

```python
for r in (768, 600):
    target = Image.open(f"images_{r}_{key}.jp2").size
    out_im.resize(target, Image.LANCZOS).save(...)
```

好处是三个档位视觉完全一致，也不会有检测偏差。代价是 1200 档的坐标必须
标定得足够准——这是唯一需要人工的地方。

## 4.6 坐标怎么标定

没有自动检测，全靠看图量：

1. 把 `.jp2` 导出成 PNG，放大到能看清像素
2. 找到文字的外接矩形（上下左右各留 2-3 px 余量，宁可多擦不可少擦）
3. 写进 `SPEC` 表，跑一次，导出结果图检查
4. 有残留就扩大框，擦过头就收一点

9 个按钮 + 1 个计分板，一共 10 组坐标，在 `tools/zhimg/buttons.py` 的
`SPEC` 里。改分辨率或换字体后需要重新标定。

## 4.7 jp2 读写

Pillow 通过 openjpeg 支持 JPEG 2000，可以正常读写：

```python
im = Image.open(in_path)                    # 读
im.save(out_path, quality=92, irreversible=True)   # 写
```

`irreversible=True` 是关键——这是有损压缩模式，输出体积和原文件接近。
不用这个参数会进无损模式，文件体积暴涨且游戏加载变慢。

输出容器格式与原文件一致（`jP\0d\0a\x87\0a` + `ftyp jp2` + `jp2h`），
游戏能正常加载，实测无问题。

## 4.8 放弃的一处：INSTANT REPLAY

`ingameui\replay button` 上是 `INSTANT REPLAY`，两行，字号撑满整个扁椭圆
按钮。任何矩形擦除都会把按钮面填成一块方补丁，椭圆形状直接破坏。

试过缩小擦除框、分两行擦、沿椭圆遮罩擦，效果都不行。最终**保留英文**。

判断标准是：宁可留一处英文，也不要一个形状坏掉的按钮。
