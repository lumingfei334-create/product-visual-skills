# 产品视觉创作 Skills

面向产品展示的三维创作工作流。每个 skill 独立存放，可以按需安装。

## 从自行车产品照到可编辑的 3D 模型

[bike-photo-3d-replica](skills/bike-photo-3d-replica/SKILL.md) 面向自行车产品展示。用不同角度的参考照片确定车架轮廓、配色和零件位置，通过 Lux3D 获取初始三维参考，再在 Blender 中修整。它也适合已有模型的局部返修，例如只调整车座轮廓，再检查车架、车轮是否被误改。

### 使用准备

1. 下载仓库，把整个 `skills/bike-photo-3d-replica` 文件夹复制到自己的 Codex skills 目录（默认是用户主目录下的 `.codex/skills/`），然后新开一个会话。
2. 准备同一车型、同一配色的侧面、正面和细节照片。标明必须还原的部位，以及照片中看不清的部分。
3. 完整的新建模流程需要 Python、Blender、可用的 Lux3D 插件及云端账户。云端生成可能消耗点数，先查看实时报价。Blender 连接方式和浏览器预览检查依赖见[环境说明](skills/bike-photo-3d-replica/references/environment.md)。

### 示例请求

> 使用 bike-photo-3d-replica，根据附件中的同款自行车照片制作产品展示模型。优先还原车架轮廓、前叉配色和车把走线。请先给出云端报价，等我确认预算。完成后交付可编辑的 Blender 文件、GLB 和侧视对比图。

### 已有模型的局部返修示例

> 使用 bike-photo-3d-replica，沿用上次已交付的工程和云端任务记录。请按新的侧面照片只修车座轮廓，保留车架和传动系统；交付修改前后的同角度对比图。

### 先体验本地检查

在仓库根目录运行以下命令即可检查本机环境与随包预览组件。这两步不提交云端任务。

```sh
python skills/bike-photo-3d-replica/scripts/preflight.py
python skills/bike-photo-3d-replica/scripts/build_preview.py --check-runtime
```

已有模型可继续使用 [GLB 与修改范围检查](skills/bike-photo-3d-replica/references/validation.md)。生成离线网页前，请先核对交付模型的来源是否符合[预览工具的适用条件](skills/bike-photo-3d-replica/references/preview.md)。

### 当前发布范围

本仓库包含工作流、辅助脚本和预览组件。此次发布验证了 Python 脚本语法、环境检测及预览组件完整性；尚未在全新环境完成从照片到成品的云端实测。第三方组件的来源和许可随[预览组件](skills/bike-photo-3d-replica/assets/viewer/)提供。
