# Production Core lifecycle

The Production Core is optional project-local metadata and deterministic tooling
for `/scene-production`. It does not replace the approved specification, native
scene source, backend, renderer, or user's project files.

## Boundaries

- User intent is translated to a structured request by the agent; the Resolver
  does not interpret natural language.
- The Manifest records identity, approved-spec revision, resource references,
  entrypoint, and engine binding. It is not the approved specification.
- The Resource Registry indexes explicitly registered project files and their
  SHA-256 digests. The core does not scan outside the project implicitly.
- The Resolver returns `REUSE`, `UPDATE`, `CREATE`, or `BLOCKED`; it does not
  execute native scene changes.
- Native backend/provider owns the scene graph, implementation, and rendering.
- Production State records project-local checkpoints and resume information.
- The Validation Planner creates obligations and checks recorded evidence; it
  does not run tests, render scenes, or invent PASS.

## Operation and lifecycle

For an existing scene, inspect the explicit scene identity and resumable state
first. Resolve with current manifest, registry, specification revision, resource
digests, and engine evidence. Missing or ambiguous metadata, stale revisions,
unknown compatibility, or resource mismatches block rather than silently
creating a replacement.

The state phases are:

```text
INTAKE -> RESOLVED
RESOLVED -> VALIDATING       # REUSE
RESOLVED -> BUILDING        # UPDATE or CREATE
BUILDING -> VALIDATING
VALIDATING -> COMPLETE      # only after planner and evidence checks pass
any unresolved blocker -> BLOCKED
```

Resume is metadata-only and never starts BUILD automatically. Project metadata
is stored under `.tsa/tsavskill/`; it is not written into this skill install.
Legacy projects without a manifest or registry can continue using existing
native workflows.

## Selective validation

The six gates are Source, Build, Runtime, Visual, Motion, and Delivery. Each
gate is `REQUIRED`, `REUSE_EVIDENCE`, or `NOT_APPLICABLE` in the plan.
Requirements from multiple changed surfaces combine conservatively: a
`REQUIRED` obligation cannot be downgraded by another surface.

The compact plan separates:

- `required_validation`: gates this change requires validation for.
- `pending_evidence`: applicable gates without a matching PASS record.
- `satisfied_evidence`: applicable gates with matching PASS evidence.

Matching, current PASS evidence can satisfy a gate initially marked
`REQUIRED`; the plan becomes `READY` only when no applicable evidence remains
pending. Fingerprints bind evidence to manifest and registry revisions, engine
and runtime, entrypoint, resource digests, gate, and changed-surface scope.
Stale, failed, missing, or mismatched evidence does not satisfy a gate.

Before `COMPLETE`, state recomputes the plan from current project files and
records. State obligations must match `required_validation`; every
`satisfied_evidence` gate must have a PASS state marker and a matching PASS
record. A bare PASS marker, empty required list, or planner status alone cannot
complete a production.

## Optional CLI

The CLI is relative to the installed project skill and requires Python 3.10+
(standard library only):

```text
python .github/skills/scene-production/production_core/cli.py --help
python .github/skills/scene-production/production_core/cli.py manifest validate --project . --scene <scene-id>
python .github/skills/scene-production/production_core/cli.py registry check --project .
python .github/skills/scene-production/production_core/cli.py state resume --project . --scene <scene-id>
python .github/skills/scene-production/production_core/cli.py validation plan --project . --scene <scene-id> --operation UPDATE --changed camera --evidence <records.json>
```

The CLI reads/writes only the documented `.tsa/tsavskill/` metadata operations;
it never runs a renderer. Ordinary user prompts do not require direct CLI use.
