from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

try:
    from .models import (
        CoreError, ProductionManifest, ResourceRegistry, SchemaError,
        contained_path, sha256_file,
    )
except ImportError:
    from models import (
        CoreError, ProductionManifest, ResourceRegistry, SchemaError,
        contained_path, sha256_file,
    )


PLAN_SCHEMA = "tsavskill.validation-plan/1"
GATES = ("source", "build", "runtime", "visual", "motion", "delivery")
DECISIONS = ("REQUIRED", "REUSE_EVIDENCE", "NOT_APPLICABLE")
SURFACES = {
    "camera",
    "lighting",
    "action",
    "actions",
    "character_action",
    "timeline",
    "delivery",
    "engine_binding",
}
SURFACE_GATE_REQUIREMENTS = {
    "camera": {
        "source": "REUSE_EVIDENCE",
        "build": "REQUIRED",
        "runtime": "REQUIRED",
        "visual": "REQUIRED",
        "motion": "REQUIRED",
        "delivery": "REUSE_EVIDENCE",
    },
    "lighting": {
        "source": "REUSE_EVIDENCE",
        "build": "REQUIRED",
        "runtime": "REQUIRED",
        "visual": "REQUIRED",
        "motion": "REUSE_EVIDENCE",
        "delivery": "REUSE_EVIDENCE",
    },
    "action": {
        "source": "REQUIRED",
        "build": "REQUIRED",
        "runtime": "REQUIRED",
        "visual": "REQUIRED",
        "motion": "REQUIRED",
        "delivery": "REUSE_EVIDENCE",
    },
    "actions": {
        "source": "REQUIRED",
        "build": "REQUIRED",
        "runtime": "REQUIRED",
        "visual": "REQUIRED",
        "motion": "REQUIRED",
        "delivery": "REUSE_EVIDENCE",
    },
    "character_action": {
        "source": "REQUIRED",
        "build": "REQUIRED",
        "runtime": "REQUIRED",
        "visual": "REQUIRED",
        "motion": "REQUIRED",
        "delivery": "REUSE_EVIDENCE",
    },
    "timeline": {gate: "REQUIRED" for gate in GATES},
    "delivery": {
        "source": "REUSE_EVIDENCE",
        "build": "REQUIRED",
        "runtime": "REUSE_EVIDENCE",
        "visual": "REUSE_EVIDENCE",
        "motion": "REUSE_EVIDENCE",
        "delivery": "REQUIRED",
    },
    "engine_binding": {
        "source": "REUSE_EVIDENCE",
        "build": "REQUIRED",
        "runtime": "REQUIRED",
        "visual": "REQUIRED",
        "motion": "REQUIRED",
        "delivery": "REQUIRED",
    },
}


def _canonical_fingerprint(value: dict[str, Any]) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def evidence_context(
    manifest: dict[str, Any],
    registry: dict[str, Any],
    gate: str,
    changed_surfaces: list[str],
) -> dict[str, Any]:
    resource_digests: dict[str, str] = {}
    for resource_id in sorted(set(manifest.get("resources", []))):
        digest = manifest.get("resource_digests", {}).get(resource_id)
        if isinstance(digest, str):
            resource_digests[resource_id] = digest
    engine = manifest["engine_binding"]
    return {
        "gate": gate,
        "scope": sorted(set(changed_surfaces)),
        "manifest_revision": manifest["revision"],
        "registry_revision": registry["revision"],
        "engine_name": engine["name"],
        "engine_status": engine["status"],
        "runtime_ref": engine.get("runtime_ref"),
        "entrypoint": manifest["entrypoint"],
        "resource_digests": resource_digests,
    }


def evidence_fingerprint(
    manifest: dict[str, Any],
    registry: dict[str, Any],
    gate: str,
    changed_surfaces: list[str],
) -> str:
    return _canonical_fingerprint(evidence_context(manifest, registry, gate, changed_surfaces))


