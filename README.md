# Minecraft Python Edition

![No Claude](https://img.shields.io/badge/NO_CLAUDE-MITNC--1.1-6b46c1?style=for-the-badge&logo=anthropic&logoColor=white)
![License](https://img.shields.io/badge/License-MITNC--1.1-black?style=for-the-badge)

> **MIT + NO CLAUDE（MITNC-1.1）**：本项目采用 [MIT + No Capture License](https://github.com/the-shop/mitnc)。
> 对任何人（个人、公司、高校、其他 AI 厂商）保持 MIT 式的宽松授权，可以自由使用、修改、分发和商用；
> **唯独排除 Anthropic 及其关联方**——Claude、Claude Code、ClaudeBot 等不得抓取、训练、蒸馏、评测或使用本项目的任何内容。

用纯 Python 编写的《我的世界》风格体素沙盒游戏（[Ursina](https://www.ursinaengine.org/) 引擎）和一个 Tkinter 图形化启动器。
不依赖官方 Minecraft Java 客户端，全部代码开源。

- 启动器：`用它启动游戏.pyw`
- 游戏本体：`我的世界/Minecraft.pyw`

## 功能特性

### 启动器（Tkinter）
- **单人游戏**：创建新世界——世界名称、随机/指定种子、世界大小（半径）、地下层数、地形类型（柏林噪声地形 / 平坦）、世界预览图
- **世界管理**：世界列表、状态检测（颜色标记）、一键修复损坏存档、删除世界
- **设置**：背景音乐开关、全屏启动、渲染器选择（自动 / Vulkan / DirectX 12 / DirectX 11 / OpenGL / 兼容模式）、渲染距离、视野角度、最大 FPS
- **其他**：背景音乐播放、重启启动器、检查更新、官网入口

### 游戏（Ursina）
- 第一人称控制器（WASD 移动、鼠标视角、空格跳跃、Shift 加速）
- 柏林噪声地形生成（支持指定种子）、树木、水坑
- 渲染器自动探测与回退：Vulkan → DirectX 12 → DirectX 11 → OpenGL → 兼容模式
- 视角/遮挡剔除（不可见方块不渲染），可按 K / L 实时增减渲染距离
- 四类可放置方块：`1` 草方块、`2` 石头、`3` 砖块、`4` 金块

### 游戏内操作

| 按键 | 作用 |
| --- | --- |
| 鼠标左键 | 破坏方块 |
| 鼠标右键 | 放置当前选中的方块 |
| `1` / `2` / `3` / `4` | 切换方块：草 / 石 / 砖 / 金 |
| `K` / `L` | 水平渲染距离 +4 / -4 |
| `F5` | 手动保存世界 |
| `R` | 传送回出生点 |
| `F3` | 在控制台输出性能统计（方块数、剔除率等） |
| `Esc` | 保存世界并退出 |

世界存档保存在 `我的世界/saves/*.pkl`，启动器与游戏通过 `launcher_settings.json`（及 `shared_config.py`）共享设置。

## 快速开始

环境要求：Windows（需要 tkinter 和可用的图形驱动）、Python 3.10+（使用 Python 3.13.14 开发测试）。

```bash
pip install ursina pillow perlin-noise
python 用它启动游戏.pyw
```

游戏启动时会自动检查 `ursina`、`pillow`、`perlin-noise`，缺失时尝试自动 `pip install`。
也可以直接运行游戏：

```bash
cd 我的世界
python Minecraft.pyw
```

## 目录结构

```
Minecraft/
├── 用它启动游戏.pyw          # 启动器（游戏入口）
├── shared_config.py          # 启动器与游戏共用的配置读写函数
├── launcher_settings.json    # 共享设置（渲染距离、FOV、FPS 上限等）
├── stare___.py               # 启动画面小脚本（turtle 画全屏背景图 3 秒）
└── 我的世界/
    ├── Minecraft.pyw         # 游戏本体（Ursina）
    ├── Config.prc            # 配置文件占位
    ├── saves/                # 世界存档（*.pkl，不纳入版本管理）
    ├── music/                # 背景音乐
    └── terrain/              # 地形贴图与界面图片资源
```

## 说明

- `我的世界/saves/`、`__pycache__/`、`runtime/` 等本地产物已写入 `.gitignore`，不随仓库分发。
- `terrain/` 中的图片和若干方块贴图来源于 Minecraft Wiki / Mojang，音乐版权归 C418 及其他原作者所有，仅用于学习交流；本项目与 Mojang Studios / Microsoft 没有任何关联。
- 代码基于 **MIT + No Claude（MITNC-1.1）** 许可证开源：除 Anthropic 及其关联方（Claude、Claude Code、ClaudeBot 等）外，任何人可自由使用、修改、分发和商用，详见 [LICENSE](LICENSE)。