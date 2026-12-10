---
name: blender-product-modeling
description: Reconstruct products from reference photos with Lux3D and Blender, refine an existing editable scene, or inspect and preview its GLB export. Use for product visualization and scoped component revisions.
---

# Blender Product Modeling

Choose the route that matches the requested deliverable. Communicate in the user's language.

## Photo reconstruction

Identify the product variant, primary views, known dimensions and required details. Match the silhouette first. Compare landmarks at joints, openings, handles and contact points. Treat occluded geometry as an estimate and report scale as approximate unless a measurement anchors it. For a bicycle, consult the [reconstruction guide](references/bicycle-reconstruction.md) and [bicycle QA checklist](references/bicycle-qa.md).

Use the [environment guide](references/environment.md) for Blender and Lux3D setup. Follow the [Lux3D generation and delivery contract](references/execution-and-delivery.md) when submitting a cloud task or reusing a generated asset. Bind the quote to the selected inputs and settings, obtain spending authority, then verify the downloaded source. Keep provider records with the project. Other providers need their own documented integration.

## Blender modeling and revision

For a supplied scene, open the latest accepted revision and retain the original. Use Blender MCP or a local Blender process. For a narrow change, record the baseline and allowed objects with `scripts/prepare_revision.py`; choose prefixes that actually exist in the scene. A local edit alone requires no new generation.

Organize geometry by function. On an articulated lamp, separate the base, arm, hinge and shade. On a speaker, preserve the grille depth, port openings and enclosure silhouette. Check part interfaces, material boundaries and proportions in matching orthographic and oblique views. Compare against the original references and check the rest of the assembly for unintended changes.

## Inspection and delivery

For GLB inspection alone, run the Python [standalone inspector](references/validation.md). For scene revisions, use the Blender scope comparison described there. Export the approved scene, packed resources, GLB and relevant renders. Report which views and dimensions were verified, where references were ambiguous, and any checks still outstanding.

For fully local geometry, follow the [offline preview guide](references/preview.md); use overview by default and configure detail views from actual mesh names. For a model retaining generated geometry, preserve its origin and use the provider's source-aware delivery workflow. Verify the delivered file opens and check any promised browser interactions.
