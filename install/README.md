# install · 一键安装

`install.bat` 做三件事：找游戏目录 → 备份 `main.pak` → 覆盖汉化包。

## 用法

1. 把汉化包 `main.pak` 和 `install.bat` 放在同一个目录
2. 双击 `install.bat`
3. 从 Steam 启动游戏

查找顺序：

1. `install.bat` 所在目录（如果你把它放进了游戏文件夹）
2. Steam 注册表 `HKCU\Software\Valve\Steam` 的 `SteamPath`
3. Steam 注册表 `HKLM\...\Valve\Steam` 的 `InstallPath`
4. 扫描 C~J 盘的常见路径（`Steam\`、`SteamLibrary\`、`steamapps\common\` 等）
5. 都找不到 → 让你粘贴 `Bejeweled 3` 文件夹的完整路径

## 行为

- `main.pak.bak` **已存在时不会覆盖**——它是你的英文原版备份，重复运行不会
  把它冲掉
- 备份失败时直接中止，不会只改一半
- 复制失败（游戏正在运行、文件被占用）会提示关闭游戏后重试

## 卸载

删掉 `main.pak`，把 `main.pak.bak` 改名成 `main.pak`。

## 手动安装

不想用脚本就三步：退出游戏 → `main.pak` 改名 `main.pak.bak` → 汉化包放进去
改名 `main.pak`。

## 注意

- 请先完全退出游戏，否则文件被占用会复制失败
- Steam「验证游戏文件完整性」会把 `main.pak` 还原成英文版，校验后重新装一次
- 装汉化不影响存档
