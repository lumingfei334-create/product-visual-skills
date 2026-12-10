# Portable local-model preview

Use this helper for geometry honestly produced locally. `--provenance local` records that declaration; a filename or an empty cloud field is not proof. A mixed asset that retains generated source geometry belongs in its source-aware delivery workflow (for Lux3D, use the official scene binding). Preserve truthful provenance. The builder rejects recognized nonempty source-inheritance fields and does not remove or rewrite them.

This local viewer is a delivery option after the required quoted cloud-generation stage, including when subsequent Blender reconstruction replaces all inherited geometry. It is not a local-only alternative to that stage; retain the actual cloud task, quote and inspected-source records separately.

## Build

Requirements: Python 3.8+ and this skill folder. The vendored Three.js runtime needs no plugin installation, package download, or network access.

```sh
python3 "$SKILL_DIR/scripts/build_preview.py" \
  --model /path/to/final-model.glb \
  --output-dir /path/to/new-delivery \
  --provenance local \
  --title '自行车 · 第三版' --revision v03 \
  --views overview,drivetrain,derailleur
```

`SKILL_DIR` denotes the installed skill directory. `--help` runs without external dependencies. `--check-runtime` verifies the vendored library only; it does not certify a model or browser behavior. The default is `--views overview` with a neutral title and revision. Use `--subtitle` for a project-specific description.

The output directory must be new. Outputs: self-contained `preview.html`, unchanged `scene.glb` bytes, `local-preview.json`, `runtime-provenance.json`, and full license files. The record initially says `built-awaiting-browser-verification`. Input expects a complete GLB with embedded buffers/images and PNG/JPEG textures; Draco and KTX2 need other decoder resources and are rejected. Structural checks in this builder are limited to the container and resource/provenance boundary; run the separate GLB inspector for buffer/accessor validation.

## Detail selectors

View IDs and order are configurable. `overview` must come first. Built-in optional modes use these conventions:

| Mode | Default mesh-name groups |
| --- | --- |
| `saddle` | Prefix `Saddle` or `Seat_Cushion`; exclude names containing rail/clamp/reflector/bracket |
| `drivetrain` | Require all four groups: `DT_Chain*`, `DT_Crank*`, `DT_Cassette*`, `DT_Derailleur*` |
| `derailleur` | `DT_Derailleur*` |
| `logos` | `PhotoDecal*`, excluding wheel/rim |

Prefix matching applies Unicode NFKC normalization, lowercases, and retains Unicode letters and numbers while removing punctuation. Chinese mesh names and prefixes such as `后拨` are supported; punctuation-only prefixes are rejected rather than matching everything. Name mesh objects accordingly, or supply `--focus-config /path/to/focus.json`. Each provided view replaces that view's whole specification; new ASCII view IDs are allowed, with labels in any language. No mode assumes a brand, color, or measured bicycle size.

```json
{
  "rear": {
    "label": "后轮组件",
    "direction": [-0.15, 0.12, 1.0],
    "groups": [
      {"name": "cassette", "prefixes": ["RearCassette"]},
      {"name": "derailleur", "prefixes": ["RearDerailleur"]}
    ],
    "excludeContains": ["helper", "guide"],
    "maxExtentFraction": 0.8
  }
}
```

Then select `--views overview,rear`. Every group requires at least one actual imported mesh; prefixes inside a group are alternatives. A missing group disables that requested view and makes browser QA fail. Camera targets come from matching meshes' own world-space vertices, never guessed positions; excluded child meshes do not expand a selected parent's detail bounds. Ordinary morph/skinning and instanced transforms are evaluated; per-instance morph detail geometry must be baked first. `direction` is a nonzero vector in exported glTF coordinates; Blender X-forward/Y-lateral/Z-up normally exports as X-forward/Y-up/Z-lateral. `maxExtentFraction` is the upper bound for the detail-bounds diagonal relative to the whole model in QA (default 0.8; configurable up to 1). It prevents an accidental whole-model selection from masquerading as a closeup.

## Browser verification

Requirements: Node 18+, existing `playwright-core`, `pngjs`, and an existing compatible Chromium. Resolve modules normally (including standard `NODE_PATH`) or pass an existing node_modules directory. If Playwright's expected Chromium is absent, explicitly provide another existing compatible executable. Neither helper installs software silently.

```sh
node "$SKILL_DIR/scripts/check_preview.cjs" \
  --preview /path/to/new-delivery/preview.html \
  --output-dir /path/to/new-qa \
  --node-modules /path/to/existing/node_modules \
  --chromium /path/to/existing/chromium
```

This launches a fresh headless process and isolated context, never the user's browser. HTTP/WebSocket traffic is blocked. It checks the header, embedded model hash, actual WebGL pixels, requested object groups and bounds, real pointer rotation, wheel zoom, and **real mouse reset**. Camera-change counts and screenshot pixel changes are required; reset must restore the initial framing. Buttons remain outside the canvas captured by OrbitControls.

Success produces `local-preview-check.json` with `status: passed` and screenshots. Failed checks exit nonzero and retain a failure report and available evidence. An existing QA directory is refused rather than overwritten. Dependency errors are also reported when a fresh output directory can be created. `--help` requires no Playwright or PNG module.

Review the real screenshots before delivery. Browser checks certify rendering and interaction, not photographic identity, engineering tolerance, or fabrication readiness. Keep build and QA records together; only update a delivery's verification status using the actual successful report and matching file hashes. Record visual review separately and only after viewing the images. If a check fails, inspect its report, fix the actual cause, and use a fresh QA directory; do not weaken pixel thresholds or fake a pass.

## Runtime licenses

`assets/viewer/library-prefix.js` is the unchanged verified library prefix from the installed source bundle. The original cloud application entry point is excluded. `provenance.json` records the relative source, hashes, library version, included loader classes, and license scope. Original copyright notices, MIT texts, and the accompanying Apache license file are retained. Separate Draco/Basis decoder resources are not bundled. Runtime hashes protect the tested internal aliases; an intentional library upgrade requires rechecking aliases and real browser behavior.
