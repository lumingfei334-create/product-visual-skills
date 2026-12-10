# Blender 产品建模

[English](README.md) · 简体中文

通过 Lux3D 和 Blender 将产品参考图做成可编辑的模型；也可以从已有工程开始，只修改指定部件，再检查最终导出。

[![玄石 STONE 模型演示：整车轮廓、传动特写和零件分解](examples/stone/showcase.gif)](examples/stone/showcase.mp4)

**玄石 STONE · Blender 产品展示**　[打开完整 24 秒无声成片](examples/stone/showcase.mp4)。整车镜头展示轮廓，传动特写和分解视图展示零件之间的装配关系。

## 试用离线演示

在仓库根目录用 Python 3.9+ 运行下面两条命令。示例是一盏[用 Blender 搭建的台灯](examples/desk-lamp/build.py)，包含六个有名称的部件。仓库已附模型，可以直接体验检查和预览，无需安装 Blender 或开通云端账号。

```sh
python skills/blender-product-modeling/scripts/inspect_glb.py examples/desk-lamp/desk-lamp.glb --report lamp-report.json
python skills/blender-product-modeling/scripts/build_preview.py --model examples/desk-lamp/desk-lamp.glb --provenance local --output-dir lamp-preview
```

打开 `lamp-preview/preview.html` 即可旋转、缩放模型，检查报告中可看到六个网格。重复运行时请使用新的报告名和输出目录。

## 主要功能

| 任务 | 能得到什么 |
| --- | --- |
| 从照片重建 | 整理参考图、在付费生成前核对报价、检查云端模型，再进入 Blender 精修。 |
| 精修可编辑模型 | 拆分功能零件，校正轮廓、材质和标识，并用相同角度复核。以台灯为例，转轴和灯罩可独立建模，便于调整灯臂。 |
| 局部返修 | 记录基准文件与允许修改的对象，对比版本，检查其他部件是否被意外改动。 |
| 交付与检查 | 输出 Blender 工程、GLB 和对比渲染，检查 GLB 内嵌资源。几何全部由本地制作时，可生成独立运行的网页预览，并添加零件特写。 |

## 安装与示例

下载仓库，将完整的 [blender-product-modeling](skills/blender-product-modeling/) 文件夹复制到 Codex 技能目录（通常为 `~/.codex/skills/`），新开会话即可。旧版安装目录名为 `bike-photo-3d-replica`，新版使用新名称。

**首次建模**：“使用 $blender-product-modeling，根据这些台灯照片还原轮廓和转轴。提交前先给我看 Lux3D 报价。交付可编辑工程、GLB 和侧面对照图。”

**已有工程**：“使用 $blender-product-modeling，只调整音箱模型的前网罩，保留箱体和接口。给我看修改前后的正面对照。”

新建云端任务需要参考图、已配置的 Lux3D 账号和获授权的预算。Blender 阶段可连接 Blender MCP 或使用本地可执行程序。GLB 检查可用 Python 3.9+ 独立运行。在仓库根目录执行：

```sh
python skills/blender-product-modeling/scripts/preflight.py
python skills/blender-product-modeling/scripts/build_preview.py --check-runtime
```

参阅[完整工作流](skills/blender-product-modeling/SKILL.md)、[GLB 检查](skills/blender-product-modeling/references/validation.md)和[离线预览条件](skills/blender-product-modeling/references/preview.md)。自行车项目另有[部件还原指南](skills/blender-product-modeling/references/bicycle-reconstruction.md)。预览组件随附[第三方许可](skills/blender-product-modeling/assets/viewer/)。
