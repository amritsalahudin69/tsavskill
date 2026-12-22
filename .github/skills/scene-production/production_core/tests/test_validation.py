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
from production_core.state import ProductionState, TransitionError
from production_core.validation import (
    evidence_record,
    plan_validation,
    validate_complete_evidence,
)


class SelectiveValidationPlannerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)
        asset = self.project / "assets" / "scene.txt"
        asset.parent.mkdir(parents=True)
        asset.write_text("native scene", encoding="utf-8")
        registry = ResourceRegistry(self.project)
        registry.create()
        registry.register("resource.scene", "assets/scene.txt", "scene", "native source", ["scene.demo"], ["test-engine"])
        manifest = ProductionManifest(self.project)
        data = manifest.create("scene.demo", "spec-1")
        data["authority"]["approved_spec"] = "approved-spec"
        data["authority"]["canonical_sources"] = ["assets/scene.txt"]
        data["entrypoint"] = "assets/index.html"
        data["engine_binding"] = {
            "name": "test-engine",
            "status": "available",
            "roles": ["renderer"],
            "runtime_ref": "test-engine://1",
        }
        data["resources"] = ["resource.scene"]
        data["resource_digests"] = {"resource.scene": sha256_file(asset)}
        manifest.save(data)
        self.asset = asset
        self.registry = registry
        self.manifest = manifest

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_camera_only_change(self) -> None:
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"])
        self.assertEqual(plan["gates"]["camera"] if "camera" in plan["gates"] else None, None)
        self.assertEqual(plan["gates"]["build"], "REQUIRED")
        self.assertEqual(plan["gates"]["runtime"], "REQUIRED")
        self.assertEqual(plan["gates"]["visual"], "REQUIRED")
        self.assertEqual(plan["gates"]["motion"], "REQUIRED")
        self.assertIn("build", plan["required_validation"])
        self.assertIn("build", plan["pending_evidence"])

    def test_lighting_only_change(self) -> None:
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["lighting"])
        self.assertEqual(plan["gates"]["visual"], "REQUIRED")
        record = evidence_record(self.project, "scene.demo", "motion", "PASS", ["lighting"], "existing motion evidence")
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["lighting"], [record])
        self.assertEqual(plan["gates"]["motion"], "REUSE_EVIDENCE")
        self.assertIn("motion", plan["satisfied_evidence"])

    def test_character_action_change(self) -> None:
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["character_action"])
        self.assertEqual(plan["gates"]["source"], "REQUIRED")
        self.assertEqual(plan["gates"]["motion"], "REQUIRED")

    def test_timeline_change(self) -> None:
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["timeline"])
        self.assertTrue(all(value == "REQUIRED" for value in plan["gates"].values()))

    def test_delivery_change(self) -> None:
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["delivery"])
        self.assertEqual(plan["gates"]["delivery"], "REQUIRED")
        record = evidence_record(self.project, "scene.demo", "runtime", "PASS", ["delivery"], "existing runtime evidence")
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["delivery"], [record])
        self.assertEqual(plan["gates"]["runtime"], "REUSE_EVIDENCE")

    def test_engine_binding_change(self) -> None:
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["engine_binding"])
        self.assertEqual(plan["gates"]["runtime"], "REQUIRED")
        self.assertEqual(plan["gates"]["delivery"], "REQUIRED")

    def test_valid_evidence_reuse(self) -> None:
        records = [
            evidence_record(self.project, "scene.demo", "source", "PASS", ["camera"], "existing source review"),
            evidence_record(self.project, "scene.demo", "delivery", "PASS", ["camera"], "existing delivery result"),
        ]
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"], records)
        self.assertIn("source", plan["reusable_evidence"])
        self.assertIn("delivery", plan["reusable_evidence"])
        self.assertEqual(plan["gates"]["source"], "REUSE_EVIDENCE")
        self.assertEqual(plan["gates"]["delivery"], "REUSE_EVIDENCE")

    def test_stale_evidence_invalidation(self) -> None:
        record = evidence_record(self.project, "scene.demo", "source", "PASS", ["camera"], "valid source check")
        record["fingerprint"] = "0" * 64
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"], [record])
        self.assertIn("source", plan["invalidated_evidence"])
        self.assertIn("source", plan["pending_evidence"])

    def test_dependency_digest_mismatch_and_missing_dependency(self) -> None:
        self.asset.write_text("changed", encoding="utf-8")
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"])
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("dependency digest mismatch", plan["blocking_reasons"][0])

        self.asset.unlink()
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"])
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("missing dependency", " ".join(plan["blocking_reasons"]))

    def test_runtime_version_mismatch_and_missing_evidence(self) -> None:
        record = evidence_record(self.project, "scene.demo", "runtime", "PASS", ["camera"], "runtime pass")
        manifest = self.manifest.load("scene.demo")
        manifest["engine_binding"]["runtime_ref"] = "test-engine://2"
        self.manifest.save(manifest)
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"], [record])
        self.assertIn("runtime", plan["pending_evidence"])
        self.assertIn("runtime", plan["invalidated_evidence"])

    def test_matching_pass_satisfies_previously_required_gate_and_allows_ready(self) -> None:
        records = [
            evidence_record(self.project, "scene.demo", gate, "PASS", ["camera"], f"{gate} evidence")
            for gate in ("source", "build", "runtime", "visual", "motion", "delivery")
        ]
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"], records)
        self.assertEqual(plan["status"], "READY")
        self.assertEqual(plan["pending_evidence"], [])
        self.assertEqual(plan["required_evidence"], [])
        self.assertEqual(plan["satisfied_evidence"], [
            "build", "delivery", "motion", "runtime", "source", "visual",
        ])
        self.assertEqual(plan["gates"]["build"], "REUSE_EVIDENCE")
        self.assertEqual(plan["required_validation"], ["build", "motion", "runtime", "visual"])

        state = ProductionState(self.project, "scene.demo")
        state.create("1", "UPDATE")
        current = state.transition("RESOLVED", 1)
        current = state.transition("BUILDING", current["state_revision"], changed_surfaces=["camera"])
        evidence = {
            gate: "PASS"
            for gate in ("source", "build", "runtime", "visual", "motion", "delivery")
        }
        current = state.transition(
            "VALIDATING",
            current["state_revision"],
            evidence=evidence,
            evidence_records=records,
        )
        current = state.set_resume(
            "complete validation",
            ["build", "motion", "runtime", "visual"],
            "assets/index.html",
            current["state_revision"],
        )
        current = state.transition("COMPLETE", current["state_revision"])
        self.assertEqual(current["phase"], "COMPLETE")

        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            asset = project / "assets" / "index.html"
            asset.parent.mkdir(parents=True)
            asset.write_text("<html>scene</html>", encoding="utf-8")
            registry = ResourceRegistry(project)
            registry.create()
            registry.register(
                "resource.scene",
                "assets/index.html",
                "scene",
                "native scene",
                ["scene.cli"],
                ["test-engine"],
            )
            manifest = ProductionManifest(project)
            data = manifest.create("scene.cli", "spec-1")
            data["authority"]["approved_spec"] = "approved cli scene"
            data["entrypoint"] = "assets/index.html"
            data["engine_binding"] = {
                "name": "test-engine",
                "status": "available",
                "roles": ["renderer"],
                "runtime_ref": "test-engine://1",
            }
            data["resources"] = ["resource.scene"]
            data["resource_digests"] = {"resource.scene": sha256_file(asset)}
            manifest.save(data)
            records = [
                evidence_record(project, "scene.cli", gate, "PASS", ["camera"], f"{gate} evidence")
                for gate in ("source", "build", "runtime", "visual", "motion", "delivery")
            ]
            records_path = project / "evidence.json"
            records_path.write_text(json.dumps(records), encoding="utf-8")
            cli = CORE_ROOT / "cli.py"

            create = subprocess.run([
                sys.executable, str(cli), "state", "create",
                "--project", str(project), "--scene", "scene.cli",
                "--manifest-revision", "1", "--operation", "UPDATE",
            ], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(create.returncode, 0, create.stderr)

            revision = 1
            for phase in ("RESOLVED", "BUILDING", "VALIDATING"):
                command = [
                    sys.executable, str(cli), "state", "checkpoint",
                    "--project", str(project), "--scene", "scene.cli",
                    "--revision", str(revision), "--phase", phase,
                    "--checkpoint", phase.lower(), "--changed", "camera",
                ]
                if phase == "VALIDATING":
                    command.extend([
                        "--evidence",
                        json.dumps({gate: "PASS" for gate in (
                            "source", "build", "runtime", "visual", "motion", "delivery",
                        )}),
                        "--evidence-records", str(records_path),
                        "--required-evidence", "build",
                        "--required-evidence", "motion",
                        "--required-evidence", "runtime",
                        "--required-evidence", "visual",
                        "--entrypoint", "assets/index.html",
                    ])
                result = subprocess.run(
                    command, capture_output=True, text=True, encoding="utf-8"
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                state_data = json.loads(result.stdout)["state"]
                revision = state_data["state_revision"]

            complete = subprocess.run([
                sys.executable, str(cli), "state", "checkpoint",
                "--project", str(project), "--scene", "scene.cli",
                "--revision", str(revision), "--phase", "COMPLETE",
                "--checkpoint", "evidence-complete", "--changed", "camera",
                "--evidence", json.dumps({
                    gate: "PASS"
                    for gate in ("source", "build", "runtime", "visual", "motion", "delivery")
                }),
                "--evidence-records", str(records_path),
            ], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(complete.returncode, 0, complete.stderr)
            self.assertEqual(json.loads(complete.stdout)["state"]["phase"], "COMPLETE")

    def test_failed_missing_and_stale_evidence_remain_pending(self) -> None:
        failed = evidence_record(self.project, "scene.demo", "build", "FAIL", ["camera"], "failed build")
        not_tested = evidence_record(self.project, "scene.demo", "runtime", "NOT_TESTED", ["camera"], "not tested")
        stale = evidence_record(self.project, "scene.demo", "visual", "PASS", ["camera"], "stale visual")
        stale["fingerprint"] = "0" * 64
        source = evidence_record(self.project, "scene.demo", "source", "PASS", ["camera"], "source pass")
        plan = plan_validation(
            self.project,
            "scene.demo",
            "UPDATE",
            ["camera"],
            [failed, not_tested, stale, source],
        )
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("build", plan["pending_evidence"])
        self.assertIn("runtime", plan["pending_evidence"])
        self.assertIn("visual", plan["pending_evidence"])
        self.assertIn("delivery", plan["pending_evidence"])
        self.assertIn("visual", plan["invalidated_evidence"])
        self.assertIn("source", plan["satisfied_evidence"])

    def test_multiple_changed_surfaces_combine_requirements_conservatively(self) -> None:
        camera_delivery = plan_validation(
            self.project, "scene.demo", "UPDATE", ["camera", "delivery"]
        )
        self.assertEqual(
            camera_delivery["required_validation"],
            ["build", "delivery", "motion", "runtime", "visual"],
        )
        camera_lighting = plan_validation(
            self.project, "scene.demo", "UPDATE", ["camera", "lighting"]
        )
        self.assertIn("motion", camera_lighting["required_validation"])
        action_delivery = plan_validation(
            self.project, "scene.demo", "UPDATE", ["action", "delivery"]
        )
        self.assertEqual(
            action_delivery["required_validation"],
            ["build", "delivery", "motion", "runtime", "source", "visual"],
        )

    def test_evidence_metadata_must_match_its_fingerprint_context(self) -> None:
        record = evidence_record(self.project, "scene.demo", "build", "PASS", ["camera"], "build")
        record["entrypoint"] = "different.html"
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"], [record])
        self.assertIn("build", plan["pending_evidence"])
        self.assertIn("build", plan["invalidated_evidence"])

    def test_unknown_changed_surface_blocked(self) -> None:
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["unknown_surface"])
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("unknown changed surface", plan["blocking_reasons"][0])

    def test_required_gate_completion_guard_and_pass_without_evidence(self) -> None:
        record = evidence_record(self.project, "scene.demo", "source", "PASS", ["camera"], "source pass")
        ok, reasons = validate_complete_evidence(
            self.project,
            "scene.demo",
            "UPDATE",
            ["camera"],
            ["source"],
            [record],
        )
        self.assertTrue(ok)

        ok, reasons = validate_complete_evidence(
            self.project,
            "scene.demo",
            "UPDATE",
            ["camera"],
            ["source"],
            [],
        )
        self.assertFalse(ok)
        self.assertTrue(reasons)

    def test_complete_state_rejects_pass_without_matching_record(self) -> None:
        state = ProductionState(self.project, "scene.demo")
        state.create("1", "UPDATE")
        data = state.transition("RESOLVED", 1)
        data = state.transition("BUILDING", data["state_revision"], changed_surfaces=["camera"])
        data = state.transition("VALIDATING", data["state_revision"], evidence={"source": "PASS"})
        data = state.set_resume("complete validation", ["source"], "assets/index.html", data["state_revision"])
        with self.assertRaises(TransitionError):
            state.transition("COMPLETE", data["state_revision"], evidence={"source": "PASS"})

    def test_complete_state_cannot_bypass_plan_with_empty_required_list(self) -> None:
        state = ProductionState(self.project, "scene.demo")
        state.create("1", "UPDATE")
        data = state.transition("RESOLVED", 1)
        data = state.transition("BUILDING", data["state_revision"], changed_surfaces=["camera"])
        data = state.transition("VALIDATING", data["state_revision"])
        data = state.set_resume(None, [], "assets/index.html", data["state_revision"])
        with self.assertRaises(TransitionError):
            state.transition("COMPLETE", data["state_revision"])

    def test_blocked_outcome(self) -> None:
        manifest = self.manifest.load("scene.demo")
        manifest["engine_binding"]["status"] = "unverified"
        self.manifest.save(manifest)
        plan = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"])
        self.assertEqual(plan["status"], "BLOCKED")
        self.assertIn("engine binding", plan["blocking_reasons"][0])

    def test_deterministic_plan_and_gate_comparison(self) -> None:
        records = [
            evidence_record(self.project, "scene.demo", "source", "PASS", ["camera"], "source evidence"),
            evidence_record(self.project, "scene.demo", "delivery", "PASS", ["camera"], "delivery evidence"),
        ]
        limited = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"], records)
        repeated = plan_validation(self.project, "scene.demo", "UPDATE", ["camera"], records)
        self.assertEqual(limited, repeated)
        full = plan_validation(self.project, "scene.demo", "CREATE", [])
        limited_required = len(limited["required_evidence"])
        full_required = len(full["required_evidence"])
        self.assertLess(limited_required, full_required)

    def test_cli_validation_plan_compact_json(self) -> None:
        cli = CORE_ROOT / "cli.py"
        result = subprocess.run([
            sys.executable,
            str(cli),
            "validation",
            "plan",
            "--project",
            str(self.project),
            "--scene",
            "scene.demo",
            "--operation",
            "UPDATE",
            "--changed",
            "camera",
        ], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["operation"], "UPDATE")


if __name__ == "__main__":
    unittest.main()
