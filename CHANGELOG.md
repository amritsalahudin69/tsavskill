# Changelog

## 2.1.0 — 2026-12-22

- Promotes the accepted state-aware Production Core into the stable `scene-production` skill: project-local Manifest and Resource Registry, deterministic Resolver, State/resume, and Selective Validation Planner.
- Keeps all 12 canonical skills, nine optional visual styles, 12 fixtures, HTML backend, engine routing, and legacy projects without metadata.
- Hardens validation readiness and evidence-backed `COMPLETE`; preserves the accepted PEO-08B initial production and incremental update without rerendering.
- Documents the v2.0.0 inherited hash mismatches as CRLF-versus-LF conversion and records LF release hashes after byte-normalized content equivalence was verified.
- External engine interoperability and token/time savings remain uncertified. PEO-08A Motion remains `NOT_TESTED`; accepted vehicle-wheel orientation remains a known visual limitation.

## 2.0.0 — 2026-12-18

- Promoted the accepted v2.0.0-rc.2 modular package to the canonical stable release.
- Includes 12 project skills: the `vskills` parent, renderer-independent `scene-production`, the separate `scene-prodhtml` backend, and nine visual styles.
- Preserves all 12 canonical fixtures, the universal engine-routing contract, and legacy scene-production reference/validator paths.
- Includes the M5.4.1 UTF-8 hardening for release-check text reads and subprocess output across Windows, Linux, and WSL.
- Recorded independent AGY and Copilot execution and user production acceptance as owner-provided acceptance baseline; no production retest was performed for this migration.

## 2.0.0-rc.2 — 2026-12-18

- Hardened release-check text reads and captured validator output with explicit UTF-8 encoding for Windows, Linux, and WSL.
- Verified `python tests/check_release.py` without UTF-8 overrides on Windows PowerShell 5.1 / Python 3.14.4 (cp1252 default) and WSL Ubuntu 24.04 / Python 3.12.3 (UTF-8 default).
- Preserved all 12 skills, nine visual styles, 12 canonical fixtures, and production contracts.

## 2.0.0-rc.1

- Initial modular release candidate; see `tsavskill_release_validation.json` for the prior candidate's recorded validation.
