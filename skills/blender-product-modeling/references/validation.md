# Local validation helpers

Both tools read local files and write a **new** JSON report. They never upload files, read credentials, overwrite existing reports, or save a `.blend`. Use a fresh report filename and an existing output directory. A reported failure is a finding to investigate; do not widen allowed scope simply to obtain a pass.

## Compare the allowed editing scope

`compare_blend_scope.py` must run inside Blender, not system Python. Use a compatible Blender version for both input files; the helper was exercised in Blender 5.2.1. It compares meshes in the named scene, or the saved active scene when the scene option is omitted. Non-mesh objects are listed as ignored.

POSIX example (Linux/macOS; put the installed `blender` executable on `PATH`, or use its full path):

```sh
blender --background --factory-startup --disable-autoexec \
  --python /path/to/skill/scripts/compare_blend_scope.py -- \
  /path/to/before.blend /path/to/after.blend \
  --old-scene Product_before --new-scene Product_after \
  --allow-prefix Transmission. --allow-name Chain \
  --exclude-collection Presentation \
  --report /path/to/qa/scope-check.json
```

On Windows PowerShell, pass the same arguments on one line, invoking a quoted executable with `&`, for example `& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background ...`. Paths and scene/collection names containing spaces must be quoted. The helper has no built-in Blender executable path.

- **Default allowed scope is empty.** Repeat `--allow-prefix` and `--allow-name` to permit only user-authorized object changes. Matching is case sensitive; prefixes are literal, not glob patterns. An empty selector is rejected.
- No collection is excluded by default. Repeat `--exclude-collection` with exact collection names to exclude objects belonging to those collections or descendants. An object also linked elsewhere is still excluded. Missing requested collections are recorded in the report.
- Exit `0`: all non-allowed meshes are unchanged. Exit `1`: unexpected additions, removals or changes. Exit `2`: comparison error, including unreadable/unsupported image resources. An error is not a completed check.
- The report records input hashes, selected scenes, selectors, ignored objects, unexpected differences by object and field, and the changes inside the allowed scope.

The comparison covers mesh coordinate/topology arrays, normals and named attributes, vertex-group weights, shape keys, UV layers, material slots and face assignments, effective linked shader nodes and image bytes, object transforms and visibility, and **modifier RNA settings and nested properties**, including custom Geometry Nodes inputs and linked node groups. Thus changing only a Bevel modifier's width is a change even if object vertices and modifier names are identical. Node-based material `diffuse_color` is ignored because it is a viewport swatch; actual render-node inputs remain checked.

Limits: this is exact saved-data comparison at the current frame, not proof of identical appearance. It does not compare global render/world/camera settings, animation playback, evaluated simulation/cache results, drivers, or every external dependency's contents. Modifier object references include target names and transforms, but this is not a complete dependency-graph validator. A pass does not establish correct physical dimensions. New Blender RNA/property types may fail explicitly and require helper maintenance; do not silently skip such errors.

## Inspect an embedded GLB

`inspect_glb.py` uses Python 3.9+ standard library only. No Blender, Lux3D runtime, API key, or network connection is required.

```sh
python3 /path/to/skill/scripts/inspect_glb.py /path/to/scene.glb \
  --report /path/to/qa/glb-check.json
```

On Windows, use `py -3` or the installed Python executable. Optional `--expected-sha256 HASH` checks that the bytes are the intended export. `--output` is an alias of `--report`. Exit `0` means the bounded inspection passed; exit `1` writes a failed report with an error. Invalid CLI arguments or an existing report path exit `2`.

The supported delivery profile is GLB 2.0 with one JSON chunk followed by one embedded BIN chunk, one buffer, and all images in BIN bufferViews. It checks container sizes and padding, bufferView ranges, accessor ranges/strides/alignment including sparse data, mesh index values and basic resource references. Embedded PNGs receive signature, chunk CRC, zlib and noninterlaced scanline checks. JPEGs receive only start/end-marker checks; JPEG pixel decoding is explicitly **not performed**. The report hashes input bytes before and after reading and lists each embedded image's checks.

Unsupported inputs fail with a reason: external/data-URI resources, Draco or Meshopt compression, image types other than PNG/JPEG, and containers outside the single-BIN profile. Some of these can be valid glTF; failure means they are outside this helper's supported inspection, not automatically corrupt. Extension semantics, hierarchy cycles, animation/skinning, complete numeric validity, image appearance, browser loading and visual fidelity are not validated. They are listed under `notChecked`, never represented as passed checks.

## Acceptance procedure

Run scope comparison on the exact final `.blend` files and GLB inspection on the exact delivered GLB. Resolve unexpected changes by inspecting the named field; rerun after the correction, writing a new report. Then open/render the final export and compare it with the permitted source photos. Structural pass and visual pass are separate requirements; neither certifies one-to-one dimensions without measurements.

When maintaining these helpers, test both success and failure: known authorized edits should pass the allowed scope but fail with no allowed selectors; a changed non-allowed modifier width must fail; a valid embedded GLB should pass and a truncated fixture should fail. Keep fixtures and reports in a temporary directory, not among original source assets.
