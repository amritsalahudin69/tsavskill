from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from .models import CoreError, ProductionManifest, ResourceRegistry
    from .resolver import resolve
    from .state import ProductionState, StateError, StateConflict, TransitionError
    from .validation import plan_validation, evidence_record
except ImportError:
    core_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(core_dir))
    from models import CoreError, ProductionManifest, ResourceRegistry
    from resolver import resolve
    from state import ProductionState, StateError, StateConflict, TransitionError
    from validation import plan_validation, evidence_record


def compact(data: dict) -> None:
    json.dump(data, sys.stdout, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    sys.stdout.write("\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tsavskill-production-core")
    sub = parser.add_subparsers(dest="component", required=True)

    manifest = sub.add_parser("manifest")
    manifest_sub = manifest.add_subparsers(dest="action", required=True)
    create = manifest_sub.add_parser("create")
    create.add_argument("--project", required=True)
    create.add_argument("--scene", required=True)
    create.add_argument("--spec-revision", default="1")
    create.add_argument("--entrypoint", default="index.html")
    create.add_argument("--approved-spec", default="not-specified")
    show = manifest_sub.add_parser("show")
    show.add_argument("--project", required=True)
    show.add_argument("--scene", required=True)
    validate = manifest_sub.add_parser("validate")
    validate.add_argument("--project", required=True)
    validate.add_argument("--scene", required=True)

    registry = sub.add_parser("registry")
    registry_sub = registry.add_subparsers(dest="action", required=True)
    init = registry_sub.add_parser("init")
    init.add_argument("--project", required=True)
    register = registry_sub.add_parser("register")
    register.add_argument("--project", required=True)
    register.add_argument("--id", required=True)
    register.add_argument("--path", required=True)
    register.add_argument("--type", required=True)
    register.add_argument("--role", required=True)
    register.add_argument("--scene", action="append", default=[])
    register.add_argument("--engine", action="append", default=[])
    lookup = registry_sub.add_parser("lookup")
    lookup.add_argument("--project", required=True)
    lookup.add_argument("--id", required=True)
    check = registry_sub.add_parser("check")
    check.add_argument("--project", required=True)

    resolver = sub.add_parser("resolve")
    resolver.add_argument("--project", required=True)
    resolver.add_argument("--request", required=True, help="path to structured request JSON")

    state = sub.add_parser("state")
    state_sub = state.add_subparsers(dest="action", required=True)
    state_create = state_sub.add_parser("create")
    state_create.add_argument("--project", required=True)
    state_create.add_argument("--scene", required=True)
    state_create.add_argument("--manifest-revision", required=True)
    state_create.add_argument("--operation", required=True, choices=["REUSE", "UPDATE", "CREATE"])
    state_inspect = state_sub.add_parser("inspect")
    state_inspect.add_argument("--project", required=True)
    state_inspect.add_argument("--scene", required=True)
    state_resume = state_sub.add_parser("resume")
    state_resume.add_argument("--project", required=True)
    state_resume.add_argument("--scene", required=True)
    state_checkpoint = state_sub.add_parser("checkpoint")
    state_checkpoint.add_argument("--project", required=True)
    state_checkpoint.add_argument("--scene", required=True)
    state_checkpoint.add_argument("--revision", required=True, type=int)
    state_checkpoint.add_argument("--phase", required=True)
    state_checkpoint.add_argument("--checkpoint", required=True)
    state_checkpoint.add_argument("--changed", action="append", default=[])
    state_checkpoint.add_argument("--pending", action="append", default=[], dest="pending")
    state_checkpoint.add_argument("--evidence", default="{}")
    state_checkpoint.add_argument("--evidence-records", default="", help="optional JSON evidence-records file")
    state_checkpoint.add_argument("--required-evidence", action="append", default=[], dest="required_evidence")
    state_checkpoint.add_argument("--next-action")
    state_checkpoint.add_argument("--entrypoint")

    validation = sub.add_parser("validation")
    validation_sub = validation.add_subparsers(dest="action", required=True)
    plan = validation_sub.add_parser("plan")
    plan.add_argument("--project", required=True)
    plan.add_argument("--scene", required=True)
    plan.add_argument("--operation", required=True, choices=["REUSE", "UPDATE", "CREATE"])
    plan.add_argument("--changed", action="append", default=[])
    plan.add_argument("--evidence", default="", help="optional JSON evidence-records file")
    evidence = validation_sub.add_parser("evidence")
    evidence.add_argument("--project", required=True)
    evidence.add_argument("--scene", required=True)
    evidence.add_argument("--gate", required=True)
    evidence.add_argument("--status", required=True, choices=["PASS", "FAIL", "BLOCKED", "NOT_TESTED"])
    evidence.add_argument("--changed", action="append", default=[])
    evidence.add_argument("--provenance", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.component == "manifest":
            model = ProductionManifest(args.project)
            if args.action == "create":
                data = model.create(args.scene, args.spec_revision)
                data["entrypoint"] = args.entrypoint
                data["authority"]["approved_spec"] = args.approved_spec
                compact(model.save(data))
            elif args.action == "show":
                compact(model.load(args.scene))
            else:
                data = model.load(args.scene)
                compact({"ok": True, "scene_id": args.scene, "manifest": "VALID", "revision": data["revision"]})
            return 0

        if args.component == "resolve":
            try:
                with open(args.request, "r", encoding="utf-8") as stream:
                    request = json.load(stream)
            except json.JSONDecodeError as exc:
                compact({"schema":"tsavskill.resolution/1","operation":"blocked","candidate_scene_id":None,"candidate_revision":None,"reason":f"invalid structured request JSON: {exc.msg}","matched_requirements":[],"changed_surfaces":[],"required_evidence":[],"blocking_reasons":[f"invalid structured request JSON: {exc.msg}"]})
                return 1
            compact(resolve(args.project, request))
            return 0

        if args.component == "validation":
            if args.action == "evidence":
                compact(evidence_record(
                    args.project,
                    args.scene,
                    args.gate,
                    args.status,
                    args.changed,
                    args.provenance,
                ))
                return 0
            evidence_records = []
            if args.evidence:
                with open(args.evidence, "r", encoding="utf-8") as stream:
                    evidence_records = json.load(stream)
                if not isinstance(evidence_records, list):
                    raise CoreError("evidence file must contain an array")
            compact(plan_validation(
                args.project,
                args.scene,
                args.operation,
                args.changed,
                evidence_records,
            ))
            return 0

        if args.component == "state":
            model = ProductionState(args.project, args.scene)
            if args.action == "create":
                data = model.create(args.manifest_revision, args.operation)
                compact({"ok": True, "state": data, "resume": model.resume_summary()})
            elif args.action == "inspect":
                data = model.load()
                compact({"ok": True, "state": data, "resume": model.resume_summary()})
            elif args.action == "resume":
                compact(model.resume_summary())
            else:
                try:
                    evidence = json.loads(args.evidence)
                    if not isinstance(evidence, dict):
                        raise ValueError("evidence must be an object")
                except json.JSONDecodeError as exc:
                    compact({"ok": False, "error": f"invalid evidence JSON: {exc.msg}"})
                    return 1
                evidence_records = []
                if args.evidence_records:
                    try:
                        with open(args.evidence_records, "r", encoding="utf-8") as stream:
                            evidence_records = json.load(stream)
                    except json.JSONDecodeError as exc:
                        compact({"ok": False, "error": f"invalid evidence records JSON: {exc.msg}"})
                        return 1
                    if not isinstance(evidence_records, list):
                        compact({"ok": False, "error": "evidence records file must contain an array"})
                        return 1
                data = model.load()
                data["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                data = model.transition(
                    args.phase,
                    args.revision,
                    changed_surfaces=args.changed,
                    evidence=evidence,
                    evidence_records=evidence_records,
                    pending_actions=args.pending,
                    checkpoint=args.checkpoint,
                )
                if args.required_evidence or args.next_action is not None or args.entrypoint is not None:
                    data = model.set_resume(
                        args.next_action,
                        args.required_evidence,
                        args.entrypoint,
                        data["state_revision"],
                    )
                compact({"ok": True, "state": data, "resume": model.resume_summary()})
            return 0

        model = ResourceRegistry(args.project)
        if args.action == "init":
            compact(model.create())
        elif args.action == "register":
            compact(model.register(
                resource_id=args.id,
                relative_path=args.path,
                resource_type=args.type,
                role=args.role,
                scene_ids=args.scene,
                engine_compatibility=args.engine,
            ))
        elif args.action == "lookup":
            item = model.lookup(args.id)
            compact({"ok": item is not None, "resource": item})
        else:
            compact(model.check())
        return 0
    except (CoreError, OSError) as exc:
        compact({"ok": False, "error": str(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