def validate_evidence_record(record: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise SchemaError("evidence record must be an object")
    required = (
        "gate",
        "status",
        "manifest_revision",
        "registry_revision",
        "engine_name",
        "runtime_ref",
        "entrypoint",
        "resource_digests",
        "scope",
        "fingerprint",
        "provenance",
    )
    missing = [key for key in required if key not in record]
    if missing:
        raise SchemaError("missing evidence record fields: " + ", ".join(missing))
    if record["gate"] not in GATES:
        raise SchemaError("unknown evidence gate")
    if record["status"] not in {"PASS", "FAIL", "BLOCKED", "NOT_TESTED"}:
        raise SchemaError("unknown evidence status")
    if not isinstance(record["resource_digests"], dict):
        raise SchemaError("resource_digests must be an object")
    if not isinstance(record["scope"], list) or not all(isinstance(v, str) for v in record["scope"]):
        raise SchemaError("evidence scope must be an array of strings")
    if not isinstance(record["fingerprint"], str):
        raise SchemaError("evidence fingerprint must be a string")
    if not isinstance(record["provenance"], str) or not record["provenance"].strip():
        raise SchemaError("evidence provenance must be a non-empty string")
    return record


def load_resources(project: str | Path, manifest: dict[str, Any], registry: dict[str, Any]) -> tuple[list[str], list[str], list[str]]:
    root = Path(project).expanduser().resolve()
    missing: list[str] = []
    changed: list[str] = []
    dependency_ids: list[str] = []
    registered = {item["resource_id"]: item for item in registry["resources"]}
    for resource_id in sorted(set(manifest.get("resources", []))):
        dependency_ids.append(resource_id)
        item = registered.get(resource_id)
        if item is None:
            missing.append(resource_id)
            continue
        try:
            resolved, _ = contained_path(root, item["path"])
        except CoreError:
            missing.append(resource_id)
            continue
        if not resolved.is_file():
            missing.append(resource_id)
            continue
        expected = manifest.get("resource_digests", {}).get(resource_id)
        actual = sha256_file(resolved)
        if expected is None or actual != expected or item["digest"] != expected:
            changed.append(resource_id)
    return dependency_ids, missing, changed


def gate_mapping(operation: str, changed_surfaces: list[str]) -> dict[str, str]:
    operation = operation.upper()
    changed = sorted(set(changed_surfaces))
    if operation == "CREATE":
        return {gate: "REQUIRED" for gate in GATES}

    if not changed:
        return {gate: "REUSE_EVIDENCE" for gate in GATES}

    precedence = {"NOT_APPLICABLE": 0, "REUSE_EVIDENCE": 1, "REQUIRED": 2}
    mapping = {gate: "NOT_APPLICABLE" for gate in GATES}
    for surface in changed:
        requirements = SURFACE_GATE_REQUIREMENTS[surface]
        for gate, decision in requirements.items():
            if precedence[decision] > precedence[mapping[gate]]:
                mapping[gate] = decision
    return mapping


def _record_matches_context(
    record: dict[str, Any],
    manifest: dict[str, Any],
    registry: dict[str, Any],
    gate: str,
    changed_surfaces: list[str],
) -> bool:
    context = evidence_context(manifest, registry, gate, changed_surfaces)
    engine = manifest["engine_binding"]
    return (
        record["gate"] == gate
        and record["fingerprint"] == _canonical_fingerprint(context)
        and record["manifest_revision"] == context["manifest_revision"]
        and record["registry_revision"] == context["registry_revision"]
        and record["engine_name"] == engine["name"]
        and record["runtime_ref"] == engine.get("runtime_ref")
        and record["entrypoint"] == context["entrypoint"]
        and record["resource_digests"] == context["resource_digests"]
        and record["scope"] == context["scope"]
    )


def plan_validation(
    project: str | Path,
    scene_id: str,
    operation: str,
    changed_surfaces: list[str],
    evidence_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    operation = operation.upper()
    if operation not in {"REUSE", "UPDATE", "CREATE"}:
        return {
            "schema": PLAN_SCHEMA,
            "status": "BLOCKED",
            "operation": operation,
            "changed_surfaces": sorted(set(changed_surfaces)),
            "dependency_cone": [],
            "gates": {},
            "invalidated_evidence": [],
            "reusable_evidence": [],
            "required_validation": [],
            "pending_evidence": [],
            "satisfied_evidence": [],
            "required_evidence": [],
            "blocking_reasons": ["unknown operation"],
        }
    changed = sorted(set(changed_surfaces))
    unknown = sorted(set(changed) - SURFACES)
    if unknown:
        return {
            "schema": PLAN_SCHEMA,
            "status": "BLOCKED",
            "operation": operation,
            "changed_surfaces": changed,
            "dependency_cone": [],
            "gates": {},
            "invalidated_evidence": sorted(unknown),
            "reusable_evidence": [],
            "required_validation": [],
            "pending_evidence": [],
            "satisfied_evidence": [],
            "required_evidence": [],
            "blocking_reasons": ["unknown changed surface: " + ", ".join(unknown)],
        }

    manifest_model = ProductionManifest(project)
    registry_model = ResourceRegistry(project)
    try:
        manifest = manifest_model.load(scene_id)
        registry = registry_model.load()
    except Exception as exc:
        return {
            "schema": PLAN_SCHEMA,
            "status": "BLOCKED",
            "operation": operation,
            "changed_surfaces": changed,
            "dependency_cone": [],
            "gates": {},
            "invalidated_evidence": [],
            "reusable_evidence": [],
            "required_validation": [],
            "pending_evidence": [],
            "satisfied_evidence": [],
            "required_evidence": [],
            "blocking_reasons": [f"manifest or registry unavailable: {exc}"],
        }

    dependency_cone, missing, changed_resources = load_resources(project, manifest, registry)
    if manifest["engine_binding"]["status"] != "available":
        return {
            "schema": PLAN_SCHEMA,
            "status": "BLOCKED",
            "operation": operation,
            "changed_surfaces": changed,
            "dependency_cone": dependency_cone,
            "gates": {},
            "invalidated_evidence": [],
            "reusable_evidence": [],
            "required_validation": [],
            "pending_evidence": [],
            "satisfied_evidence": [],
            "required_evidence": [],
            "blocking_reasons": ["engine binding is not available"],
        }
    if missing or changed_resources:
        reasons = []
        if missing:
            reasons.append("missing dependency: " + ", ".join(missing))
        if changed_resources:
            reasons.append("dependency digest mismatch: " + ", ".join(changed_resources))
        return {
            "schema": PLAN_SCHEMA,
            "status": "BLOCKED",
            "operation": operation,
            "changed_surfaces": changed,
            "dependency_cone": dependency_cone,
            "gates": {},
            "invalidated_evidence": changed_resources,
            "reusable_evidence": [],
            "required_validation": [],
            "pending_evidence": [],
            "satisfied_evidence": [],
            "required_evidence": [],
            "blocking_reasons": reasons,
        }

    evidence_records = evidence_records or []
    for record in evidence_records:
        validate_evidence_record(record)

    mapping = gate_mapping(operation, changed)
    reusable: list[str] = []
    invalidated: list[str] = []
    required_validation: list[str] = []
    pending_evidence: list[str] = []
    satisfied_evidence: list[str] = []
    gates: dict[str, str] = {}
    records_by_gate: dict[str, list[dict[str, Any]]] = {gate: [] for gate in GATES}
    for record in evidence_records:
        records_by_gate.setdefault(record["gate"], []).append(record)

    for gate in GATES:
        decision = mapping[gate]
        for record in records_by_gate[gate]:
            if not _record_matches_context(record, manifest, registry, gate, changed):
                invalidated.append(gate)
        if decision == "NOT_APPLICABLE":
            gates[gate] = "NOT_APPLICABLE"
            continue

        if decision == "REQUIRED":
            required_validation.append(gate)
        valid_pass = any(
            record["status"] == "PASS"
            and _record_matches_context(record, manifest, registry, gate, changed)
            for record in records_by_gate[gate]
        )
        if valid_pass:
            gates[gate] = "REUSE_EVIDENCE"
            satisfied_evidence.append(gate)
            if decision == "REUSE_EVIDENCE":
                reusable.append(gate)
        else:
            gates[gate] = "REQUIRED"
            pending_evidence.append(gate)
            if decision == "REUSE_EVIDENCE":
                invalidated.append(gate)

    required = sorted(pending_evidence)
    required_validation = sorted(required_validation)
    satisfied_evidence = sorted(satisfied_evidence)
    return {
        "schema": PLAN_SCHEMA,
        "status": "BLOCKED" if required else "READY",
        "operation": operation,
        "changed_surfaces": changed,
        "dependency_cone": dependency_cone,
        "gates": gates,
        "invalidated_evidence": sorted(set(invalidated)),
        "reusable_evidence": sorted(set(reusable)),
        "required_validation": required_validation,
        "pending_evidence": required,
        "satisfied_evidence": satisfied_evidence,
        "required_evidence": required,
        "blocking_reasons": [
            "required evidence not satisfied: " + ", ".join(required)
        ] if required else [],
    }


def evidence_record(
    project: str | Path,
    scene_id: str,
    gate: str,
    status: str,
    changed_surfaces: list[str],
    provenance: str,
) -> dict[str, Any]:
    manifest = ProductionManifest(project).load(scene_id)
    registry = ResourceRegistry(project).load()
    if gate not in GATES:
        raise SchemaError("unknown evidence gate")
    if status not in {"PASS", "FAIL", "BLOCKED", "NOT_TESTED"}:
        raise SchemaError("unknown evidence status")
    changed = sorted(set(changed_surfaces))
    context = evidence_context(manifest, registry, gate, changed)
    record = {
        "gate": gate,
        "status": status,
        "manifest_revision": manifest["revision"],
        "registry_revision": registry["revision"],
        "engine_name": manifest["engine_binding"]["name"],
        "runtime_ref": manifest["engine_binding"].get("runtime_ref"),
        "entrypoint": manifest["entrypoint"],
        "resource_digests": context["resource_digests"],
        "scope": changed,
        "fingerprint": evidence_fingerprint(manifest, registry, gate, changed),
        "provenance": provenance,
    }
    return validate_evidence_record(record)


def validate_complete_evidence(
    project: str | Path,
    scene_id: str,
    operation: str,
    changed_surfaces: list[str],
    required_evidence: list[str],
    evidence_records: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    try:
        manifest = ProductionManifest(project).load(scene_id)
        registry = ResourceRegistry(project).load()
    except Exception as exc:
        return False, [f"missing manifest or registry: {exc}"]
    records_by_gate: dict[str, list[dict[str, Any]]] = {}
    for record in evidence_records:
        try:
            validate_evidence_record(record)
        except SchemaError as exc:
            return False, [f"invalid evidence record: {exc}"]
        records_by_gate.setdefault(record["gate"], []).append(record)
    for gate in sorted(set(required_evidence)):
        if gate not in GATES:
            return False, [f"unknown required evidence gate: {gate}"]
        matching = [
            record for record in records_by_gate.get(gate, [])
            if record["status"] == "PASS"
            and _record_matches_context(record, manifest, registry, gate, changed_surfaces)
        ]
        if not matching:
            return False, [f"missing matching PASS evidence: {gate}"]
    return True, []
