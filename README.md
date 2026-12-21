<div align="center">

# TSAVSkill

### Modular visual-scene production guidance for AI coding agents

Build user-defined scenes with a clear separation between production workflow, renderer, optional visual style, and external engine.

[Quick start](#quick-start) · [Visual gallery](#nine-visual-styles) · [Architecture](#modular-architecture) · [Installation](#installation) · [Validation](#validation-and-limitations)

![Release](https://img.shields.io/badge/release-2.0.0-blue)
![Status](https://img.shields.io/badge/status-stable-brightgreen)
![Skills](https://img.shields.io/badge/canonical%20skills-12-6f42c1)
![Visual styles](https://img.shields.io/badge/visual%20styles-9-ff8c42)

</div>

---

## Visual showcase

The short reel below is a slideshow made from real browser screenshots of the repository's existing HTML fixtures. It does not create or replace a scene.

<p align="center">
  <img src="docs/media/nine-styles-showcase.gif" alt="Nine-frame slideshow of the nine existing TSAVSkill visual-style fixtures" width="720">
</p>

The gallery contains one canonical style fixture per style. Screenshots were captured from pages served over local HTTP in Chrome on 2026-12-21. They are illustrative snapshots, not a production acceptance result.

## Nine visual styles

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

### Complete visual-fixture inventory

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

## What is TSAVSkill?

TSAVSkill Modular v2.0.0 Stable is a GitHub repository of **12 portable agent-skill instruction packages** for visual scene work:

- **`vskills`** is the production-guidance entry point for choosing the needed operation and optional style.
- **`scene-production`** describes renderer-independent scene implementation and engine routing.
- **`scene-prodhtml`** is the bundled browser implementation backend for Three.js and Canvas 2D.
- **Nine `vid*` skills** describe optional visual treatments.

The package is modular guidance, not a scene generator or universal renderer. The user's scene brief remains the source of truth. Fixtures are reference examples and static regression inputs, not templates that replace user requirements.

## Modular architecture

```mermaid
flowchart LR
    U[User scene brief] --> V[vskills<br/>production guidance]
    V --> O[scene-production<br/>operation capability]
    O --> R[Engine routing contract]
    R -->|unbound and compatible| H[scene-prodhtml<br/>Three.js or Canvas 2D]
    R -->|explicit or existing binding| X[External engine<br/>verify capability and delivery]
    S[Nine optional visual-style skills] -. compatible presentation only .-> O
    F[12 canonical HTML fixtures] --> Q[Static structural checks]
    H --> Q
```

Engine selection follows **explicit user choice → compatible existing project binding → HTML backend when suitable and unbound**. A style does not select an engine. An unavailable explicit engine or incompatible output requirement is a blocker, not permission to silently fall back.

## Skill responsibilities

| Skill | Responsibility |
|---|---|
| `vskills` | Main guidance for production mode, operation capability, style selection, and source authority |
| `scene-production` | Renderer-independent implementation workflow and engine-routing contract |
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
5. Run the resulting artifact and report source, runtime, visual, motion, and delivery evidence separately.

Example prompt:

```text
Use vskills for production guidance and scene-production to implement this
user-defined scene as a standalone HTML animation:
a small delivery truck crosses a wooden bridge in a mountain village.
Use a 12-second duration and a slow tracking camera. Apply vidmindi as the
single optional visual style. Preserve this scene brief; do not substitute
fixture content. Report what you actually tested.
```

## Example production prompts

### A user-defined browser scene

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

## Repository structure

```text
.github/skills/
├── vskills/
├── scene-production/          # Universal operation guidance and routing
├── scene-prodhtml/             # Bundled HTML implementation backend
└── vid*/                       # Nine optional visual styles

tests/
├── check_release.py            # Static release and validator checks
└── fixtures/                   # 12 canonical HTML fixture pages

docs/media/                     # Actual fixture screenshots and screenshot GIF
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

The gallery captures were made from the nine primary fixture pages over `http://127.0.0.1:8765/` using Chrome headless with SwiftShader for WebGL. The screenshots and GIF are real fixture-derived media, but are representative still frames; they are not a complete motion or production acceptance run. The three additional fixture pages are listed above and served successfully during this README update.

Three.js fixture pages may load Three.js from a CDN and therefore need network access. Browser availability, WebGL support, host discovery behavior, and external engine integration depend on the target environment. The supplied acceptance record attributes prior acceptance to its owner; it is not a new independent production qualification. No license was supplied or selected.

## Documentation

- [Installation and rollback](INSTALL.md)
- [Migration provenance and source-preservation evidence](MIGRATION.md)
- [Release history](CHANGELOG.md)
- [Release manifest and integrity digests](RELEASE_MANIFEST.json)
- [Recorded release validation](tsavskill_release_validation.json)
- [Static release checker](tests/check_release.py)
- [Main orchestration skill](.github/skills/vskills/SKILL.md)
- [Scene-production skill](.github/skills/scene-production/SKILL.md)
- [Engine-routing contract](.github/skills/scene-production/references/engine-integration.md)
- [HTML backend skill](.github/skills/scene-prodhtml/SKILL.md)

---

<div align="center">

**Your scene. Your source. Your direction.**

*Choose the production capability, add a compatible style if desired, and validate the actual result.*

</div>
