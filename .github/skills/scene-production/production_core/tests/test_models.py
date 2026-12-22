from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE_ROOT.parent))

from production_core.models import (
    CoreError,
    IdentityError,
    PathError,
    ProductionManifest,
    ResourceRegistry,
    SchemaError,
    load_json,
)


class ProductionCoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_valid_manifest_create_load_save_and_invalid_schema(self) -> None:
        manifest = ProductionManifest(self.project)
        data = manifest.create("scene.demo", "spec-1")
        loaded = manifest.load("scene.demo")
        self.assertEqual(data, loaded)

        invalid = dict(data)
        invalid["schema"] = "unknown/schema"
        with self.assertRaises(SchemaError):
            manifest.save(invalid)

    def test_invalid_manifest_missing_required_field(self) -> None:
        manifest = ProductionManifest(self.project)
        data = manifest.create("scene.demo")
        del data["authority"]
        with self.assertRaises(SchemaError):
            manifest.save(data)

    def test_resource_register_lookup_duplicate_and_check(self) -> None:
        source = self.project / "assets" / "frame.txt"
        source.parent.mkdir(parents=True)
        source.write_text("frame-v1", encoding="utf-8")

        registry = ResourceRegistry(self.project)
        registry.create()
        registry.register("resource.frame", "assets/frame.txt", "asset", "visual frame", ["scene.demo"])
        item = registry.lookup("resource.frame")
        self.assertIsNotNone(item)
        self.assertRegex(item["digest"], r"^[0-9a-f]{64}$")

        result = registry.check()
        self.assertEqual(result["unchanged"], ["resource.frame"])
        self.assertEqual(result["changed"], [])
        self.assertEqual(result["missing"], [])

        with self.assertRaises(IdentityError):
            registry.register("resource.frame", "assets/frame.txt", "asset", "duplicate")

        source.write_text("frame-v2", encoding="utf-8")
        result = registry.check()
        self.assertEqual(result["changed"], ["resource.frame"])

        source.unlink()
        result = registry.check()
        self.assertEqual(result["missing"], ["resource.frame"])

    def test_invalid_json_and_unknown_registry_schema(self) -> None:
        registry = ResourceRegistry(self.project)
        registry.create()
        registry.path.write_text("{bad", encoding="utf-8")
        with self.assertRaises(SchemaError):
            registry.load()

        registry.path.write_text(json.dumps({
            "schema": "unknown/schema",
            "revision": "1",
            "resources": [],
        }), encoding="utf-8")
        with self.assertRaises(SchemaError):
            registry.load()

    def test_path_traversal_and_absolute_path_rejected(self) -> None:
        registry = ResourceRegistry(self.project)
        registry.create()
        with self.assertRaises(PathError):
            registry.register("resource.escape", "../outside.txt", "asset", "escape")
        with self.assertRaises(PathError):
            registry.register("resource.absolute", str(self.project / "outside.txt"), "asset", "escape")

    def test_symlink_escape_rejected_when_supported(self) -> None:
        outside = Path(self.temp.name).parent / f"{self.project.name}-outside"
        outside.mkdir(exist_ok=True)
        (outside / "secret.txt").write_text("outside", encoding="utf-8")
        link = self.project / "escape"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("directory symlink not available")

        registry = ResourceRegistry(self.project)
        registry.create()
        with self.assertRaises(PathError):
            registry.register("resource.escape", "escape/secret.txt", "asset", "escape")
        import shutil
        shutil.rmtree(outside, ignore_errors=True)

    def test_project_isolation_and_deterministic_output(self) -> None:
        with tempfile.TemporaryDirectory() as second_name:
            second = Path(second_name)
            source = self.project / "a.txt"
            source.write_text("a", encoding="utf-8")
            registry = ResourceRegistry(self.project)
            registry.create()
            registry.register("resource.a", "a.txt", "source", "source")

            first_bytes = registry.path.read_bytes()
            registry.save(registry.load())
            second_bytes = registry.path.read_bytes()
            self.assertEqual(first_bytes, second_bytes)
            self.assertFalse((second / ".tsa" / "tsavskill" / "resources" / "registry.json").exists())

    def test_cli_compact_output_and_manifest_validation(self) -> None:
        cli = CORE_ROOT / "cli.py"
        command = [
            sys.executable,
            str(cli),
            "manifest",
            "create",
            "--project",
            str(self.project),
            "--scene",
            "scene.cli",
        ]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["scene_id"], "scene.cli")

        validate_command = [
            sys.executable,
            str(cli),
            "manifest",
            "validate",
            "--project",
            str(self.project),
            "--scene",
            "scene.cli",
        ]
        validate_result = subprocess.run(
            validate_command,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(validate_result.returncode, 0, validate_result.stderr)
        validation = json.loads(validate_result.stdout)
        self.assertTrue(validation["ok"])


if __name__ == "__main__":
    unittest.main()
