# Blender Product Modeling

English · [简体中文](README.zh-CN.md)

Turn product references into editable Blender models with Lux3D, or start from an existing scene to revise one part and check the export.

[![STONE bicycle showcase: complete model, drivetrain close-up and exploded assembly](examples/stone/showcase.gif)](examples/stone/showcase.mp4)

**STONE · Blender product showcase** — [Open the full 24-second silent film](examples/stone/showcase.mp4). The assembled bike establishes the silhouette; the drivetrain close-up and exploded view reveal how its components fit together.

## Try the offline demo

From the repository root, run the two commands below with Python 3.9+. They use a small [desk lamp built in Blender](examples/desk-lamp/build.py) with six named parts. The model is included, so you can try inspection and preview without installing Blender or opening a cloud account.

```sh
python skills/blender-product-modeling/scripts/inspect_glb.py examples/desk-lamp/desk-lamp.glb --report lamp-report.json
python skills/blender-product-modeling/scripts/build_preview.py --model examples/desk-lamp/desk-lamp.glb --provenance local --output-dir lamp-preview
```

Open `lamp-preview/preview.html` to orbit and zoom. The report lists six meshes. On repeat runs, choose fresh output paths.

## Main features

| Task | What you get |
| --- | --- |
| Reconstruct from photos | A reference plan, a provider quote before paid generation, and an inspected source model for Blender refinement. |
| Refine an editable model | Separate functional parts, adjust silhouettes, materials and markings, and compare matching camera views. A desk lamp might need its hinge and shade modeled separately so the arm can move. |
| Revise one component | Record the starting file and permitted object names. Compare revisions to detect unexpected changes elsewhere. |
| Deliver and inspect | An editable Blender scene, GLB and comparison renders. Inspect the embedded GLB resources. For fully local geometry, build a self-contained browser preview with optional part-specific views. |

## Install and try

Download this repository and copy the entire [blender-product-modeling](skills/blender-product-modeling/) folder into your Codex skills directory (usually `~/.codex/skills/`). Start a new session. An existing install under `bike-photo-3d-replica` uses the previous skill name.

**New model** — “Use $blender-product-modeling with these photos of a desk lamp. Reconstruct the silhouette and hinge in Blender. Show the Lux3D quote before submitting. Deliver the editable scene, a GLB and a side-by-side comparison.”

**Existing scene** — “Use $blender-product-modeling to change only the speaker grille in this Blender file. Preserve the enclosure and ports. Show the front view before and after.”

For new cloud generation, supply reference photos, a configured Lux3D account and an authorized budget. For Blender work, connect Blender MCP or use a local Blender executable. GLB inspection requires Python 3.9+ and can run independently. From the repository root:

```sh
python skills/blender-product-modeling/scripts/preflight.py
python skills/blender-product-modeling/scripts/build_preview.py --check-runtime
```

See the [workflow](skills/blender-product-modeling/SKILL.md), [GLB checks](skills/blender-product-modeling/references/validation.md) and [offline preview requirements](skills/blender-product-modeling/references/preview.md). Bicycles have an additional [part-by-part reference guide](skills/blender-product-modeling/references/bicycle-reconstruction.md). Preview libraries ship with [third-party notices](skills/blender-product-modeling/assets/viewer/).
