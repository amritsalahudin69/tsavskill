# TSAVSkill Modular v2.1.0 Migration

## Source and rollback

- Release source starts from the v2.0.0 Stable rollback branch at commit
  `248edd67cc163c39376985ec74e02610976f63f1`.
- The validated PEO-09A `scene-production` candidate and Production Core are
  promoted into an isolated v2.1.0 release tree.
- Rollback point remains v2.0.0 at the commit above. No Git commit, merge, or
  push was made for this release artifact.

## What changes

- `scene-production` now provides an optional state-aware lifecycle using
  project-local Manifest, Resource Registry, deterministic Operation Resolver,
  Production State/resume, and Selective Validation Planner.
- State lives in the user's project at `.tsa/tsavskill/`; it is not installed
  globally and is not included in this release package.
- Legacy projects without state metadata remain supported. Existing engine
  routing, HTML backend, 12 canonical skill names, nine visual styles, and 12
  canonical fixtures are retained.
- Normal user prompts remain natural language. The Production Core CLI is an
  optional operational interface; Python 3.10+ and standard library only.

## v2.0.0 hash reconciliation

Two inherited v2.0.0 manifest hashes represented CRLF copies. The trusted
`release/v2.0.0` source commit contains the same files with LF endings, and the
RC2 release ZIP contains the CRLF copies whose SHA-256 values exactly match
the old manifest. Normalizing either representation to LF yields byte-identical
content. This is a line-ending conversion, not a substantive source change.

The v2.1.0 manifest hashes the LF bytes selected from the trusted Git release
source. No source files were edited to force a checksum match.

| File | v2.0.0 CRLF manifest / RC2 SHA-256 | Trusted LF source SHA-256 |
|---|---|---|
| `.github/skills/scene-prodhtml/references/html-canvas2d-workflow.md` | `e4d5b405c6c3d8ab2bdd1b01952c5ed169a70fc5f7338c36179d89fa7023222a` | `c1069258cbf277bf337d5446e639c1e85dc018109ca98695b9e824213e0ef158` |
| `.github/skills/scene-prodhtml/scripts/validate_scene.py` | `9b0190054e45ec852269bab1757ab682d9710f1667b8684c162652ee662068ff` | `d85324b2da258b80fbe433b6c21d7cf92e2a7bb28b8aa952e2a96d38fc6f0a9d` |

## Acceptance provenance and limitations

- PEO-04 through PEO-09A were accepted for release hardening.
- User accepted PEO-08B's initial production and incremental update. No
  additional production rendering was required or performed.
- The vehicle-wheel orientation remains an accepted visual limitation.
- PEO-08A Motion remains `NOT_TESTED`.
- External engine interoperability and token/time savings are not certified.
- The PEO-08B evidence metadata was replayed against an isolated copy; evidence
  was not recreated, altered, or treated as new production testing.
- No license was selected; the v2.0.0 licensing limitation remains.

The separate PEO-09A hardening report remains in the maintenance workspace;
the release acceptance record preserves its validated results without adding
maintenance-only reports to the end-user archive.
