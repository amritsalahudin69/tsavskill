from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Iterable


MANIFEST_SCHEMA = "tsavskill.production-manifest/1"
REGISTRY_SCHEMA = "tsavskill.resource-registry/1"
RESOURCE_TYPES = {
    "scene",
    "source",
    "asset",
    "fixture",
    "engine_binding",
    "style",
    "document",
    "artifact",
}
ENGINE_STATUSES = {"available", "unverified", "unsupported"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
IDENTITY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class CoreError(ValueError):
    pass


class SchemaError(CoreError):
    pass


class IdentityError(CoreError):
    pass


class PathError(CoreError):
    pass


def _require_dict(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError(f"{name} must be an object")
    return value


def _require_list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise SchemaError(f"{name} must be an array")
    return value


def _require_string(value: Any, name: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise SchemaError(f"{name} must be a non-empty string")
    return value


def _require_optional_string(value: Any, name: str) -> str | None:
    if value is not None:
        _require_string(value, name)
    return value


def validate_identity(value: Any, name: str) -> str:
    value = _require_string(value, name)
    if not IDENTITY_RE.fullmatch(value):
        raise IdentityError(f"{name} contains unsupported characters")
    return value


def validate_sha256(value: Any, name: str) -> str:
    value = _require_string(value, name)
    if not SHA256_RE.fullmatch(value):
        raise SchemaError(f"{name} must be a lowercase SHA-256 hexadecimal digest")
    return value


def project_root(project: str | Path) -> Path:
    root = Path(project).expanduser().resolve()
    if not root.exists():
        raise PathError("project root does not exist")
    if not root.is_dir():
        raise PathError("project root is not a directory")
    return root


def candidate_storage_root(project: str | Path) -> Path:
    root = project_root(project)
    _, normalized = contained_path(root, ".tsa/tsavskill")
    storage = root / normalized
    return storage


def contained_path(project: str | Path, relative_path: str | Path) -> tuple[Path, str]:
    root = project_root(project)
    raw = Path(relative_path)
    if raw.is_absolute():
        raise PathError("resource path must be project-relative")
    resolved = (root / raw).resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise PathError("resource path escapes the project root") from exc
    return resolved, resolved.relative_to(root).as_posix()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json_write(path: str | Path, data: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def load_json(path: str | Path) -> dict[str, Any]:
    source = Path(path)
    try:
        with source.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except json.JSONDecodeError as exc:
        raise SchemaError(f"invalid JSON in {source}: {exc.msg}") from exc
    except FileNotFoundError as exc:
        raise SchemaError(f"file does not exist: {source}") from exc
    if not isinstance(data, dict):
        raise SchemaError("top-level JSON value must be an object")
    return data


def validate_manifest(data: dict[str, Any]) -> dict[str, Any]:
    data = _require_dict(data, "manifest")
    if data.get("schema") != MANIFEST_SCHEMA:
        raise SchemaError(f"unknown manifest schema: {data.get('schema')}")

    validate_identity(data.get("scene_id"), "scene_id")
    _require_string(data.get("revision"), "revision")
    _require_string(data.get("spec_revision"), "spec_revision")
    _require_string(data.get("entrypoint"), "entrypoint")

    authority = _require_dict(data.get("authority"), "authority")
    _require_string(authority.get("approved_spec"), "authority.approved_spec")
    sources = _require_list(authority.get("canonical_sources"), "authority.canonical_sources")
    for index, source in enumerate(sources):
        _require_string(source, f"authority.canonical_sources[{index}]")
    _require_optional_string(authority.get("story_bible"), "authority.story_bible")

    engine = _require_dict(data.get("engine_binding"), "engine_binding")
    _require_string(engine.get("name"), "engine_binding.name")
    if engine.get("status") not in ENGINE_STATUSES:
        raise SchemaError("engine_binding.status is invalid")
    roles = _require_list(engine.get("roles"), "engine_binding.roles")
    for index, role in enumerate(roles):
        _require_string(role, f"engine_binding.roles[{index}]")
    _require_optional_string(engine.get("runtime_ref"), "engine_binding.runtime_ref")

    timeline = _require_dict(data.get("timeline"), "timeline")
    for name in ("duration_seconds", "fps"):
        value = timeline.get(name)
        if value is not None and (not isinstance(value, (int, float)) or isinstance(value, bool)):
            raise SchemaError(f"timeline.{name} must be a number or null")
    if timeline.get("loop") is not None and not isinstance(timeline.get("loop"), bool):
        raise SchemaError("timeline.loop must be a boolean or null")
    _require_optional_string(timeline.get("camera_owner"), "timeline.camera_owner")
    _require_optional_string(timeline.get("lifecycle_owner"), "timeline.lifecycle_owner")

    shots = _require_list(data.get("shots"), "shots")
    for index, shot in enumerate(shots):
        _require_dict(shot, f"shots[{index}]")

    resources = _require_list(data.get("resources"), "resources")
    for index, resource_id in enumerate(resources):
        validate_identity(resource_id, f"resources[{index}]")

    _require_dict(data.get("delivery"), "delivery")
    digests = _require_dict(data.get("resource_digests"), "resource_digests")
    for resource_id, digest in digests.items():
        validate_identity(resource_id, "resource_digests key")
        validate_sha256(digest, f"resource_digests.{resource_id}")
    artifact = data.get("artifact_digest")
    if artifact is not None:
        validate_sha256(artifact, "artifact_digest")
    _require_dict(data.get("validation"), "validation")
    return data


def validate_registry(data: dict[str, Any]) -> dict[str, Any]:
    data = _require_dict(data, "registry")
    if data.get("schema") != REGISTRY_SCHEMA:
        raise SchemaError(f"unknown resource registry schema: {data.get('schema')}")
    _require_string(data.get("revision"), "revision")

    resources = _require_list(data.get("resources"), "resources")
    identities: set[str] = set()
    paths: set[str] = set()
    for index, item in enumerate(resources):
        item = _require_dict(item, f"resources[{index}]")
        resource_id = validate_identity(item.get("resource_id"), f"resources[{index}].resource_id")
        if resource_id in identities:
            raise IdentityError(f"duplicate resource identity: {resource_id}")
        identities.add(resource_id)

        resource_type = _require_string(item.get("type"), f"resources[{index}].type")
        if resource_type not in RESOURCE_TYPES:
            raise SchemaError(f"unsupported resource type: {resource_type}")
        relative_path = _require_string(item.get("path"), f"resources[{index}].path")
        if relative_path in paths:
            raise IdentityError(f"duplicate resource path: {relative_path}")
        paths.add(relative_path)

        validate_sha256(item.get("digest"), f"resources[{index}].digest")
        _require_string(item.get("role"), f"resources[{index}].role")
        scene_ids = _require_list(item.get("scene_ids"), f"resources[{index}].scene_ids")
        for scene_index, scene_id in enumerate(scene_ids):
            validate_identity(scene_id, f"resources[{index}].scene_ids[{scene_index}]")
        compatibility = _require_list(
            item.get("engine_compatibility"),
            f"resources[{index}].engine_compatibility",
        )
        for compatibility_index, engine in enumerate(compatibility):
            _require_string(
                engine,
                f"resources[{index}].engine_compatibility[{compatibility_index}]",
            )
        _require_optional_string(item.get("revision"), f"resources[{index}].revision")
        _require_optional_string(item.get("runtime_ref"), f"resources[{index}].runtime_ref")
    return data


def default_manifest(scene_id: str, spec_revision: str = "1") -> dict[str, Any]:
    validate_identity(scene_id, "scene_id")
    _require_string(spec_revision, "spec_revision")
    return {
        "schema": MANIFEST_SCHEMA,
        "scene_id": scene_id,
        "revision": "1",
        "spec_revision": spec_revision,
        "entrypoint": "index.html",
        "authority": {
            "approved_spec": "not-specified",
            "canonical_sources": [],
            "story_bible": None,
        },
        "engine_binding": {
            "name": "existing",
            "status": "unverified",
            "roles": [],
            "runtime_ref": None,
        },
        "timeline": {
            "duration_seconds": None,
            "fps": None,
            "loop": None,
            "camera_owner": None,
            "lifecycle_owner": None,
        },
        "shots": [],
        "resources": [],
        "delivery": {},
        "resource_digests": {},
        "artifact_digest": None,
        "validation": {},
    }


def default_registry(revision: str = "1") -> dict[str, Any]:
    _require_string(revision, "revision")
    return {"schema": REGISTRY_SCHEMA, "revision": revision, "resources": []}


class ProductionManifest:
    def __init__(self, project: str | Path, scene_id: str | None = None) -> None:
        self.project = project_root(project)
        self.base = candidate_storage_root(self.project)
        self.data: dict[str, Any] | None = None
        self.scene_id = validate_identity(scene_id, "scene_id") if scene_id else None

    def path(self, scene_id: str | None = None) -> Path:
        resolved_scene = validate_identity(scene_id or self.scene_id, "scene_id")
        relative = Path(".tsa") / "tsavskill" / "scenes" / resolved_scene / "manifest.json"
        resolved, _ = contained_path(self.project, relative)
        return resolved

    def create(self, scene_id: str, spec_revision: str = "1") -> dict[str, Any]:
        data = default_manifest(scene_id, spec_revision)
        validate_manifest(data)
        atomic_json_write(self.path(scene_id), data)
        self.scene_id = scene_id
        self.data = data
        return data

    def load(self, scene_id: str | None = None) -> dict[str, Any]:
        data = load_json(self.path(scene_id))
        validate_manifest(data)
        self.scene_id = scene_id or self.scene_id
        self.data = data
        return data

    def save(self, data: dict[str, Any], scene_id: str | None = None) -> dict[str, Any]:
        data = validate_manifest(data)
        target_scene = scene_id or data["scene_id"]
        atomic_json_write(self.path(target_scene), data)
        self.scene_id = target_scene
        self.data = data
        return data


class ResourceRegistry:
    def __init__(self, project: str | Path) -> None:
        self.project = project_root(project)
        self.base = candidate_storage_root(self.project)
        relative = Path(".tsa") / "tsavskill" / "resources" / "registry.json"
        resolved, _ = contained_path(self.project, relative)
        self.path = resolved
        self.data: dict[str, Any] = default_registry()

    def create(self) -> dict[str, Any]:
        data = default_registry()
        atomic_json_write(self.path, data)
        self.data = data
        return data

    def load(self) -> dict[str, Any]:
        data = load_json(self.path)
        validate_registry(data)
        self.data = data
        return data

    def save(self, data: dict[str, Any]) -> dict[str, Any]:
        data = validate_registry(data)
        atomic_json_write(self.path, data)
        self.data = data
        return data

    def lookup(self, resource_id: str) -> dict[str, Any] | None:
        resource_id = validate_identity(resource_id, "resource_id")
        for item in self.load()["resources"]:
            if item["resource_id"] == resource_id:
                return item
        return None

    def register(
        self,
        resource_id: str,
        relative_path: str,
        resource_type: str,
        role: str,
        scene_ids: Iterable[str] = (),
        engine_compatibility: Iterable[str] = (),
        revision: str | None = None,
        runtime_ref: str | None = None,
    ) -> dict[str, Any]:
        resource_id = validate_identity(resource_id, "resource_id")
        if resource_type not in RESOURCE_TYPES:
            raise SchemaError(f"unsupported resource type: {resource_type}")

        resolved, normalized_path = contained_path(self.project, relative_path)
        if not resolved.exists():
            raise CoreError(f"cannot register missing resource: {normalized_path}")
        if not resolved.is_file():
            raise CoreError(f"resource is not a regular file: {normalized_path}")

        data = self.load() if self.path.exists() else self.create()
        identities = {item["resource_id"] for item in data["resources"]}
        if resource_id in identities:
            raise IdentityError(f"duplicate resource identity: {resource_id}")
        paths = {item["path"] for item in data["resources"]}
        if normalized_path in paths:
            raise IdentityError(f"duplicate resource path: {normalized_path}")

        normalized_scene_ids: list[str] = []
        for scene_id in scene_ids:
            normalized_scene_ids.append(validate_identity(scene_id, "scene_id"))
        item = {
            "resource_id": resource_id,
            "type": resource_type,
            "path": normalized_path,
            "digest": sha256_file(resolved),
            "role": role,
            "scene_ids": normalized_scene_ids,
            "engine_compatibility": list(engine_compatibility),
            "revision": revision,
            "runtime_ref": runtime_ref,
        }
        validate_registry({"schema": REGISTRY_SCHEMA, "revision": data["revision"], "resources": data["resources"] + [item]})
        data["resources"].append(item)
        return self.save(data)

    def check(self) -> dict[str, Any]:
        data = self.load()
        unchanged: list[str] = []
        changed: list[str] = []
        missing: list[str] = []
        for item in data["resources"]:
            resolved, _ = contained_path(self.project, item["path"])
            if not resolved.exists() or not resolved.is_file():
                missing.append(item["resource_id"])
                continue
            if sha256_file(resolved) == item["digest"]:
                unchanged.append(item["resource_id"])
            else:
                changed.append(item["resource_id"])
        return {
            "unchanged": sorted(unchanged),
            "changed": sorted(changed),
            "missing": sorted(missing),
        }
