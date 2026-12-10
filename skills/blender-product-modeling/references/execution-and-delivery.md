# Execution, budget, provenance and delivery

## Required quote and cloud generation

Use the installed `aholo-lux3d:lux3d` skill's current runtime and contracts. Lux3D is mandatory for this workflow. Resolve its catalog location rather than hardcoding a cache version. Do not duplicate its vendor client here.

Record the user's cumulative budget and reconcile committed, reserved and uncertain submissions using quoted amounts: remaining allowance = authorized total - committed allowance - reserved allowance. Reserve before dispatch and move the same amount to committed when submission starts, without double-counting. Freeze each attempted submission's quoted amount; failures/timeouts do not prove refunds. No amount, model tier or retry count is a default. Task budget differs from account balance, and quoted commitments are not settled charges. Installing/invoking this skill does not by itself authorize an unspecified paid charge.

For a new replication project, use the selected allowed photos and actual generation settings to request a fresh provider quote. Show the quoted model/settings, item count, credit total and available authorized budget before submission. Store the safe quote record with its timestamp, input/settings binding, non-secret account reference, region, source, uniqueId and provider validity information; omit credentials and signed URLs. A balance response, remembered price or local estimate is not a quote. If quotation fails or changes/expiry invalidate it, stop submission and obtain a valid matching quote.

With a valid quote, use the `account` returned by that same quote request to check balance/entitlements and remaining spending authority. The quote command already refreshes account facts. A later balance refresh that changes `uniqueId` invalidates that quote even before its displayed expiry; obtain a new matching quote if a refresh is necessary. If the user already authorized automatic execution within a sufficient budget, show the quote and proceed without another confirmation. Otherwise, present the concrete quote and request the missing authorization before charging. Never infer authorization from account balance alone.

Submit at least one relevant Lux3D generation for the new project, save the real task ID promptly, wait for successful completion and download/verify/inspect its actual source model before Blender refinement. Use that result as the reconstruction's starting model or an explicitly documented inspected reference. Record its contribution and shortcomings; an unrelated token generation, failed task or quote alone does not satisfy this requirement. Do not replace an unmet cloud stage with a wholly local build.

On resuming the same project, inspect its records first. A prior successful quote tied to that submission, completed generation task, input/settings identity, source output hashes and recorded inspection may satisfy the already-completed stage. An expired historical quote can document that past generation, but cannot authorize a new submission. Report reuse and historical versus incremental quoted commitments; do not charge again merely for another saddle/logo/detail correction. Missing or conflicting evidence is not a pass: recover the actual provider records/files, or obtain a fresh quote and authorized generation when recovery is impossible. A different bike/reference scope is a new job.

Recover uncertain submissions by querying rather than resubmitting. Release reservations/claim refunds only on evidence. Keep quote-valid, spending-authorized, submitted, generation-succeeded, source-verified and source-inspected as separate recorded states; none implies the next.

Use bounded batches followed by inspection. New generation needs a concrete reason and current budget coverage. Local defects and preview failures do not automatically justify another paid whole-bike generation.

Use supported secure credential configuration. Never place keys in chat prompts, scripts, arguments, logs, examples or deliverables. Keep credentials outside this skill directory and its snapshots/share packages, even when a user previously supplied a key. Reference existing configuration without printing it. On another machine, use that user's secure account setup; never copy the original user's account data. If provider guidance requests a key in chat, use its supported local configuration/login route instead and record only connection status.

For reuse-only work with no new billable attempt, report 0 incremental quoted commitment and retain historical commitments separately. Claim actual settled charges only with reliable settlement evidence; do not label quoted allowance as an account bill. Zero incremental commitment does not waive the cloud-stage requirement. Preserve the ledger; historical amounts/task IDs from another project are not defaults.

## Provenance

Retain original cloud files/hashes. Guidance from a cloud result differs from actually retained geometry. Record inherited vs local parts. Replacing the last inherited component can make the visible model wholly local; it does not create a new cloud task.

Mixed/cloud delivery must use real source bindings under the installed provider's contracts. Do not fabricate tasks or delete truthful attribution to pass a local packager. Deliver wholly local files directly; the bundled viewer does not replace cloud provenance records.

Retain exact construction scripts/textures, actual execution evidence and output hashes per final revision. A script file does not prove execution; export success does not prove visual review.

## Checkpoints

Resolve an existing project's current state from its latest execution/delivery pointer and verify the referenced files against its manifest. Old root-level notes or a newer-looking filename do not override verified revision records; investigate conflicting records before choosing a baseline. If a reference image's byte hash changed, inspect its dimensions and decoded pixels before reusing old visual conclusions. Pixel-identical re-encodings may preserve visual evidence, but retain each file's true hash and record the difference rather than rewriting history.

Respect existing conventions. A useful layout is `planning/` for scope/budget/latest pointer, `reference_audit/` for selection/measurements, `artifacts/` for cloud originals, `scripts/` for active modeling tools, and `revisions/vNNN/` containing:

- `revision.json`: request, scope and baseline/reference hashes.
- `before/`: baseline copies; `source/`: exact construction snapshot.
- `assembly/`: final `.blend`/`.glb`; `renders/`: final views.
- `qa/`: defect list, structural/scope/visual/preview records.
- `delivery/`: portable assets, preview, licenses and manifest.

`prepare_revision.py --help` creates a fresh local checkpoint; it neither creates provider records nor alters budget/old metadata. Keep exported, structurally checked, visually reviewed, preview-built, browser-verified and packaged states separate. Unknown is not zero/passed.

Use an honest local manifest with relative paths/hashes; do not impersonate provider schemas. Preserve earlier deliveries; update the latest pointer only after final files exist.

## Deliver

Pack textures or provide every required resource. Exclude presentation-only studio geometry from a bicycle export when appropriate. Blender objects, GLB nodes and deduplicated mesh definitions may have different counts.

Read [preview.md](preview.md) for local previews, retain licenses and verify actual loading/mouse interactions. A keyboard fallback does not prove mouse reset. Bundle relevant renders, source and QA without credentials/signed URLs, and check ZIP integrity when creating an archive.

Put the preview first, then `.blend`/`.glb` and optional archive; show a real detail render. Report changes, material uncertainty, quoted budget commitments and any separately confirmed settled charges concisely. Do not open/publish the preview automatically. If an optional preview capability is unavailable, deliver verified models/media with that limitation rather than hiding usable work.
