# Blender Product Modeling

English · [简体中文](README.zh-CN.md)

A Codex skill for turning product photographs into editable Blender scenes with a 3D generation plugin. Use a plugin-generated model as a starting point, refine the visible parts in Blender, and compare the result with the original photographs. The included cloud workflow targets **Lux3D**. The Blender revision and GLB inspection tools also work with an existing asset.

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
