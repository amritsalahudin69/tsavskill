from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE_ROOT.parent))

from production_core.models import ProductionManifest, ResourceRegistry, sha256_file
from production_core.state import (
    ProductionState,
    StateConflict,
    StateError,
    TransitionError,
)
from production_core.validation import evidence_record


class ProductionStateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        asset = self.project / "assets" / "scene.txt"
        asset.parent.mkdir(parents=True)
        asset.write_text("native scene", encoding="utf-8")

        registry = ResourceRegistry(self.project)
        registry.create()
        registry.register("resource.scene", "assets/scene.txt", "scene", "native source", ["scene.demo"])

        manifest = ProductionManifest(self.project)
        data = manifest.create("scene.demo", "spec-1")
        data["authority"]["approved_spec"] = "approved-spec"
        data["authority"]["canonical_sources"] = ["assets/scene.txt"]
        data["engine_binding"] = {
            "name": "test-engine",
            "status": "available",
            "roles": ["renderer"],
            "runtime_ref": "test-engine://1",
        }
        data["entrypoint"] = "assets/scene.txt"
        data["resources"] = ["resource.scene"]
        data["resource_digests"] = {"resource.scene": sha256_file(asset)}
        manifest.save(data)
        self.asset = asset
        self.registry = registry
        self.manifest = manifest

    def tearDown(self) -> None:
        self.temp.cleanup()

    def make_state(self, operation: str = "REUSE") -> ProductionState:
        state = ProductionState(self.project, "scene.demo")
        state.create("1", operation)
        return state

    def test_create_load_save_state(self) -> None:
        state = self.make_state()
        data = state.load()
        self.assertEqual(data["phase"], "INTAKE")
        self.assertEqual(data["manifest_revision"], "1")
        saved = state.save(dict(data), data["state_revision"])
        self.assertEqual(saved["state_revision"], 2)

    def test_valid_reuse_lifecycle_without_building(self) -> None:
        state = self.make_state("REUSE")
        data = state.transition("RESOLVED", 1)
        gates = ("source", "build", "runtime", "visual", "motion", "delivery")
        records = [
            evidence_record(self.project, "scene.demo", gate, "PASS", [], f"test {gate} evidence")
            for gate in gates
        ]
        data = state.set_resume("run validation", [], "assets/scene.txt", data["state_revision"])
        data = state.transition(
            "VALIDATING",
            data["state_revision"],
            evidence={gate: "PASS" for gate in gates},
            evidence_records=records,
        )
        data = state.transition("COMPLETE", data["state_revision"])
        self.assertEqual(data["phase"], "COMPLETE")
        self.assertEqual(state.load()["phase"], "COMPLETE")

    def test_update_and_create_require_building(self) -> None:
        for operation in ("UPDATE", "CREATE"):
            with self.subTest(operation=operation):
                state = ProductionState(self.project, f"scene.{operation.lower()}")
                manifest = ProductionManifest(self.project)
                manifest.create(f"scene.{operation.lower()}", "spec-1")
                state = ProductionState(self.project, f"scene.{operation.lower()}")
                data = state.create("1", operation)
                data = state.transition("RESOLVED", data["state_revision"])
                data = state.transition("BUILDING", data["state_revision"], changed_surfaces=["camera"])
                self.assertEqual(data["phase"], "BUILDING")

    def test_invalid_transition_blocked(self) -> None:
        state = self.make_state("UPDATE")
        data = state.transition("RESOLVED", 1)
        with self.assertRaises(TransitionError):
            state.transition("COMPLETE", data["state_revision"])

    def test_reuse_cannot_enter_building(self) -> None:
        state = self.make_state("REUSE")
        data = state.transition("RESOLVED", 1)
        with self.assertRaises(TransitionError):
            state.transition("BUILDING", data["state_revision"])

    def test_complete_requires_passed_evidence(self) -> None:
        state = self.make_state("REUSE")
        data = state.transition("RESOLVED", 1)
        data = state.set_resume("run validation", ["source"], "assets/scene.txt", data["state_revision"])
        data = state.transition("VALIDATING", data["state_revision"], evidence={"source": "NOT_TESTED"})
        with self.assertRaises(TransitionError):
            state.transition("COMPLETE", data["state_revision"])

    def test_revision_conflict_rejected(self) -> None:
        state = self.make_state()
        data = state.load()
        state.transition("RESOLVED", data["state_revision"])
        with self.assertRaises(StateConflict):
            state.transition("BLOCKED", data["state_revision"])

    def test_stale_manifest_revision(self) -> None:
        state = self.make_state()
        manifest = self.manifest.load("scene.demo")
        manifest["revision"] = "2"
        self.manifest.save(manifest)
        result = state.resume_summary()
        self.assertFalse(result["valid"])
        self.assertIn("stale manifest revision", result["blocking_reasons"])

    def test_changed_resource_digest(self) -> None:
        state = self.make_state()
        self.asset.write_text("changed native scene", encoding="utf-8")
        result = state.resume_summary()
        self.assertFalse(result["valid"])
        self.assertTrue(any("changed resource digest" in reason for reason in result["blocking_reasons"]))

    def test_missing_resource_and_checkpoint(self) -> None:
        state = self.make_state()
        data = state.transition("RESOLVED", 1)
        data = state.transition("VALIDATING", data["state_revision"], evidence={"source": "PASS"}, checkpoint="cp-1")
        self.asset.unlink()
        result = state.resume_summary()
        self.assertFalse(result["valid"])
        self.assertEqual(result["checkpoint"], "cp-1")
        self.assertTrue(any("missing resource" in reason for reason in result["blocking_reasons"]))

    def test_invalid_and_unknown_state_schema(self) -> None:
        state = self.make_state()
        data = state.load()
        data["schema"] = "unknown"
        state.path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(Exception):
            state.load()
        data = state.load() if False else None

    def test_project_isolation_and_compact_resume(self) -> None:
        state = self.make_state()
        summary1 = state.resume_summary()
        summary2 = state.resume_summary()
        self.assertEqual(summary1, summary2)
        self.assertEqual(set(summary1), {
            "scene_id", "operation", "manifest_revision", "state_revision", "phase",
            "checkpoint", "changed_surfaces", "pending_actions", "resume", "valid",
            "blocking_reasons",
        })

    def test_cross_process_checkpoint_resume(self) -> None:
        cli = CORE_ROOT / "cli.py"
        create = subprocess.run([
            sys.executable, str(cli), "state", "create",
            "--project", str(self.project), "--scene", "scene.demo",
            "--manifest-revision", "1", "--operation", "REUSE",
        ], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(create.returncode, 0, create.stderr)

        checkpoint = subprocess.run([
            sys.executable, str(cli), "state", "checkpoint",
            "--project", str(self.project), "--scene", "scene.demo",
            "--revision", "1", "--phase", "RESOLVED",
            "--checkpoint", "cp-cross-process",
            "--evidence", '{"source":"PASS"}',
        ], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(checkpoint.returncode, 0, checkpoint.stderr)

        resume = subprocess.run([
            sys.executable, str(cli), "state", "resume",
            "--project", str(self.project), "--scene", "scene.demo",
        ], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(resume.returncode, 0, resume.stderr)
        summary = json.loads(resume.stdout)
        self.assertEqual(summary["checkpoint"], "cp-cross-process")
        self.assertEqual(summary["phase"], "RESOLVED")


if __name__ == "__main__":
    unittest.main()
