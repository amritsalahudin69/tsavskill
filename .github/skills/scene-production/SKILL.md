---
name: scene-production
description: >
  TSA scene-production authority with optional project-local Manifest,
  Resource Registry, deterministic Resolver, Production State, and Selective
  Validation Planner.
---
# Scene Production

- `skill_id`: `cap.scene-production`
- `parent`: `vskills.parent`
- `category`: `operation_capability`
- `status`: stable; preserves canonical scene-production authority
- `native_slash`: not claimed

## Production authority

Implement the approved scene, not a replacement story. Preserve canonical
sources, existing behavior, engine routing, renderer boundaries, timeline,
camera ownership, lifecycle, duration, output, and source authority.

The optional Production Core adds project-local reuse and resume metadata; it does not replace
the native scene source or `/scene-prodhtml` implementation.

## Lifecycle routing

Before native execution:

1. Inspect `.tsa/tsavskill/scenes/<scene-id>/state.json` when a scene identity
   already exists.
2. Load the Production Manifest and Resource Registry when present.
3. Translate approved user intent into a structured request.
4. Call the Operation Resolver. Only `REUSE`, `UPDATE`, or `CREATE` may proceed;
   `BLOCKED` stops native execution.
5. Preserve existing source for `REUSE` and make only declared changed surfaces
   for `UPDATE`.
6. Before native execution, resolve engine binding using existing explicit,
   existing-project, then `/scene-prodhtml` routing.
7. After a changed surface is executed, create evidence records and run the
   Selective Validation Planner. Continue validation while `pending_evidence`
   is non-empty; matching PASS records can satisfy gates initially marked
   `REQUIRED`.
8. Save a checkpoint only from observed evidence. Resume never runs BUILD.
9. Mark `COMPLETE` only when the plan is `READY`, state required evidence
   equals `required_validation`, and every `satisfied_evidence` gate has a
   matching PASS record and PASS state marker.

## Legacy compatibility

Manifest and registry metadata are optional. A legacy project may invoke
`scene-production` and `scene-prodhtml` without metadata. Missing state does not
authorize rebuilding a scene whose existing identity is explicit and resolvable.
Routine user prompts remain natural language; users do not need to construct
structured requests or call the Production Core CLI unless troubleshooting or
explicitly inspecting project state.

## Core CLI

The CLI is relative to this installed skill:

```text
python <project>/.github/skills/scene-production/production_core/cli.py
```

Use the existing subcommands:

```text
manifest create|show|validate
registry init|register|lookup|check
resolve --project <root> --request <request.json>
state create|inspect|checkpoint|resume
validation evidence|plan
```

Load this command reference only when Project Core operations are required.
The core uses Python 3.10+ standard library only. Project state belongs to the
user's project under `.tsa/tsavskill/`, never inside the installed skill.

See `references/production-core-lifecycle.md` for operation decisions,
validation/evidence fields, state transitions, and CLI examples.

## Evidence boundary

Static structure is not browser runtime, visual output, motion, or delivery
evidence. A planner plan is not test execution. State markers cannot create
PASS evidence; every complete gate requires matching evidence fingerprint and
provenance.
