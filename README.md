<div align="center">

# TSAVSkill

### Renderer-independent scene production for AI coding agents

**Turn an approved story or scene brief into an executable scene with the right implementation workflow.**

Bring your own visual direction, character sources, assets and engine — or use the bundled HTML implementation guidance.

[Scene Production](#scene-production) · [Quick start](#quick-start) · [Architecture](#modular-architecture) · [Installation](#installation) · [Style references](#optional-visual-style-showcase) · [Validation](#validation-and-limitations)

![Release](https://img.shields.io/badge/release-2.1.0-blue)
![Status](https://img.shields.io/badge/status-stable-brightgreen)
![Skills](https://img.shields.io/badge/canonical%20skills-12-6f42c1)
![Architecture](https://img.shields.io/badge/architecture-renderer--independent-ff8c42)

</div>

---

## Scene Production

**[scene-production](.github/skills/scene-production/SKILL.md) is the central scene implementation capability of TSAVSkill.** It guides an AI coding agent from an approved scene brief or Story Bible to an actual deliverable through an appropriate implementation backend. It is not tied to a visual style, HTML, Three.js, a fixed canvas size, or a single rendering engine.

Its production workflow covers:

- **Source authority** — preserve the approved Story Bible, breakdown, cast, cues, canonical assets and explicit requirements.
- **Scene implementation** — map subjects, environment, actions, spatial relationships, cameras and cues into the selected runtime; request environment generation when needed and supported.
- **Engine selection** — use an explicit compatible engine first, then a compatible existing binding, then a suitable default backend for unbound roles.
- **Continuity and motion** — preserve camera ownership and controls, authoritative timing, character geometry and rig, spatial contact, subtitle/audio synchronization and animation lifecycle as applicable.
- **Validation and delivery** — review code, run available runtime checks, inspect actual visual and temporal output, and deliver the requested format with evidence and limitations.

A scene does not require any of the nine visual-style skills. It can follow the user's own artistic direction, an existing project's design, or a compatible external visual engine.

### What is TSAVSkill?

TSAVSkill Modular v2.1.0 Stable contains 12 portable agent-skill instruction packages organized around scene production, plus an optional state-aware production core. The roles are deliberately distinct:

| Layer | Role |
|---|---|
| [vskills](.github/skills/vskills/SKILL.md) | Parent orchestration guidance: choose production mode, operation and optional style. |
| **[scene-production](.github/skills/scene-production/SKILL.md)** | Central scene implementation workflow, renderer-independent runtime integration, optional project-local reuse/resume state, and delivery validation. |
| [scene-prodhtml](.github/skills/scene-prodhtml/SKILL.md) | Bundled reference implementation workflow and default backend guidance for suitable browser scenes (Three.js or Canvas 2D). It works without a style skill. |
| External engine | Explicitly selected or existing compatible implementation, verified against the required capabilities. |
| Nine visual-style references | Optional presentation instructions; not mandatory dependencies or engines. |

These are agent instructions and contracts, not an automatic scene generator, executable engine registry or universal renderer. The user's approved scene is the source of truth.

## Modular architecture

~~~mermaid
flowchart TD
    U[Approved Story Bible / Scene Brief] --> P[scene-production]
    V[vskills: parent guidance] -. selects operation .-> P
    S[Optional style references] -. presentation only .-> P
    P --> C[Optional project-local Production Core]
    C --> R{Engine routing}
    R -->|Explicit compatible choice or existing binding| X[External visual engine]
    R -->|Suitable unbound browser work| H[scene-prodhtml]
    X --> I[Native scene implementation]
    H --> I
    I --> Q[Source / Build / Runtime / Visual / Motion / Delivery]
    Q --> D[Requested scene artifact + evidence]
~~~

Engine selection follows **explicit user choice → compatible existing project binding → suitable HTML default for unbound roles**. An incompatible or unavailable required engine is a blocker, not permission to silently switch engines. A visual style never binds a renderer by itself.

### State-aware production core

The optional Production Core lets `scene-production` inspect project-local metadata before deciding whether to reuse, update, create, or block scene work. It consists of a Production Manifest, Resource Registry, deterministic Operation Resolver, Production State/resume, and Selective Validation Planner. Native scenes remain owned by their backend; the core does not render or modify scenes.

The core stores metadata in the **user's project** at `.tsa/tsavskill/`. It is not installed globally and no project state is included in this release archive. Projects without this metadata remain usable through the legacy workflows. The core uses Python 3.10+ and the standard library only; Python is optional for ordinary skill-guided scene production.

**Everyday use stays simple:** describe the scene and ask for `scene-production` in a normal prompt. Agents use the core internally when a project already has explicit state; users do not need to hand-author JSON or invoke the CLI for routine scene work. `READY` means the planner found matching evidence for applicable gates; it does not perform a new test or certify an external engine.

See [the lifecycle reference](.github/skills/scene-production/references/production-core-lifecycle.md) for internal decisions and the optional CLI.

## Installation

Install the complete `.github/skills/` sibling set into the target project's `.github/skills/`. Review name conflicts before copying; do not overwrite existing skills. These examples assume the repository has already been cloned or extracted.

### Windows — PowerShell

Run from the target project root:

```powershell
$src = 'C:\path\to\tsavskill\.github\skills'
$dest = Join-Path (Get-Location) '.github\skills'
$skills = @(Get-ChildItem -LiteralPath $src -Directory)
if ($skills.Count -ne 12) { throw "Expected 12 source skills; found $($skills.Count)" }

$conflicts = @($skills | Where-Object { Test-Path (Join-Path $dest $_.Name) })
if ($conflicts.Count -gt 0) {
  $conflicts | ForEach-Object { Write-Error "Conflict: $($_.Name)" }
  throw 'Resolve skill conflicts before copying.'
}

New-Item -ItemType Directory -Path $dest -Force | Out-Null
foreach ($skill in $skills) {
  Copy-Item -LiteralPath $skill.FullName -Destination $dest -Recurse -ErrorAction Stop
}
Get-ChildItem -LiteralPath $dest -Directory | Select-Object -ExpandProperty Name
```

### WSL — Bash

Run from the target project root. Set `SRC` to the cloned or extracted repository path:

```bash
SRC="/path/to/tsavskill/.github/skills"
DEST=".github/skills"

count=$(find "$SRC" -mindepth 1 -maxdepth 1 -type d | wc -l)
[ "$count" -eq 12 ] || { echo "Expected 12 source skills; found $count" >&2; exit 1; }

mkdir -p "$DEST"
for skill in "$SRC"/*/; do
  name=$(basename "$skill")
  if [ -e "$DEST/$name" ]; then
    echo "Conflict: $DEST/$name; resolve before copying" >&2
    exit 1
  fi
done

for skill in "$SRC"/*/; do cp -a "$skill" "$DEST/"; done
find "$DEST" -mindepth 2 -maxdepth 2 -name SKILL.md -print
```

For detailed install, backup, conflict, and rollback guidance, see [`INSTALL.md`](INSTALL.md).

## Native skill discovery

File installation and native discovery are separate checks. In the target project, use the commands supported by the installed host:

```text
/skills reload
/skills list
```

Or, where supported, from a terminal:

```bash
copilot skill list
```

Confirm all 12 names listed above. `/skills` support and automatic project-skill discovery vary by host/version; this repository does **not** claim that discovery has been validated for every agent. See [`INSTALL.md`](INSTALL.md) for verification details.

## Quick start

1. Install the 12 sibling skill directories into a project.
2. Verify that the target agent discovers the installed skills.
3. Describe the scene, subject, action, camera, duration, output, and constraints in an ordinary agent prompt.
4. Name `scene-production` for implementation; add zero or one compatible style skill only when wanted.
5. Run the resulting artifact and report source, runtime, visual, motion, and delivery evidence separately. Existing project-local Production Core state is inspected automatically when available; legacy projects do not need a manifest.

Example prompt — no predefined style or renderer needs to be specified:

```text
Use scene-production from the project-local TSAVSkill.
Read STORY_BIBLE.md and the approved production inputs.

Implement the specified scene, preserving the characters, environment,
actions, camera controls, timeline and output requirements.
Select a compatible runtime from the actual project and skill contracts.
Build the necessary environment if the selected engine supports it.
Follow the visual direction in the Story Bible; no preset style is required.

Review source code and deliver the actual requested artifact.
Report Source, Build, Runtime, Visual, Motion and Delivery independently.
Do not modify canonical skill sources.
```

## Example production prompts

### A browser scene without a predefined style

```text
Use scene-production with the bundled scene-prodhtml backend.
Build a small mountain village with a moving vehicle, wind-driven trees
and a flowing river. Follow my own visual direction.
Deliver a 15-second browser scene with interactive camera controls,
play, pause, seek and reset. No vid* style is required.
Report actual runtime, visual and motion evidence.
```

### A user-defined browser scene with an optional style

```text
Use scene-production and vidpixel.
Create a Canvas 2D animation of a paper boat crossing a river to a dock.
Keep the boat, river, dock, and crossing action as described. Use a crisp
pixel grid, an 8-second loop, and no captions. Deliver one runnable HTML
file. Report browser and visual checks separately from source checks.
```

### Integrate a canonical character

```text
Use vskills and scene-production. Read characters/hero.html first as the
canonical character source. Preserve its actual geometry, materials,
hierarchy, facial identity, and pivots; do not replace it with a lookalike.
Build a new garden scene in which this character walks, stops, and waves.
Report unsupported motion or validation limits explicitly.
```

### Apply a visual style without changing the scene

```text
Use scene-production and vidlowpoly as the only primary visual style.
Implement my supplied scene brief as volumetric Three.js geometry.
Keep all specified subjects, actions, camera constraints, and output
requirements. Do not copy the repository's fixture scene into my result.
```

Use the skill names in prompts unless the host documents and verifies a native alias. A style skill alone does not implement or render a scene.

## External visual-engine integration

`scene-production` includes an engine-routing contract that distinguishes production guidance, visual style, runtime backend, and delivery. A user-selected or already-bound engine takes priority when compatible. The bundled `scene-prodhtml` backend is the default only for a suitable, otherwise-unbound HTML scene.

**VIDSOFT is external and is not included or validated by this repository.** Its name or skill instructions are not proof that its runtime, assets, interoperability, or MP4 delivery are available. When VIDSOFT is explicitly requested, verify the actual implementation and required output in that environment. If the required engine or delivery is unavailable, report the blocker; do not silently substitute HTML or claim a validated external render.

The same evidence boundary applies to other external production domains such as `/execution` and `/buildcharacter`; they are not bundled in this package. Read the [engine-integration contract](.github/skills/scene-production/references/engine-integration.md) before making a hybrid binding.

## Skill reference

| Skill | Responsibility |
|---|---|
| **`scene-production`** | Central production implementation workflow and engine-routing contract |
| `vskills` | Parent guidance for production mode, operation capability, style selection, and source authority |
| `scene-prodhtml` | HTML backend guidance for Three.js and Canvas 2D scenes |
| `vidmindi` | Miniature Diorama presentation |
| `vidps2` | Retro PS2-inspired 3D presentation |
| `vidpixel` | Crisp, grid-based Pixel Art presentation |
| `vidcomic` | Inked Comic Book presentation |
| `vidbrick` | Modular Toy Brick construction |
| `vidclay` | Handmade Claymation presentation |
| `vidpaper` | Layered Paper Cutout presentation |
| `vidlowpoly` | Faceted Low-Poly 3D presentation |
| `vidriso` | Layered Risograph print presentation |

The nine style skills are presentation guidance only. Prompt aliases such as `Use the vidpixel skill` are not verified native slash commands.

## Optional visual-style showcase

The optional style-reference reel below is a slideshow made from real browser screenshots of the repository's existing HTML fixtures. It does not create or replace a scene.

<p align="center">
  <img src="docs/media/nine-styles-showcase.gif" alt="Nine-frame slideshow of the nine existing TSAVSkill visual-style fixtures" width="720">
</p>

The gallery contains one canonical style fixture per style. Screenshots were captured from pages served over local HTTP in Chrome on 2026-12-21. They are illustrative snapshots, not a production acceptance result.

### Nine visual styles

Each style is optional presentation guidance. It does not select a scene, change the user's story, or provide a renderer or export engine.

<table>
  <tr>
    <td align="center"><a href="tests/fixtures/vidmindi-lunar-outpost/index.html"><img src="docs/media/vidmindi-lunar-outpost.png" alt="Miniature Diorama: lunar outpost" width="280"></a><br><b>Miniature Diorama</b><br><code>vidmindi</code></td>
    <td align="center"><a href="tests/fixtures/vidps2-retro-garage/index.html"><img src="docs/media/vidps2-retro-garage.png" alt="Retro PS2: garage scene" width="280"></a><br><b>Retro PS2</b><br><code>vidps2</code></td>
    <td align="center"><a href="tests/fixtures/vidpixel-river-crossing/index.html"><img src="docs/media/vidpixel-river-crossing.png" alt="Pixel Art: boat crossing a river" width="280"></a><br><b>Pixel Art</b><br><code>vidpixel</code></td>
  </tr>
  <tr>
    <td align="center"><a href="tests/fixtures/vidcomic-city-delivery/index.html"><img src="docs/media/vidcomic-city-delivery.png" alt="Comic Book: city delivery" width="280"></a><br><b>Comic Book</b><br><code>vidcomic</code></td>
    <td align="center"><a href="tests/fixtures/vidbrick-construction-yard/index.html"><img src="docs/media/vidbrick-construction-yard.png" alt="Toy Brick: construction yard" width="280"></a><br><b>Toy Brick</b><br><code>vidbrick</code></td>
    <td align="center"><a href="tests/fixtures/vidclay-garden-delivery/index.html"><img src="docs/media/vidclay-garden-delivery.png" alt="Claymation: garden delivery" width="280"></a><br><b>Claymation</b><br><code>vidclay</code></td>
  </tr>
  <tr>
    <td align="center"><a href="tests/fixtures/vidpaper-forest-crossing/index.html"><img src="docs/media/vidpaper-forest-crossing.png" alt="Paper Cutout: forest crossing" width="280"></a><br><b>Paper Cutout</b><br><code>vidpaper</code></td>
    <td align="center"><a href="tests/fixtures/vidlowpoly-mountain-cablecar/index.html"><img src="docs/media/vidlowpoly-mountain-cablecar.png" alt="Low-Poly 3D: mountain cable car" width="280"></a><br><b>Low-Poly 3D</b><br><code>vidlowpoly</code></td>
    <td align="center"><a href="tests/fixtures/vidriso-lighthouse-signal/index.html"><img src="docs/media/vidriso-lighthouse-signal.png" alt="Risograph: lighthouse signal" width="280"></a><br><b>Risograph</b><br><code>vidriso</code></td>
  </tr>
</table>

### Complete fixture inventory

All 12 canonical fixture pages are retained under `tests/fixtures/`:

| Fixture | Style / role |
|---|---|
| [`vidmindi-lunar-outpost`](tests/fixtures/vidmindi-lunar-outpost/index.html) | Miniature Diorama — gallery capture |
| [`vidmindi-miniature-railway`](tests/fixtures/vidmindi-miniature-railway/index.html) | Additional Miniature Diorama fixture |
| [`vidps2-retro-garage`](tests/fixtures/vidps2-retro-garage/index.html) | Retro PS2 — gallery capture |
| [`vidpixel-river-crossing`](tests/fixtures/vidpixel-river-crossing/index.html) | Pixel Art — gallery capture |
| [`vidcomic-city-delivery`](tests/fixtures/vidcomic-city-delivery/index.html) | Comic Book — gallery capture |
| [`vidbrick-construction-yard`](tests/fixtures/vidbrick-construction-yard/index.html) | Toy Brick — gallery capture |
| [`vidclay-garden-delivery`](tests/fixtures/vidclay-garden-delivery/index.html) | Claymation — gallery capture |
| [`vidpaper-forest-crossing`](tests/fixtures/vidpaper-forest-crossing/index.html) | Paper Cutout — gallery capture |
| [`vidlowpoly-mountain-cablecar`](tests/fixtures/vidlowpoly-mountain-cablecar/index.html) | Low-Poly 3D — gallery capture |
| [`vidriso-lighthouse-signal`](tests/fixtures/vidriso-lighthouse-signal/index.html) | Risograph — gallery capture |
| [`cross-style-mountain-bridge / miniature-diorama`](tests/fixtures/cross-style-mountain-bridge/miniature-diorama/index.html) | Cross-style fixture |
| [`cross-style-mountain-bridge / retro-ps2`](tests/fixtures/cross-style-mountain-bridge/retro-ps2/index.html) | Cross-style fixture |

The two cross-style pages and the extra railway page are included in the repository's fixture checks; the gallery screenshots represent the nine primary style examples.

## Repository structure

```text
.github/skills/
├── vskills/
├── scene-production/          # Production authority, routing, optional state-aware core
│   ├── production_core/        # Python stdlib CLI and its isolated regression tests
│   └── references/
├── scene-prodhtml/             # Bundled HTML implementation backend
└── vid*/                       # Nine optional visual styles

tests/
├── check_release.py            # Static release and validator checks
└── fixtures/                   # 12 canonical HTML fixture pages

docs/media/                     # Actual fixture screenshots and screenshot GIF
.tsa/tsavskill/                 # Optional user-project state; never shipped in the release
CHANGELOG.md
INSTALL.md
MIGRATION.md
README.md
RELEASE_MANIFEST.json           # Release metadata and protected-file digests
tsavskill_release_validation.json
```

## Validation and limitations

Run the repository's static release checker from its root:

```bash
python tests/check_release.py
```

It checks the 12 skill directories, required backend references, both static validator CLIs against all 12 fixture pages (24 structural checks), and negative CLI parity. **It does not prove** native agent discovery, automatic routing, arbitrary-scene reliability, visual acceptance, motion quality, external-engine availability, or video export.

Run the state-aware core regression suite from the extracted package with:

```bash
python -m unittest discover -s .github/skills/scene-production/production_core/tests -v
```

The release suite contains 58 isolated tests. Native project skill discovery was verified for the packaged release using Copilot CLI; discovery behavior remains host/version-specific and is not certified for every agent.

The gallery captures were made from the nine primary fixture pages over `http://127.0.0.1:8765/` using Chrome headless with SwiftShader for WebGL. The screenshots and GIF are real fixture-derived media, but are representative still frames; they are not a complete motion or production acceptance run. The three additional fixture pages are listed above and served successfully during this README update.

Three.js fixture pages may load Three.js from a CDN and therefore need network access. Browser availability, WebGL support, host discovery behavior, and external engine integration depend on the target environment. PEO-08B initial production and incremental update were accepted by the user; no production rendering was repeated for this release. The accepted vehicle-wheel orientation remains a visual limitation. PEO-08A Motion remains `NOT_TESTED`; external engine interoperability and token/time savings are not certified. No license was supplied or selected.

## Documentation

- [Installation and rollback](INSTALL.md)
- [Migration provenance and source-preservation evidence](MIGRATION.md)
- [Release history](CHANGELOG.md)
- [Release manifest and integrity digests](RELEASE_MANIFEST.json)
- [Recorded release validation](tsavskill_release_validation.json)
- [Static release checker](tests/check_release.py)
- [Scene-production — central capability](.github/skills/scene-production/SKILL.md)
- [Production Core lifecycle](.github/skills/scene-production/references/production-core-lifecycle.md)
- [Parent orchestration guidance](.github/skills/vskills/SKILL.md)
- [Engine-routing contract](.github/skills/scene-production/references/engine-integration.md)
- [HTML backend skill](.github/skills/scene-prodhtml/SKILL.md)

---

<div align="center">

**Your scene. Your engine. Your direction.**

*Choose the production capability, add a compatible style if desired, and validate the actual result.*

</div>
