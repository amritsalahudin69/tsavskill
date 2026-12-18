# TSAVSkill Modular v2.0.0 Stable Migration

## Scope and source

- Target: official repository `amritsalahudin69/tsavskill`, branch `release/v2.0.0`.
- Source: maintenance workspace `tsavskill-main`, release candidate `2.0.0-rc.2` (read-only).
- Migration preserves the existing Git history and unrelated repository files. Source files were copied selectively; no files were deleted.
- The `backup/pre-modular-v2` branch is the pre-migration rollback point.

## Migrated package

- 12 project skills: `vskills`, `scene-production`, `scene-prodhtml`, and nine visual styles.
- All 12 canonical fixture HTML files.
- The v2.0.0-rc.2 release checker, universal engine-routing contract, modular HTML backend, and legacy scene-production references and validator.
- Stable release metadata, this migration record, and targeted LF Git attributes so Windows checkout settings cannot rewrite manifest-protected bytes.

Skill source and fixture content are required to remain byte-identical to the accepted RC2 source. This document records migration provenance; it does not claim production artifacts were re-tested here.

## Acceptance provenance

The owner supplied the following acceptance baseline for this migration:

- AGY independent execution: ACCEPTED.
- Copilot independent execution: ACCEPTED.
- Cross-platform encoding validation: PASS.
- 12 skills, nine visual styles, 12 canonical fixtures, and 24 structural checks.
- User acceptance of both agents' production results.

These are owner-provided prior acceptance results, not tests performed during this migration. This task does not repeat production testing.

## Migration validation

- `python tests/check_release.py` (Windows default encoding, no UTF-8 override): PASS; 12 skills, 24/24 fixture/backend structural checks, and negative CLI parity PASS.
- Release manifest: PASS; all 39 listed file digests match.
- RC2 source integrity: PASS; all 19 skill files and 12 canonical fixture files are byte-identical to the read-only source.
- Git line-ending attributes: LF is pinned for release-manifest-protected paths; Git's global `core.autocrlf=true` will not convert these files during checkout.
- `git diff --check`: PASS.

The static checker reports native discovery, routing, and browser runtime as `NOT_TESTED`. Those are not inferred from file presence. Production acceptance is the owner-provided baseline above; no production test was repeated for this migration.

## Release status

Version `2.0.0`, status `STABLE`. The source package reports that no license was supplied; this migration does not choose or add a license.
