---
name: bike-photo-3d-replica
description: 根据自行车产品照片，通过 Lux3D 和 Blender 制作可编辑的展示模型，或依据新参考图对同一工程的车座、标识和传动系统做局部返修。
---

# Bicycle Photo-to-3D Replica

Own the workflow from supplied references to a reviewed deliverable. Discover and correct supported defects yourself; do not rely on the user to enumerate errors or review every intermediate version. Respect their chosen bike/colorway, budget and scope. Communicate in the user's language.

## Choose the starting point

- **New bike or colorway:** identify the selected reference set and the features that must match. Obtain a quote tied to these inputs before starting cloud generation.
- **Revision of an existing replica:** locate the last delivered editable file, its corresponding export and the prior cloud record. Identify the requested part and the components that should remain stable, then compare the revision against that baseline.
- **Inspection of a supplied GLB only:** use the standalone inspector in [validation.md](references/validation.md). A file inspection needs neither a cloud task nor a Blender scene.

## Check environment and active project

Read [environment.md](references/environment.md). Run the portable preflight helper, discover callable tools and perform a live, non-mutating Blender MCP probe. An application, skill folder, tool name or listening port alone does not establish a working connection. Attempt supported connection/recovery when possible; record availability and connection separately.

Lux3D quotation and cloud generation are required stages of this workflow. Missing plugin/account access or a failed quote blocks the cloud stage; explain the specific remedy and continue reference analysis only as useful preparation. Do not silently substitute an entirely local workflow.

Inspect existing project records and artifacts before another generation. Resolve the latest delivered revision rather than assuming root `assembly/` is current. Never copy another project's username, paths, dimensions, task IDs, credentials or budget.

Identify the allowed references, requested outcome and baseline. Resolve visible details from supplied photos first. Ask only for information that actually blocks progress: necessary missing evidence/measurement, account access or insufficient paid authorization. Continue independent work while awaiting it.

## Establish evidence and acceptance

Read [reconstruction.md](references/reconstruction.md). Audit selected/excluded photos, establish landmarks/scale and note uncertainty. A normalized wheel diameter is not a meter; do not certify physical 1:1 dimensions without measurements.

For initial reconstruction or unrestricted refinement, inspect the whole bicycle. For an explicitly narrow revision, correct that scope and inspect the rest for regressions. Preserve accepted components unless the user's scope permits changing them.

Create an evidence-based checklist covering proportions, frame/fork, wheels, cockpit, saddle, drivetrain/brakes, logos/materials, connections and deliverables. Read [autonomous-qa.md](references/autonomous-qa.md) for the inspect–fix–recheck loop and completion gate. Generation/export success is not completion.

## Quote and generate, then refine

Read [execution-and-delivery.md](references/execution-and-delivery.md) and the installed `aholo-lux3d:lux3d` skill's current contracts. For each new replication project, obtain and show a successful provider quote for the actual selected references/settings, confirm budget coverage, then submit Lux3D generation within the user's spending authority. Download, verify and inspect the successful cloud output before Blender refinement. A quote alone or a submitted/failed task does not satisfy the cloud-generation requirement.

When continuing the same project, verify its actual quote, completed task and source-output records before reusing the completed cloud stage. This avoids duplicate generation on every local correction; a different bike/reference scope or a new cloud submission needs a fresh matching quote. Local defects or preview failures do not automatically justify paid regeneration.

Honor existing automatic-execution authority within its limits; do not repeatedly request the same authorization. A past project's budget is not a default for another project.

Create a non-overwriting checkpoint with actual component names, for example:

```sh
python3 <skill>/scripts/prepare_revision.py \
  --project <project> --revision v004 --request '<requested outcome>' \
  --baseline <baseline.blend> --baseline <baseline.glb> \
  --reference <selected-photo.jpg> --allow-prefix 'Saddle_'
```

The helper records scope/files, not proof of the required cloud stage, correctness or spending authority. Use `--copy-references` for temporary attachments. Do not reinitialize a revision or broaden an allow list merely to pass comparison.

Keep functional components editable. Agree on coordinates/interfaces before parallel work and assign distinct file ownership: photo audit, bounded component modules and preview/validation preparation can run independently. Use connected Blender MCP or an available local Blender process, preserving open work.

## Inspect, correct and verify autonomously

Render quick side/oblique close-ups and whole-bike views. Compare with original evidence, not earlier generated images. Record concrete defects and fix them without waiting for the user to point them out. Recheck affected views and regressions. Use an independent visual reviewer when available and useful.

Read [validation.md](references/validation.md). Compare baseline/final models outside permitted names/prefixes; investigate unexpected differences. Check final GLB resources/hash, textures, geometry, connections and relevant clearance. Structural validity, photographic likeness and viewer behavior are separate checks.

Export final `.blend`, embedded `.glb`, whole-bike and detail views after candidate corrections stabilize. Pack textures and retain exact construction scripts. Later model changes invalidate corresponding hashes/previews/visual checks; rerun affected checks rather than every check indiscriminately.

For a local viewer, read [preview.md](references/preview.md). Load the actual final GLB and test detail framing, rotation, zoom and mouse reset. HTML creation or still screenshots alone do not prove interaction. Never falsify cloud provenance to satisfy a delivery tool.

## Deliver the finished checkpoint

Use the completion gate in [autonomous-qa.md](references/autonomous-qa.md), then [execution-and-delivery.md](references/execution-and-delivery.md). Give the latest preview first, followed by editable Blender/GLB files, relevant renders and optional archive. Show an informative real render; summarize changes, material uncertainty, quoted budget commitments and any separately confirmed settled charges.

Keep originals/earlier versions; update the latest pointer after final files exist. Never store credentials, signed URLs or private request dumps in the skill/delivery. Optional video analysis may inform camera/style; route actual storyboard/video production to a video skill only when requested.
