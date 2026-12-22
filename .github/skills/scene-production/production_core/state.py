from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .models import (
        CoreError, ProductionManifest, ResourceRegistry, SchemaError,
        atomic_json_write, contained_path, load_json, sha256_file, validate_identity,
    )
except ImportError:
    from models import (
        CoreError, ProductionManifest, ResourceRegistry, SchemaError,
        atomic_json_write, contained_path, load_json, sha256_file, validate_identity,
    )


STATE_SCHEMA = "tsavskill.production-state/1"
PHASES = {"INTAKE", "RESOLVED", "BUILDING", "VALIDATING", "COMPLETE", "BLOCKED"}
OPERATIONS = {"REUSE", "UPDATE", "CREATE"}
EVIDENCE_STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT_TESTED"}

TRANSITIONS = {
    ("INTAKE", "RESOLVED"): True,
    ("INTAKE", "BLOCKED"): True,
    ("RESOLVED", "BUILDING"): True,
    ("RESOLVED", "VALIDATING"): True,
    ("RESOLVED", "BLOCKED"): True,
    ("BUILDING", "VALIDATING"): True,
    ("BUILDING", "BLOCKED"): True,
    ("VALIDATING", "COMPLETE"): True,
    ("VALIDATING", "BLOCKED"): True,
    ("COMPLETE", "BLOCKED"): True,
}


class StateError(CoreError):
    pass


class StateConflict(StateError):
    pass


class TransitionError(StateError):
    pass


