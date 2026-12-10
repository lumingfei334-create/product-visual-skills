# Blender 产品建模

[English](README.md) · 简体中文

这是一套把产品照片转成可编辑 Blender 场景的 Codex 技能。先用 3D 生成插件取得初始模型，再在 Blender 中修整轮廓、零件和材质，并用原始照片逐角度对照。当前提供 **Lux3D** 云端流程；已有模型也可以直接进入 Blender 返修或 GLB 检查。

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
