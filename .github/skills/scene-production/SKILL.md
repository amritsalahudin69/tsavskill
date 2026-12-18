---
name: scene-production
description: >
  Universal TSA scene implementation and runtime integration guidance for approved production specifications, using compatible default or external engines.
---
# Scene Production

- `skill_id`: `cap.scene-production`
- `version`: `2.0.0-rc.1`
- `parent`: `vskills.parent`
- `category`: `operation_capability`
- `status`: candidate portable instructions; not an automatic generator/router.

## Authority
Implement the approved scene, not a replacement story. Adopt the active Story Bible, breakdown, cast and cue specifications when supplied; reconcile conflicting active revisions before execution. Archived drafts are not authoritative. Preserve user content, canonical geometry, torso/pelvis hierarchy, rig, motion, camera controls, dimensions, duration, FPS, output and source constraints. Do not impose a renderer or format. Use applicable adopted `/execution` and `/buildcharacter` contracts and actual implementations if available; do not recreate or silently supersede them. Proposed contracts require adoption, and a contract is not proof of an executable engine.

## Routing
Read `references/engine-integration.md` when selecting an external or hybrid engine. Select explicit engine bindings first, then compatible existing project bindings, then default `../scene-prodhtml/SKILL.md` if no engine is specified or bound. Verify capability against required content and delivery before execution; an incompatible or unavailable explicit engine is BLOCKED, not a silent fallback. HTML backend is not an automatic MP4 exporter. A style is not an engine. External engines can own environment, character visual presentation, rendering or delivery separately. Do not force Three.js or HTML on them.

## Execution
1. Record active specification, user requirements, assumptions, output, source authority and exact relevant paths; inspect only the dependency cone.
2. Resolve engine bindings per domain, check actual availability and capabilities; load only relevant backend instructions.
3. Map scene entities, actions, camera, spatial surfaces, cues and delivery to implementation. If an environment is missing, delegate generation to a capable selected engine; assets are optional unless required by the actual backend or user. Report unsupported requirements.
4. Establish one authoritative timeline, camera owner and lifecycle. Preserve requested interactive controls. Share world coordinates, scale, projection, depth and ground semantics across hybrid components. Visible ground and queried ground must agree; verify paths and actor footprint across transitions. No silent fallback for failed ground queries.
5. Implement using backend-native techniques; preserve canonical source and existing behavior. Review code paths, imports, scope, initialization, error handling, timing boundaries and resource cleanup before runtime testing. Use absolute-time state where seek/replay is required. Keep subtitles and audio cues synchronized to the same clock.
6. Validate and deliver actual requested artifacts; never substitute HTML for requested video. State exact paths, dependencies and run instructions. Record any unsupported or unobserved checks.

## Six TSA gates
Report Source, Build, Runtime, Visual, Motion and Delivery independently as PASS, FAIL, BLOCKED or NOT_TESTED. Source includes approved inputs and provenance; Build includes targeted code review and dependency checks; Runtime requires observed initialization and execution; Visual requires observed output and style acceptance; Motion includes contact, camera, temporal integrity, pause/seek/reset as applicable; Delivery verifies requested format, dimensions, timing and actual artifacts. Static checks are not runtime or visual evidence. For video inspect decoded temporal continuity, not just metadata. Respect user restrictions on testing; attribute manual evidence. Stop on unresolved required capability or source.

## Default backend and compatibility
Load `../scene-prodhtml/SKILL.md` for default browser work. Its Three.js and Canvas 2D references and static validator are canonical for HTML. Legacy paths under this directory forward to the canonical backend and require both sibling skills installed; retained for existing callers only; do not select them as universal rules. No native slash registration or automatic engine execution is claimed. Film assembly and video export require a capable actual implementation; this package alone does not supply them.