def default_state(scene_id: str, manifest_revision: str, operation: str) -> dict[str, Any]:
    validate_identity(scene_id, "scene_id")
    if not isinstance(manifest_revision, str) or not manifest_revision.strip():
        raise SchemaError("manifest_revision must be non-empty")
    operation = operation.upper()
    if operation not in OPERATIONS:
        raise SchemaError("operation must be REUSE, UPDATE or CREATE")
    return {
        "schema": STATE_SCHEMA,
        "scene_id": scene_id,
        "manifest_revision": manifest_revision,
        "state_revision": 1,
        "phase": "INTAKE",
        "operation": operation,
        "checkpoint": None,
        "changed_surfaces": [],
        "pending_actions": [],
        "evidence": {},
        "evidence_records": [],
        "resume": {
            "next_action": None,
            "required_evidence": [],
            "entrypoint": None,
        },
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def validate_state(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise SchemaError("state must be an object")
    if data.get("schema") != STATE_SCHEMA:
        raise SchemaError(f"unknown production state schema: {data.get('schema')}")
    validate_identity(data.get("scene_id"), "scene_id")
    if not isinstance(data.get("manifest_revision"), str) or not data["manifest_revision"].strip():
        raise SchemaError("manifest_revision must be a non-empty string")
    if not isinstance(data.get("state_revision"), int) or isinstance(data["state_revision"], bool) or data["state_revision"] < 1:
        raise SchemaError("state_revision must be a positive integer")
    if data.get("phase") not in PHASES:
        raise SchemaError("unknown state phase")
    if data.get("operation") not in OPERATIONS:
        raise SchemaError("unknown state operation")
    if not isinstance(data.get("changed_surfaces"), list) or not all(isinstance(v, str) for v in data["changed_surfaces"]):
        raise SchemaError("changed_surfaces must be an array of strings")
    if not isinstance(data.get("pending_actions"), list) or not all(isinstance(v, str) for v in data["pending_actions"]):
        raise SchemaError("pending_actions must be an array of strings")
    evidence = data.get("evidence")
    if not isinstance(evidence, dict):
        raise SchemaError("evidence must be an object")
    for gate, status in evidence.items():
        if gate not in {"source", "build", "runtime", "visual", "motion", "delivery"}:
            raise SchemaError(f"unknown evidence gate: {gate}")
        if status not in EVIDENCE_STATUSES:
            raise SchemaError(f"invalid evidence status: {status}")
    evidence_records = data.get("evidence_records", [])
    if not isinstance(evidence_records, list):
        raise SchemaError("evidence_records must be an array")
    resume = data.get("resume")
    if not isinstance(resume, dict):
        raise SchemaError("resume must be an object")
    for key in ("next_action", "entrypoint"):
        if resume.get(key) is not None and not isinstance(resume[key], str):
            raise SchemaError(f"resume.{key} must be a string or null")
    required = resume.get("required_evidence")
    if not isinstance(required, list) or not all(isinstance(v, str) for v in required):
        raise SchemaError("resume.required_evidence must be an array of strings")
    if not isinstance(data.get("updated_at"), str):
        raise SchemaError("updated_at must be a string")
    return data


class ProductionState:
    def __init__(self, project: str | Path, scene_id: str) -> None:
        self.project = Path(project).expanduser().resolve()
        self.scene_id = validate_identity(scene_id, "scene_id")
        relative = Path(".tsa") / "tsavskill" / "scenes" / self.scene_id / "state.json"
        resolved, _ = contained_path(self.project, relative)
        self.path = resolved

    def create(self, manifest_revision: str, operation: str) -> dict[str, Any]:
        if self.path.exists():
            raise StateConflict("production state already exists")
        manifest = ProductionManifest(self.project)
        if not manifest.path(self.scene_id).is_file():
            raise StateError("production manifest is missing")
        manifest_data = manifest.load(self.scene_id)
        if manifest_data["revision"] != manifest_revision:
            raise StateError("stale manifest revision")
        data = default_state(self.scene_id, manifest_revision, operation)
        validate_state(data)
        atomic_json_write(self.path, data)
        return data

    def load(self) -> dict[str, Any]:
        data = load_json(self.path)
        validate_state(data)
        if data["scene_id"] != self.scene_id:
            raise StateError("state scene_id mismatch")
        return data

    def save(self, data: dict[str, Any], expected_revision: int) -> dict[str, Any]:
        data = validate_state(data)
        current = self.load()
        if current["state_revision"] != expected_revision:
            raise StateConflict("state revision conflict")
        data["state_revision"] = current["state_revision"] + 1
        data["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        atomic_json_write(self.path, data)
        return data

    def transition(self, to_phase: str, expected_revision: int, changed_surfaces: list[str] | None = None,
                   evidence: dict[str, str] | None = None, pending_actions: list[str] | None = None,
                   checkpoint: str | None = None,
                   evidence_records: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        current = self.load()
        if current["state_revision"] != expected_revision:
            raise StateConflict("state revision conflict")
        to_phase = to_phase.upper()
        if (current["phase"], to_phase) not in TRANSITIONS:
            raise TransitionError(f"invalid transition: {current['phase']} -> {to_phase}")
        operation = current["operation"]
        if current["phase"] == "INTAKE" and to_phase == "RESOLVED":
            pass
        elif current["phase"] == "RESOLVED" and to_phase == "VALIDATING":
            if operation != "REUSE":
                raise TransitionError("REUSE required for RESOLVED -> VALIDATING")
        elif current["phase"] == "RESOLVED" and to_phase == "BUILDING":
            if operation not in {"UPDATE", "CREATE"}:
                raise TransitionError("only UPDATE or CREATE may enter BUILDING")

        data = dict(current)
        data["phase"] = to_phase
        if changed_surfaces is not None:
            data["changed_surfaces"] = sorted(set(changed_surfaces))
        if evidence is not None:
            for gate, status in evidence.items():
                if status not in EVIDENCE_STATUSES:
                    raise SchemaError(f"invalid evidence status: {status}")
            data["evidence"] = dict(evidence)
        if evidence_records is not None:
            data["evidence_records"] = evidence_records
        if pending_actions is not None:
            data["pending_actions"] = sorted(set(pending_actions))
        if checkpoint is not None:
            data["checkpoint"] = checkpoint

        if to_phase == "COMPLETE":
            try:
                from .validation import plan_validation, validate_complete_evidence
            except ImportError:
                from validation import plan_validation, validate_complete_evidence
            plan = plan_validation(
                self.project,
                self.scene_id,
                data["operation"],
                data["changed_surfaces"],
                data.get("evidence_records", []),
            )
            if plan["status"] != "READY":
                reasons = plan["blocking_reasons"] or ["validation plan is not READY"]
                raise TransitionError("; ".join(reasons))

            required = plan["required_validation"]
            if set(data["resume"]["required_evidence"]) != set(required):
                raise TransitionError("state required evidence does not match validation plan")
            for gate in plan["satisfied_evidence"]:
                if data["evidence"].get(gate) != "PASS":
                    raise TransitionError(f"satisfied evidence status is not PASS: {gate}")
            complete, reasons = validate_complete_evidence(
                self.project,
                self.scene_id,
                data["operation"],
                data["changed_surfaces"],
                plan["satisfied_evidence"],
                data.get("evidence_records", []),
            )
            if not complete:
                raise TransitionError("; ".join(reasons))
        if to_phase == "BLOCKED":
            data["resume"]["next_action"] = "resolve blocker"

        data = self.save(data, expected_revision)
        return data

    def set_resume(self, next_action: str | None, required_evidence: list[str],
                   entrypoint: str | None, expected_revision: int) -> dict[str, Any]:
        current = self.load()
        if current["state_revision"] != expected_revision:
            raise StateConflict("state revision conflict")
        for gate in required_evidence:
            if gate not in {"source", "build", "runtime", "visual", "motion", "delivery"}:
                raise SchemaError(f"unknown required evidence gate: {gate}")
        data = dict(current)
        data["resume"] = {
            "next_action": next_action,
            "required_evidence": sorted(set(required_evidence)),
            "entrypoint": entrypoint,
        }
        return self.save(data, expected_revision)

    def validate_current(self) -> dict[str, Any]:
        data = self.load()
        manifest = ProductionManifest(self.project)
        try:
            manifest_data = manifest.load(self.scene_id)
        except Exception as exc:
            data["phase"] = "BLOCKED"
            data["pending_actions"] = ["restore valid production manifest"]
            data["resume"]["next_action"] = "resolve blocker"
            atomic_json_write(self.path, data)
            return {"ok": False, "state": data, "blocking_reasons": [f"manifest unavailable: {exc}"]}

        if manifest_data["revision"] != data["manifest_revision"]:
            data["phase"] = "BLOCKED"
            data["pending_actions"] = ["reconcile manifest revision"]
            data["resume"]["next_action"] = "resolve blocker"
            atomic_json_write(self.path, data)
            return {"ok": False, "state": data, "blocking_reasons": ["stale manifest revision"]}

        try:
            registry = ResourceRegistry(self.project)
            registry_data = registry.load()
        except Exception as exc:
            data["phase"] = "BLOCKED"
            data["pending_actions"] = ["restore resource registry"]
            data["resume"]["next_action"] = "resolve blocker"
            atomic_json_write(self.path, data)
            return {"ok": False, "state": data, "blocking_reasons": [f"registry unavailable: {exc}"]}

        registered = {item["resource_id"]: item for item in registry_data["resources"]}
        missing: list[str] = []
        changed: list[str] = []
        for resource_id in sorted(set(manifest_data["resources"])):
            item = registered.get(resource_id)
            if item is None:
                missing.append(resource_id)
                continue
            try:
                resolved, _ = contained_path(self.project, item["path"])
            except CoreError:
                missing.append(resource_id)
                continue
            if not resolved.is_file():
                missing.append(resource_id)
                continue
            expected = manifest_data["resource_digests"].get(resource_id)
            if expected is None or sha256_file(resolved) != expected or item["digest"] != expected:
                changed.append(resource_id)
        if missing or changed:
            reasons = []
            if missing:
                reasons.append("missing resource: " + ", ".join(missing))
            if changed:
                reasons.append("changed resource digest: " + ", ".join(changed))
            data["phase"] = "BLOCKED"
            data["pending_actions"] = sorted(set(data["pending_actions"] + ["restore resource integrity"]))
            data["resume"]["next_action"] = "resolve blocker"
            atomic_json_write(self.path, data)
            return {"ok": False, "state": data, "blocking_reasons": reasons}
        return {"ok": True, "state": data, "blocking_reasons": []}

    def resume_summary(self) -> dict[str, Any]:
        data = self.load()
        validation = self.validate_current()
        current = validation["state"]
        summary = {
            "scene_id": current["scene_id"],
            "operation": current["operation"],
            "manifest_revision": current["manifest_revision"],
            "state_revision": current["state_revision"],
            "phase": current["phase"],
            "checkpoint": current["checkpoint"],
            "changed_surfaces": sorted(set(current["changed_surfaces"])),
            "pending_actions": sorted(set(current["pending_actions"])),
            "resume": current["resume"],
            "valid": validation["ok"],
            "blocking_reasons": validation["blocking_reasons"],
        }
        return summary
