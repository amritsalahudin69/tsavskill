from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from .models import (
        CoreError, IdentityError, PathError, ProductionManifest, ResourceRegistry,
        SchemaError, contained_path, sha256_file, validate_identity,
    )
except ImportError:
    from models import (
        CoreError, IdentityError, PathError, ProductionManifest, ResourceRegistry,
        SchemaError, contained_path, sha256_file, validate_identity,
    )


REQUEST_SCHEMA = "tsavskill.request/1"
RESOLUTION_SCHEMA = "tsavskill.resolution/1"
VALID_OPERATION = {"reuse", "update", "create", "blocked"}


def _blocked(reason: str, request: dict[str, Any] | None = None) -> dict[str, Any]:
    changed = []
    if isinstance(request, dict):
        value = request.get("changed_surfaces", [])
        if isinstance(value, list):
            changed = sorted(str(item) for item in value if isinstance(item, str))
    return {
        "schema": RESOLUTION_SCHEMA,
        "operation": "blocked",
        "candidate_scene_id": None,
        "candidate_revision": None,
        "reason": reason,
        "matched_requirements": [],
        "changed_surfaces": changed,
        "required_evidence": [],
        "blocking_reasons": [reason],
    }


def validate_request(request: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(request, dict):
        raise SchemaError("structured request must be an object")
    if request.get("schema") != REQUEST_SCHEMA:
        raise SchemaError(f"unknown structured request schema: {request.get('schema')}")

    for name in ("request_id", "spec_revision"):
        if not isinstance(request.get(name), str) or not request[name].strip():
            raise SchemaError(f"{name} must be a non-empty string")

    explicit = request.get("explicit_scene_ref")
    if explicit is not None:
        validate_identity(explicit, "explicit_scene_ref")

    manifest_revision = request.get("manifest_revision")
    if manifest_revision is not None and (not isinstance(manifest_revision, str) or not manifest_revision.strip()):
        raise SchemaError("manifest_revision must be a non-empty string or null")
    registry_revision = request.get("registry_revision")
    if registry_revision is not None and (not isinstance(registry_revision, str) or not registry_revision.strip()):
        raise SchemaError("registry_revision must be a non-empty string or null")

    requirements = request.get("requirements")
    if not isinstance(requirements, dict):
        raise SchemaError("requirements must be an object")
    for name in ("subjects", "actions", "environment", "source_authority"):
        value = requirements.get(name)
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise SchemaError(f"requirements.{name} must be an array of strings")
    for name in ("camera", "timeline", "delivery", "style"):
        if name not in requirements:
            raise SchemaError(f"requirements.{name} is required")
    engine = request.get("engine")
    if not isinstance(engine, dict):
        raise SchemaError("engine must be an object")
    for name in ("explicit", "existing_binding", "role"):
        if name not in engine:
            raise SchemaError(f"engine.{name} is required")

    changed = request.get("changed_surfaces")
    if not isinstance(changed, list) or not all(isinstance(item, str) for item in changed):
        raise SchemaError("changed_surfaces must be an array of strings")
    assumptions = request.get("assumptions")
    if not isinstance(assumptions, list) or not all(isinstance(item, str) for item in assumptions):
        raise SchemaError("assumptions must be an array of strings")
    blocking = request.get("blocking_ambiguity")
    if not isinstance(blocking, list) or not all(isinstance(item, str) for item in blocking):
        raise SchemaError("blocking_ambiguity must be an array of strings")

    intent = request.get("intent", "existing")
    if intent not in {"existing", "create"}:
        raise SchemaError("intent must be existing or create")
    confirmed_absence = request.get("confirmed_absence", False)
    if not isinstance(confirmed_absence, bool):
        raise SchemaError("confirmed_absence must be a boolean")
    if intent == "create" and confirmed_absence is not True:
        raise SchemaError("confirmed_absence must be true for explicit create intent")
    return request


def resolve(project: str | Path, request: dict[str, Any]) -> dict[str, Any]:
    try:
        request = validate_request(request)
    except (CoreError, IdentityError) as exc:
        return _blocked(f"invalid structured request: {exc}", request if isinstance(request, dict) else None)

    if request.get("blocking_ambiguity"):
        return _blocked(
            "ambiguous identity or requirements: " + "; ".join(sorted(set(request["blocking_ambiguity"]))),
            request,
        )

    registry = ResourceRegistry(project)
    if not registry.path.is_file():
        return _blocked("missing resource registry", request)
    try:
        registry_data = registry.load()
    except (CoreError, OSError) as exc:
        return _blocked(f"invalid or unreadable resource registry: {exc}", request)

    expected_registry_revision = request.get("registry_revision")
    if expected_registry_revision is not None and expected_registry_revision != registry_data["revision"]:
        return _blocked(
            "stale resource registry revision",
            request,
        )

    intent = request["intent"]
    explicit_ref = request.get("explicit_scene_ref")
    if intent == "create":
        if not request["confirmed_absence"]:
            return _blocked("explicit create intent requires confirmed absence", request)
        if explicit_ref:
            manifest_path = ProductionManifest(project).path(explicit_ref)
            if manifest_path.is_file():
                return _blocked("create intent conflicts with an existing scene identity", request)
        return {
            "schema": RESOLUTION_SCHEMA,
            "operation": "create",
            "candidate_scene_id": None,
            "candidate_revision": None,
            "reason": "new production confirmed and no compatible existing scene identity was declared",
            "matched_requirements": [],
            "changed_surfaces": sorted(set(request["changed_surfaces"])),
            "required_evidence": ["source", "engine", "delivery"],
            "blocking_reasons": [],
        }

    if explicit_ref is None:
        return _blocked("ambiguous identity: explicit_scene_ref is required", request)

    manifest = ProductionManifest(project)
    if not manifest.path(explicit_ref).is_file():
        return _blocked("ambiguous or missing scene manifest", request)
    try:
        manifest_data = manifest.load(explicit_ref)
    except (CoreError, OSError) as exc:
        return _blocked(f"invalid or unreadable production manifest: {exc}", request)

    if manifest_data["scene_id"] != explicit_ref:
        return _blocked("ambiguous scene identity: manifest scene_id mismatch", request)
    if manifest_data["spec_revision"] != request["spec_revision"]:
        return _blocked("stale approved specification revision", request)

    expected_manifest_revision = request.get("manifest_revision")
    if expected_manifest_revision is not None and expected_manifest_revision != manifest_data["revision"]:
        return _blocked("stale production manifest revision", request)

    engine = manifest_data["engine_binding"]
    if engine["status"] != "available":
        return _blocked(
            f"incompatible or unverified engine binding: {engine['status']}",
            request,
        )
    explicit_engine = request["engine"].get("explicit")
    existing_engine = request["engine"].get("existing_binding")
    requested_names = [value for value in (explicit_engine, existing_engine) if isinstance(value, str)]
    if requested_names and engine["name"] not in requested_names:
        return _blocked("engine binding incompatibility", request)
    if not engine.get("runtime_ref"):
        return _blocked("engine runtime compatibility is unverified", request)

    missing_resources: list[str] = []
    changed_resources: list[str] = []
    registered: dict[str, dict[str, Any]] = {
        item["resource_id"]: item for item in registry_data["resources"]
    }

    manifest_resources = manifest_data["resources"]
    manifest_digests = manifest_data["resource_digests"]
    for resource_id in sorted(set(manifest_resources)):
        item = registered.get(resource_id)
        if item is None:
            missing_resources.append(resource_id)
            continue
        try:
            resolved, _ = contained_path(project, item["path"])
        except (CoreError, OSError) as exc:
            missing_resources.append(resource_id)
            continue
        if not resolved.is_file():
            missing_resources.append(resource_id)
            continue
        expected = manifest_digests.get(resource_id)
        if expected is None:
            missing_resources.append(resource_id)
            continue
        if item["digest"] != expected:
            changed_resources.append(resource_id)
            continue
        actual = sha256_file(resolved)
        if actual != item["digest"] or actual != expected:
            changed_resources.append(resource_id)

    if missing_resources:
        return _blocked(
            "missing resource: " + ", ".join(sorted(missing_resources)),
            request,
        )
    if changed_resources:
        return _blocked(
            "stale resource digest: " + ", ".join(sorted(changed_resources)),
            request,
        )

    changed_surfaces = sorted(set(request["changed_surfaces"]))
    update_surfaces = {"camera", "action", "actions", "shot", "timeline", "source"}
    if changed_surfaces:
        unknown = sorted(set(changed_surfaces) - update_surfaces)
        if unknown:
            return _blocked(
                "ambiguous changed surface: " + ", ".join(unknown),
                request,
            )
        return {
            "schema": RESOLUTION_SCHEMA,
            "operation": "update",
            "candidate_scene_id": explicit_ref,
            "candidate_revision": manifest_data["revision"],
            "reason": "targeted change matches an existing compatible scene",
            "matched_requirements": ["explicit_scene_ref", "approved_spec", "engine", "resource_integrity"],
            "changed_surfaces": changed_surfaces,
            "required_evidence": sorted({
                "source",
                *({"visual", "motion"} if {"camera", "action", "actions", "shot", "timeline"} & set(changed_surfaces) else set()),
            }),
            "blocking_reasons": [],
        }

    return {
        "schema": RESOLUTION_SCHEMA,
        "operation": "reuse",
        "candidate_scene_id": explicit_ref,
        "candidate_revision": manifest_data["revision"],
        "reason": "existing scene satisfies the approved request without substantive changes",
        "matched_requirements": ["explicit_scene_ref", "approved_spec", "engine", "resource_integrity"],
        "changed_surfaces": [],
        "required_evidence": ["source"],
        "blocking_reasons": [],
    }
