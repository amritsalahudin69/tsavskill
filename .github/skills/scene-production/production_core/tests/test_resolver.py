from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE_ROOT.parent))

from production_core.models import (
    ProductionManifest,
    ResourceRegistry,
    sha256_file,
)
from production_core.resolver import resolve


REQUEST_SCHEMA = "tsavskill.request/1"


def request(scene: str | None = "scene.demo", changed: list[str] | None = None, intent: str = "existing", confirmed: bool = False) -> dict:
    return {
        "schema": REQUEST_SCHEMA,
        "request_id": "request-1",
        "explicit_scene_ref": scene,
        "manifest_revision": "1",
        "registry_revision": "1",
        "spec_revision": "spec-1",
        "requirements": {
            "subjects": ["delivery truck"],
            "actions": ["cross bridge"],
            "environment": ["mountain village"],
            "source_authority": ["approved-spec-1"],
            "camera": None,
            "timeline": None,
            "delivery": None,
            "style": None,
        },
        "engine": {
            "explicit": "test-engine",
            "existing_binding": "test-engine",
            "role": "renderer",
        },
        "intent": intent,
        "confirmed_absence": confirmed,
        "changed_surfaces": changed or [],
        "assumptions": [],
        "blocking_ambiguity": [],
    }


class OperationResolverTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        source = self.project / "assets" / "scene.txt"
        source.parent.mkdir(parents=True)
        source.write_text("canonical scene", encoding="utf-8")

        registry = ResourceRegistry(self.project)
        registry.create()
        registry.register(
            "resource.scene",
            "assets/scene.txt",
            "scene",
            "native scene source",
            ["scene.demo"],
            ["test-engine"],
        )

        manifest = ProductionManifest(self.project)
        data = manifest.create("scene.demo", "spec-1")
        data["authority"]["approved_spec"] = "approved-spec-1"
        data["authority"]["canonical_sources"] = ["assets/scene.txt"]
        data["entrypoint"] = "assets/scene.txt"
        data["engine_binding"] = {
            "name": "test-engine",
            "status": "available",
            "roles": ["renderer"],
            "runtime_ref": "native://test-engine",
        }
        data["resources"] = ["resource.scene"]
        data["resource_digests"] = {
            "resource.scene": sha256_file(source),
        }
        manifest.save(data)
        self.source = source
        self.registry = registry
        self.manifest = manifest

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_existing_valid_scene_reuse(self) -> None:
        result = resolve(self.project, request())
        self.assertEqual(result["operation"], "reuse")
        self.assertEqual(result["candidate_scene_id"], "scene.demo")

    def test_camera_change_update(self) -> None:
        result = resolve(self.project, request(changed=["camera"]))
        self.assertEqual(result["operation"], "update")
        self.assertIn("camera", result["changed_surfaces"])

    def test_action_change_update(self) -> None:
        result = resolve(self.project, request(changed=["action"]))
        self.assertEqual(result["operation"], "update")

    def test_explicit_new_scene_create(self) -> None:
        result = resolve(self.project, request(scene=None, intent="create", confirmed=True))
        self.assertEqual(result["operation"], "create")

    def test_confirmed_absence_create(self) -> None:
        result = resolve(self.project, request(scene="scene.other", intent="create", confirmed=True))
        self.assertEqual(result["operation"], "create")

    def test_missing_registry_blocked(self) -> None:
        self.registry.path.unlink()
        result = resolve(self.project, request())
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("missing resource registry", result["blocking_reasons"][0])

    def test_missing_resource_blocked(self) -> None:
        self.source.unlink()
        result = resolve(self.project, request())
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("missing resource", result["blocking_reasons"][0])

    def test_stale_manifest_revision_blocked(self) -> None:
        req = request()
        req["manifest_revision"] = "stale"
        result = resolve(self.project, req)
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("stale production manifest revision", result["blocking_reasons"][0])

    def test_stale_registry_revision_blocked(self) -> None:
        req = request()
        req["registry_revision"] = "stale"
        result = resolve(self.project, req)
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("stale resource registry revision", result["blocking_reasons"][0])

    def test_changed_resource_digest_blocked(self) -> None:
        self.source.write_text("changed", encoding="utf-8")
        result = resolve(self.project, request())
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("stale resource digest", result["blocking_reasons"][0])

    def test_ambiguous_identity_blocked(self) -> None:
        result = resolve(self.project, request(scene=None))
        self.assertEqual(result["operation"], "blocked")

        req = request()
        req["blocking_ambiguity"] = ["two candidate scenes"]
        result = resolve(self.project, req)
        self.assertEqual(result["operation"], "blocked")

    def test_unverified_engine_blocked(self) -> None:
        data = self.manifest.load("scene.demo")
        data["engine_binding"]["status"] = "unverified"
        self.manifest.save(data)
        result = resolve(self.project, request())
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("unverified", result["blocking_reasons"][0])

    def test_engine_name_mismatch_blocked(self) -> None:
        req = request()
        req["engine"]["explicit"] = "other-engine"
        req["engine"]["existing_binding"] = "other-engine"
        result = resolve(self.project, req)
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("engine binding incompatibility", result["blocking_reasons"][0])

    def test_invalid_request_blocked(self) -> None:
        req = request()
        del req["requirements"]
        result = resolve(self.project, req)
        self.assertEqual(result["operation"], "blocked")
        self.assertIn("invalid structured request", result["reason"])

    def test_deterministic_output_and_no_mutation(self) -> None:
        source_before = self.source.read_bytes()
        manifest_before = self.manifest.path("scene.demo").read_bytes()
        registry_before = self.registry.path.read_bytes()
        first = resolve(self.project, request(changed=["camera"]))
        second = resolve(self.project, request(changed=["camera"]))
        self.assertEqual(first, second)
        self.assertEqual(self.source.read_bytes(), source_before)
        self.assertEqual(self.manifest.path("scene.demo").read_bytes(), manifest_before)
        self.assertEqual(self.registry.path.read_bytes(), registry_before)

    def test_cli_resolution_compact_json(self) -> None:
        request_path = self.project / "request.json"
        request_path.write_text(json.dumps(request()), encoding="utf-8")
        cli = CORE_ROOT / "cli.py"
        command = [
            sys.executable,
            str(cli),
            "resolve",
            "--project",
            str(self.project),
            "--request",
            str(request_path),
        ]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["operation"], "reuse")


if __name__ == "__main__":
    unittest.main()
