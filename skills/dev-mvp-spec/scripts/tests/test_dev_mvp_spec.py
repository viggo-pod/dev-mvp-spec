from __future__ import annotations

import builtins
import importlib.machinery
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "dev-mvp-spec"
LOADER = importlib.machinery.SourceFileLoader("dev_mvp_spec_cli", str(SCRIPT))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[LOADER.name] = MODULE
SPEC.loader.exec_module(MODULE)


class DevMvpSpecTest(unittest.TestCase):
    def setUp(self) -> None:
        self.state = tempfile.TemporaryDirectory()
        os.environ["DEV_MVP_SPEC_STATE_DIR"] = self.state.name

    def tearDown(self) -> None:
        os.environ.pop("DEV_MVP_SPEC_STATE_DIR", None)
        self.state.cleanup()

    def run_main(self, *args: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = MODULE.main(list(args))
        return code, stdout.getvalue(), stderr.getvalue()

    def create(self, parent: Path, name: str = "example") -> tuple[Path, Path]:
        spec = parent / f"{name}-spec"
        implementation = parent / name
        spec.mkdir()
        self.assertEqual(self.run_main("--init", str(spec))[0], 0)
        return spec, implementation

    def set_task_state(self, spec: Path, state: str) -> None:
        path = spec / "TODOs.md"
        lines = path.read_text(encoding="utf-8").splitlines()
        rows = MODULE.parse_table(path, MODULE.TASK_MARKER, MODULE.TASK_HEADER, [], "MVS200")
        cells = rows[0].cells.copy()
        cells[5] = state
        lines[rows[0].line - 1] = "| " + " | ".join(cells) + " |"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def set_evidence(self, spec: Path, review: str, audit: str, final_revision: str = "none") -> None:
        path = spec / "TODOs.md"
        lines = path.read_text(encoding="utf-8").splitlines()
        rows = MODULE.parse_table(path, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")
        cells = rows[0].cells.copy()
        cells[2:7] = [review, audit, final_revision, "checks", "evidence"]
        lines[rows[0].line - 1] = "| " + " | ".join(cells) + " |"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def set_active_progress(self, spec: Path, task_id: str = "INIT-01") -> None:
        path = spec / "PROGRESS.md"
        lines = path.read_text(encoding="utf-8").splitlines()
        deliveries = MODULE.parse_table(path, MODULE.DELIVERY_MARKER, MODULE.DELIVERY_HEADER, [], "MVS301")
        delivery_cells = deliveries[0].cells.copy()
        delivery_cells[1] = "active"
        lines[deliveries[0].line - 1] = "| " + " | ".join(delivery_cells) + " |"
        stages = MODULE.parse_table(path, MODULE.STAGE_MARKER, MODULE.STAGE_HEADER, [], "MVS302")
        cells = stages[0].cells.copy()
        cells[2], cells[3] = "active", task_id
        lines[stages[0].line - 1] = "| " + " | ".join(cells) + " |"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def write_handoff(self, spec: Path, *, handoff_id: str = "H-TEST-01", state: str = "issued", seal: bool = True) -> Path:
        project = MODULE.parse_workspace(spec, [])
        assert project
        if not (project.implementation / ".git").exists():
            subprocess.run(["git", "init"], cwd=project.implementation, check=True, capture_output=True)
            subprocess.run(["git", "add", "."], cwd=project.implementation, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "baseline"], cwd=project.implementation, check=True, capture_output=True)
        todo = spec / "TODOs.md"
        lines = todo.read_text(encoding="utf-8").splitlines()
        evidence = MODULE.parse_table(todo, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")[0]
        cells = evidence.cells.copy(); cells[5] = '["python -m unittest"]'
        lines[evidence.line - 1] = "| " + " | ".join(cells) + " |"
        todo.write_text("\n".join(lines) + "\n", encoding="utf-8")
        if not (spec / ".git").exists():
            subprocess.run(["git", "init"], cwd=spec, check=True, capture_output=True)
            subprocess.run(["git", "add", "."], cwd=spec, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "baseline"], cwd=spec, check=True, capture_output=True)
        snapshot, errors = MODULE.mvp_handoff_snapshot(spec, "INIT-01")
        self.assertEqual(errors, [])
        assert snapshot
        payload = {
            "handoff_schema": 2,
            "handoff_id": handoff_id,
            "framework": "dev-mvp-spec",
            **snapshot,
            "handoff_state": state,
            "issued_by": "main-session",
            "issued_at": "2026-10-28T00:00:00Z",
            "state_history": [{"state": "issued", "actor": "main-session", "at": "2026-10-28T00:00:00Z"}],
        }
        payload["issued_digest"] = MODULE.issued_digest(payload)
        directory = spec / "handoffs"
        directory.mkdir(exist_ok=True)
        path = directory / f"{handoff_id}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        if seal:
            self.assertEqual(MODULE.seal_handoff(spec, "INIT-01"), 0)
        return path

    def return_handoff(self, path: Path, implementation: Path, commit: str, changed_files: list[str], scope: list[str]) -> None:
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["handoff_state"] = "returned"
        payload["state_history"].extend([
            {"state": "accepted", "actor": "implementation-session", "at": "2026-10-28T00:01:00Z"},
            {"state": "working", "actor": "implementation-session", "at": "2026-10-28T00:02:00Z"},
            {"state": "returned", "actor": "implementation-session", "at": "2026-10-28T00:03:00Z"},
        ])
        payload["return"] = {
            "handoff_id": payload["handoff_id"], "handoff_state": "returned",
            "issued_digest": payload["issued_digest"], "implementation_commit": commit,
            "implementation_scope_digest": MODULE.digest_specs(implementation, scope),
            "changed_files": changed_files,
            "checks": [{"command": "python -m unittest", "result": "passed", "exit_code": 0, "output_digest": f"sha256:{'0' * 64}", "revision": commit}],
            "findings": [], "summary": "done",
        }
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def test_empty_invocation_prints_help(self) -> None:
        code, output, _ = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("--list-projects", output)
        self.assertIn("--resume", output)
        self.assertIn("--handoff-check", output)

    def test_valid_handoff_can_be_checked_and_exported_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "active")
            self.set_active_progress(spec)
            path = self.write_handoff(spec)
            before = path.read_bytes()
            self.assertEqual(self.run_main("--handoff-check", str(spec), "--task", "INIT-01")[0], 0)
            code, output, _ = self.run_main("--handoff-export", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output)["handoff_id"], "H-TEST-01")
            self.assertEqual(before, path.read_bytes())

    def test_handoff_id_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary)); self.set_task_state(spec, "active"); self.set_active_progress(spec)
            path = self.write_handoff(spec)
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["handoff_id"] = "../../../receipt"
            payload["issued_digest"] = MODULE.issued_digest(payload)
            errors = MODULE.validate_contract(payload, "dev-mvp-spec")
            self.assertTrue(any("safe identifier" in error for error in errors))
            for reserved in ("CON", "prn.txt", "COM1", "LPT9.log", "name."):
                payload["handoff_id"] = reserved
                self.assertTrue(any("safe identifier" in error for error in MODULE.validate_contract(payload, "dev-mvp-spec")))

    def test_handoff_rejects_state_directory_inside_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary)); self.set_task_state(spec, "active"); self.set_active_progress(spec); self.write_handoff(spec)
            previous = os.environ["DEV_MVP_SPEC_STATE_DIR"]
            os.environ["DEV_MVP_SPEC_STATE_DIR"] = str(spec / ".state")
            try:
                code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            finally:
                os.environ["DEV_MVP_SPEC_STATE_DIR"] = previous
            self.assertEqual(code, 2)
            self.assertIn("outside both project workspaces", error)

    def test_sealed_authority_rejects_recomputed_issued_envelope(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary)); self.set_task_state(spec, "active"); self.set_active_progress(spec)
            path = self.write_handoff(spec)
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["issued_at"] = "2026-10-28T01:00:00Z"
            payload["state_history"][0]["at"] = payload["issued_at"]
            payload["issued_digest"] = MODULE.issued_digest(payload)
            path.write_text(json.dumps(payload), encoding="utf-8")
            anchor = MODULE.handoff_anchor_path(spec, "H-TEST-01")
            before = anchor.read_bytes()
            self.assertEqual(MODULE.seal_handoff(spec, "INIT-01"), 1)
            self.assertEqual(anchor.read_bytes(), before)
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("sealed handoff authority differs", error)

    def test_handoff_rejects_dirty_path_outside_infrastructure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary)); self.set_task_state(spec, "active"); self.set_active_progress(spec)
            self.write_handoff(spec)
            (implementation / "outside.txt").write_text("unexpected\n", encoding="utf-8")
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("unsealed changes", error)

    def test_handoff_rejects_rename_into_infrastructure(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary)); self.set_task_state(spec, "active"); self.set_active_progress(spec); self.write_handoff(spec)
            destination = spec / "handoffs/verifications/H-TEST-01.json"
            destination.parent.mkdir()
            subprocess.run(["git", "mv", "README.md", str(destination.relative_to(spec))], cwd=spec, check=True)
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("README.md", error)

    def test_seal_selects_new_active_handoff_over_history(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary)); self.set_task_state(spec, "active"); self.set_active_progress(spec)
            first = self.write_handoff(spec)
            payload = json.loads(first.read_text(encoding="utf-8"))
            payload["handoff_state"] = "expired"
            payload["state_history"].append({"state": "expired", "actor": "main-session", "at": "2026-10-28T00:01:00Z"})
            first.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            subprocess.run(["git", "add", "handoffs/H-TEST-01.json"], cwd=spec, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "archive expired handoff"], cwd=spec, check=True, capture_output=True)
            second = self.write_handoff(spec, handoff_id="H-TEST-02")
            self.assertTrue(MODULE.handoff_anchor_path(spec, "H-TEST-02").is_file())
            self.assertTrue(second.is_file())

    def test_handoff_state_chain_and_required_checks_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "active"); self.set_active_progress(spec)
            path = self.write_handoff(spec)
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["handoff_state"] = "verified"
            payload["state_history"].append({"state": "verified", "actor": "main-session", "at": "2026-10-28T00:01:00Z"})
            errors = MODULE.validate_contract(payload, "dev-mvp-spec")
            self.assertTrue(any("invalid handoff transition" in error for error in errors))
            payload["handoff_state"] = "returned"
            payload["state_history"] = [
                {"state": "issued", "actor": "main-session", "at": "2026-10-28T00:00:00Z"},
                {"state": "accepted", "actor": "implementation-session", "at": "2026-10-28T00:01:00Z"},
                {"state": "working", "actor": "implementation-session", "at": "2026-10-28T00:02:00Z"},
                {"state": "returned", "actor": "implementation-session", "at": "2026-10-28T00:03:00Z"},
            ]
            payload["return"] = {"handoff_id": payload["handoff_id"], "handoff_state": "returned", "issued_digest": payload["issued_digest"], "implementation_commit": payload["base_commit"], "implementation_scope_digest": f"sha256:{'0' * 64}", "changed_files": ["x"], "checks": [{"command": "different", "result": "passed", "exit_code": 0, "output_digest": f"sha256:{'0' * 64}", "revision": payload["base_commit"]}], "findings": [], "summary": "done"}
            errors = MODULE.validate_contract(payload, "dev-mvp-spec")
            self.assertTrue(any("match required_checks exactly" in error for error in errors))
            payload["state_history"][1]["at"] = payload["state_history"][0]["at"]
            errors = MODULE.validate_contract(payload, "dev-mvp-spec")
            self.assertTrue(any("strictly increasing" in error for error in errors))

    def test_handoff_rejects_timezone_naive_history_without_crashing(self) -> None:
        record = {
            "issued_at": "2026-10-28T00:00:00Z",
            "handoff_state": "accepted",
            "state_history": [
                {"state": "issued", "actor": "main-session", "at": "2026-10-28T00:00:00Z"},
                {"state": "accepted", "actor": "implementation-session", "at": "2026-10-28T00:01:00"},
            ],
        }

        errors = MODULE.validate_contract(record, "dev-mvp-spec")

        self.assertIn("state_history[1] at must be timezone-aware ISO-8601", errors)

    def test_verified_handoff_rejects_inline_self_attestation(self) -> None:
        record = {"handoff_state": "verified", "verification": {"verified_by": "main-session"}}
        errors = MODULE.validate_contract(record, "dev-mvp-spec")
        self.assertTrue(any("separate main-session receipt" in error for error in errors))

    def test_verified_handoff_full_sealed_success_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            self.set_task_state(spec, "active"); self.set_active_progress(spec)
            handoff = self.write_handoff(spec)
            (implementation / "app.py").write_text("value = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.py"], cwd=implementation, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "implementation"], cwd=implementation, check=True, capture_output=True)
            commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=implementation, check=True, capture_output=True, text=True).stdout.strip()
            self.return_handoff(handoff, implementation, commit, ["app.py"], ["path:."])
            payload = json.loads(handoff.read_text(encoding="utf-8"))
            payload["handoff_state"] = "verified"
            payload["state_history"].append({"state": "verified", "actor": "main-session", "at": "2026-10-28T00:04:00Z"})
            handoff.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            receipt = {"handoff_id": payload["handoff_id"], "issued_digest": payload["issued_digest"], "project_path": payload["project_path"], "task_id": payload["task_id"], "verified_by": "main-session", "verified_at": "2026-10-28T00:04:00Z", "return_digest": MODULE.canonical_payload_digest(payload["return"]), "evidence_digest": f"sha256:{'1' * 64}"}
            verification = spec / "handoffs/verifications/H-TEST-01.json"
            verification.parent.mkdir()
            verification.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            self.assertEqual(MODULE.seal_handoff(spec, "INIT-01"), 0)
            self.assertEqual(self.run_main("--handoff-check", str(spec), "--task", "INIT-01")[0], 0)
            receipt["verified_at"] = "2000-01-01T00:00:00Z"
            verification.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("must equal the verified state event", error)
            receipt["verified_at"] = "2026-10-28T00:04:00Z"
            verification.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            payload["state_history"][1]["at"] = "2026-10-28T00:01:30Z"
            handoff.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("state history differs", error)

    def test_handoff_status_rejects_malformed_record(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            directory = spec / "handoffs"; directory.mkdir()
            (directory / "bad.json").write_text('{"handoff_id":"H-BAD","task_id":"INIT-01","handoff_state":"issued"}', encoding="utf-8")
            code, output, _ = self.run_main("--handoff-status", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("effective=invalid", output)

    def test_handoff_requires_revision_scope_and_acceptance(self) -> None:
        errors = MODULE.validate_contract({"framework": "dev-mvp-spec"}, "dev-mvp-spec")
        self.assertTrue(any("missing fields" in error for error in errors))
        self.assertTrue(any("input_revision" in error for error in errors))
        self.assertTrue(any("implementation_scope" in error for error in errors))
        self.assertTrue(any("acceptance_criteria" in error for error in errors))

    def test_handoff_revision_drift_expires_and_duplicate_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "active")
            self.set_active_progress(spec)
            self.write_handoff(spec)
            self.write_handoff(spec, handoff_id="H-TEST-02", seal=False)
            code, output, _ = self.run_main("--handoff-status", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("effective=conflict", output)
            (spec / "PRD.md").write_text("# changed\n", encoding="utf-8")
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertTrue("expected exactly one" in error or "expired" in error)

    def test_handoff_rejects_inactive_stage_and_incomplete_dependency(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "active")
            snapshot, errors = MODULE.mvp_handoff_snapshot(spec, "INIT-01")
            self.assertIsNone(snapshot)
            self.assertTrue(any("active task" in error for error in errors))
            self.set_active_progress(spec)
            path = spec / "TODOs.md"
            lines = path.read_text(encoding="utf-8").splitlines()
            row = MODULE.parse_table(path, MODULE.TASK_MARKER, MODULE.TASK_HEADER, [], "MVS200")[0]
            cells = row.cells.copy(); cells[6] = '["MISSING"]'
            lines[row.line - 1] = "| " + " | ".join(cells) + " |"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            snapshot, errors = MODULE.mvp_handoff_snapshot(spec, "INIT-01")
            self.assertIsNone(snapshot)
            self.assertTrue(any("dependency" in error for error in errors))

    def test_handoff_rejects_open_finding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            self.set_task_state(spec, "active")
            self.set_active_progress(spec)
            handoff = self.write_handoff(spec)
            (implementation / "app.py").write_text("value = 1\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=implementation, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "implementation"], cwd=implementation, check=True, capture_output=True)
            commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=implementation, check=True, capture_output=True, text=True).stdout.strip()
            self.return_handoff(handoff, implementation, commit, ["app.py"], ["path:."])
            path = spec / "TODOs.md"
            with path.open("a", encoding="utf-8") as handle:
                handle.write("| F-01 | INIT-01 | review | pending | expected | actual | path:. | evidence | none | none |\n")
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("open findings", error)

    def test_returned_handoff_rejects_commit_changes_outside_scope(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            (implementation / "src").mkdir()
            todo = spec / "TODOs.md"
            lines = todo.read_text(encoding="utf-8").splitlines()
            row = MODULE.parse_table(todo, MODULE.TASK_MARKER, MODULE.TASK_HEADER, [], "MVS200")[0]
            cells = row.cells.copy(); cells[5] = "active"; cells[8] = '["path:src"]'
            lines[row.line - 1] = "| " + " | ".join(cells) + " |"
            todo.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.set_active_progress(spec)
            handoff_path = self.write_handoff(spec)
            (implementation / "src/app.py").write_text("value = 1\n", encoding="utf-8")
            (implementation / "outside.txt").write_text("outside\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=implementation, check=True)
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "test"], cwd=implementation, check=True, capture_output=True)
            commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=implementation, check=True, capture_output=True, text=True).stdout.strip()
            self.return_handoff(handoff_path, implementation, commit, ["outside.txt", "src/app.py"], ["path:src"])
            code, _, error = self.run_main("--handoff-check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("outside scope", error)

    def test_doctor_reports_stale_registry_without_deleting_it(self) -> None:
        registry = MODULE.registry_path()
        registry.parent.mkdir(parents=True, exist_ok=True)
        registry.write_text(json.dumps({"schema": 1, "projects": [{"specification": "/missing/spec", "implementation": "/missing/impl", "schema": "2"}]}), encoding="utf-8")
        before = registry.read_bytes()
        os.environ["DEV_SKILL_DOCTOR_CHILD"] = "1"
        try:
            code, output, _ = self.run_main("--doctor")
        finally:
            os.environ.pop("DEV_SKILL_DOCTOR_CHILD", None)
        self.assertEqual(code, 1)
        self.assertIn("stale/unavailable", output)
        self.assertEqual(before, registry.read_bytes())

    def test_doctor_is_read_only_and_checks_registered_projects(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "active"); self.set_active_progress(spec)
            self.write_handoff(spec)
            (spec / "PRD.md").write_text("# drift\n", encoding="utf-8")
            before = {path.relative_to(SCRIPT.parents[1]): path.read_bytes() for path in SCRIPT.parents[1].rglob("*") if path.is_file() and ".git" not in path.parts and "__pycache__" not in path.parts}
            os.environ["DEV_SKILL_DOCTOR_CHILD"] = "1"
            try:
                code, output, _ = self.run_main("--doctor")
            finally:
                os.environ.pop("DEV_SKILL_DOCTOR_CHILD", None)
            after = {path.relative_to(SCRIPT.parents[1]): path.read_bytes() for path in SCRIPT.parents[1].rglob("*") if path.is_file() and ".git" not in path.parts and "__pycache__" not in path.parts}
            self.assertEqual(code, 1)
            self.assertIn("handoff", output)
            self.assertEqual(before, after)

    def test_windows_launcher_and_conditional_lock_are_packaged(self) -> None:
        self.assertTrue((SCRIPT.parent / "dev-mvp-spec.cmd").is_file())
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("except ImportError", source)
        self.assertIn("import msvcrt", source)

    def test_cli_imports_when_fcntl_is_unavailable(self) -> None:
        real_import = builtins.__import__
        fake_msvcrt = types.SimpleNamespace(LK_LOCK=1, LK_UNLCK=2, locking=lambda *_: None)
        def windows_import(name: str, *args: object, **kwargs: object) -> object:
            if name == "fcntl":
                raise ImportError("simulated Windows")
            if name == "msvcrt":
                return fake_msvcrt
            return real_import(name, *args, **kwargs)
        loader = importlib.machinery.SourceFileLoader("dev_mvp_spec_windows_probe", str(SCRIPT))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[loader.name] = module
        builtins.__import__ = windows_import
        try:
            spec.loader.exec_module(module)
            self.assertIsNone(module.fcntl)
            self.assertIsNotNone(module.parse_args([]))
        finally:
            builtins.__import__ = real_import
            sys.modules.pop(loader.name, None)

    def test_review_loop_marker_reports_framework_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            agents = spec / "AGENTS.md"
            agents.write_text(agents.read_text(encoding="utf-8") + "\n<!-- dev-review-loop:rules:start schema=2 -->\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("framework-conflict", output)

    def test_session_only_mode_is_not_a_cli_flag(self) -> None:
        with self.assertRaises(SystemExit):
            MODULE.parse_args(["--run", "/tmp/example"])
        readme = (SCRIPT.parents[1] / "README.md").read_text(encoding="utf-8")
        self.assertIn("session-only", readme)

    def test_init_creates_and_registers_workspace_pair(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            self.assertIn(MODULE.SPEC_START, (spec / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertIn(MODULE.IMPL_START, (implementation / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertEqual(self.run_main("--check", str(spec))[0], 0)
            registry = json.loads(MODULE.registry_path().read_text(encoding="utf-8"))
            self.assertEqual(registry["projects"][0]["specification"], str(spec.resolve()))
            self.assertEqual(registry["projects"][0]["implementation"], str(implementation.resolve()))

    def test_init_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            before = {path.relative_to(spec): path.read_bytes() for path in spec.rglob("*") if path.is_file()}
            self.assertEqual(self.run_main("--init", str(spec))[0], 0)
            after = {path.relative_to(spec): path.read_bytes() for path in spec.rglob("*") if path.is_file()}
            self.assertEqual(before, after)

    def test_schema_one_requires_migration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec = Path(temporary) / "example-spec"
            spec.mkdir()
            (spec / "AGENTS.md").write_text("# Existing\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS000", output)
            self.assertEqual(self.run_main("--init", str(spec))[0], 1)

    def test_workspace_rejects_non_sibling_implementation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            nested = spec / "implementation"
            nested.mkdir()
            goal = spec / "GOAL.md"
            goal.write_text(goal.read_text(encoding="utf-8").replace("`../example`", "`implementation`"), encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS102", output)

    def test_status_reports_all_counts_without_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            before = (spec / "TODOs.md").read_bytes()
            code, output, _ = self.run_main("--status", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 0)
            self.assertIn("pending=1, active=0, paused=0, blocked=0, deferred=0, complete=0", output)
            self.assertIn("resolved=0, ignored=0", output)
            self.assertIn("REVIEW: clean=0, pending=1", output)
            self.assertIn("AUDIT: clean=0, pending=1", output)
            self.assertEqual(before, (spec / "TODOs.md").read_bytes())

    def test_pause_and_resume_selected_task(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "active")
            self.set_active_progress(spec)
            self.assertEqual(self.run_main("--pause", str(spec), "--task", "INIT-01")[0], 0)
            self.assertIn("| MVP | S0 | paused | none |", (spec / "PROGRESS.md").read_text(encoding="utf-8"))
            self.assertEqual(self.run_main("--resume", str(spec), "--task", "INIT-01")[0], 0)
            self.assertIn("| MVP | S0 | active | INIT-01 |", (spec / "PROGRESS.md").read_text(encoding="utf-8"))

    def test_invalid_blocked_resume_restores_both_authorities(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            task_path, progress_path = spec / "TODOs.md", spec / "PROGRESS.md"
            task_lines = task_path.read_text(encoding="utf-8").splitlines()
            task = MODULE.parse_table(task_path, MODULE.TASK_MARKER, MODULE.TASK_HEADER, [], "MVS200")[0]
            task_cells = task.cells.copy()
            task_cells[5], task_cells[6], task_cells[10:13] = "blocked", '["PRE-01"]', ["task", "missing prerequisite", "complete prerequisite"]
            task_lines[task.line - 1] = "| " + " | ".join(task_cells) + " |"
            prerequisite = task.cells.copy()
            prerequisite[0], prerequisite[1] = "PRE-01", "Prerequisite"
            prerequisite[5], prerequisite[6] = "pending", "[]"
            task_lines.insert(task.line, "| " + " | ".join(prerequisite) + " |")
            evidence = MODULE.parse_table(task_path, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")[0]
            evidence_cells = evidence.cells.copy()
            evidence_cells[0] = "PRE-01"
            task_lines.insert(evidence.line, "| " + " | ".join(evidence_cells) + " |")
            task_path.write_text("\n".join(task_lines) + "\n", encoding="utf-8")

            progress_lines = progress_path.read_text(encoding="utf-8").splitlines()
            delivery = MODULE.parse_table(progress_path, MODULE.DELIVERY_MARKER, MODULE.DELIVERY_HEADER, [], "MVS301")[0]
            delivery_cells = delivery.cells.copy()
            delivery_cells[1] = "blocked"
            delivery_cells[5] = "source=test; reason=missing prerequisite; evidence=test setup"
            progress_lines[delivery.line - 1] = "| " + " | ".join(delivery_cells) + " |"
            stage = MODULE.parse_table(progress_path, MODULE.STAGE_MARKER, MODULE.STAGE_HEADER, [], "MVS302")[0]
            stage_cells = stage.cells.copy()
            stage_cells[2:7] = ["blocked", "none", "task", "missing prerequisite", "complete prerequisite"]
            progress_lines[stage.line - 1] = "| " + " | ".join(stage_cells) + " |"
            progress_path.write_text("\n".join(progress_lines) + "\n", encoding="utf-8")

            before = task_path.read_bytes(), progress_path.read_bytes()
            code, _, _ = self.run_main("--resume", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertEqual(before, (task_path.read_bytes(), progress_path.read_bytes()))

    def test_check_rejects_source_in_spec_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            (spec / "app.ts").write_text("export {};\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS004", output)

    def test_check_rejects_second_task_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            path = spec / "TODOs.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n- [ ] Legacy task\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS249", output)

    def test_complete_task_requires_clean_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "complete")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS244", output)
            self.assertIn("MVS245", output)

    def test_archive_rejects_incomplete_task_without_writes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            before = (spec / "TODOs.md").read_bytes()
            code, _, error = self.run_main("--archive", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("complete task", error)
            self.assertEqual((spec / "TODOs.md").read_bytes(), before)
            self.assertFalse((spec / "archive" / "TODOs-INIT-01.md").exists())

    def test_archive_complete_task_preserves_global_check(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            (implementation / "src").mkdir()
            (implementation / "src" / "app.py").write_text("value = 1\n", encoding="utf-8")
            todo = spec / "TODOs.md"
            lines = todo.read_text(encoding="utf-8").splitlines()
            task = MODULE.parse_table(todo, MODULE.TASK_MARKER, MODULE.TASK_HEADER, [], "MVS200")[0]
            cells = task.cells.copy()
            cells[5], cells[8] = "complete", '["path:src"]'
            lines[task.line - 1] = "| " + " | ".join(cells) + " |"
            evidence = MODULE.parse_table(todo, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")[0]
            ev = evidence.cells.copy()
            ev[2:7] = ["clean", "clean", MODULE.digest_specs(implementation, ["path:src"]), "checks", "evidence"]
            lines[evidence.line - 1] = "| " + " | ".join(ev) + " |"
            todo.write_text("\n".join(lines) + "\n", encoding="utf-8")
            progress = spec / "PROGRESS.md"
            plines = progress.read_text(encoding="utf-8").splitlines()
            delivery = MODULE.parse_table(progress, MODULE.DELIVERY_MARKER, MODULE.DELIVERY_HEADER, [], "MVS301")[0]
            dc = delivery.cells.copy(); dc[1], dc[3], dc[4] = "complete", "acceptance passed", "delivery evidence"
            plines[delivery.line - 1] = "| " + " | ".join(dc) + " |"
            stage = MODULE.parse_table(progress, MODULE.STAGE_MARKER, MODULE.STAGE_HEADER, [], "MVS302")[0]
            sc = stage.cells.copy(); sc[2], sc[3], sc[7] = "complete", "none", "stage gate evidence"
            plines[stage.line - 1] = "| " + " | ".join(sc) + " |"
            progress.write_text("\n".join(plines) + "\n", encoding="utf-8")
            self.assertEqual(self.run_main("--check", str(spec))[0], 0)
            code, _, error = self.run_main("--archive", str(spec), "--task", "INIT-01")
            self.assertEqual((code, error), (0, ""))
            archive = spec / "archive" / "TODOs-INIT-01.md"
            self.assertTrue(archive.is_file())
            self.assertEqual(self.run_main("--check", str(spec))[0], 0)
            (implementation / "src" / "app.py").write_text("value = 2\n", encoding="utf-8")
            (spec / "PRD.md").write_text("# Updated requirements\n", encoding="utf-8")
            self.assertEqual(self.run_main("--check", str(spec))[0], 0)

    def test_archive_rejects_malformed_revision_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            (implementation / "src").mkdir()
            (implementation / "src" / "app.py").write_text("value = 1\n", encoding="utf-8")
            todo = spec / "TODOs.md"
            lines = todo.read_text(encoding="utf-8").splitlines()
            task = MODULE.parse_table(todo, MODULE.TASK_MARKER, MODULE.TASK_HEADER, [], "MVS200")[0]
            cells = task.cells.copy()
            cells[5], cells[8] = "complete", '["path:src"]'
            lines[task.line - 1] = "| " + " | ".join(cells) + " |"
            evidence = MODULE.parse_table(todo, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")[0]
            ev = evidence.cells.copy()
            ev[2:7] = ["clean", "clean", MODULE.digest_specs(implementation, ["path:src"]), "checks", "evidence"]
            lines[evidence.line - 1] = "| " + " | ".join(ev) + " |"
            todo.write_text("\n".join(lines) + "\n", encoding="utf-8")
            progress = spec / "PROGRESS.md"
            plines = progress.read_text(encoding="utf-8").splitlines()
            delivery = MODULE.parse_table(progress, MODULE.DELIVERY_MARKER, MODULE.DELIVERY_HEADER, [], "MVS301")[0]
            dc = delivery.cells.copy(); dc[1], dc[3], dc[4] = "complete", "acceptance passed", "delivery evidence"
            plines[delivery.line - 1] = "| " + " | ".join(dc) + " |"
            stage = MODULE.parse_table(progress, MODULE.STAGE_MARKER, MODULE.STAGE_HEADER, [], "MVS302")[0]
            sc = stage.cells.copy(); sc[2], sc[3], sc[7] = "complete", "none", "stage gate evidence"
            plines[stage.line - 1] = "| " + " | ".join(sc) + " |"
            progress.write_text("\n".join(plines) + "\n", encoding="utf-8")
            self.assertEqual(self.run_main("--archive", str(spec), "--task", "INIT-01")[0], 0)
            archive = spec / "archive" / "TODOs-INIT-01.md"
            archived_evidence = MODULE.parse_table(archive, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")[0]
            archive_lines = archive.read_text(encoding="utf-8").splitlines()
            archived_cells = archived_evidence.cells.copy(); archived_cells[4] = "sha256:bad"
            archive_lines[archived_evidence.line - 1] = "| " + " | ".join(archived_cells) + " |"
            archive.write_text("\n".join(archive_lines) + "\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS245", output)

    def test_complete_task_rejects_stale_scope_revision(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            revision = MODULE.digest_specs(implementation, ["path:."])
            self.set_task_state(spec, "complete")
            self.set_evidence(spec, "clean", "clean", revision)
            (implementation / "change.txt").write_text("changed\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS245", output)

    def test_clean_review_rejects_open_review_finding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_evidence(spec, "clean", "pending")
            path = spec / "TODOs.md"
            lines = path.read_text(encoding="utf-8").splitlines()
            marker_line = lines.index(MODULE.FINDING_MARKER)
            lines.insert(marker_line + 4, "| F001 | INIT-01 | review | pending | expected | actual | src | repro | none | none |")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("clean review with open review findings", output)

    def test_finding_source_is_an_enum(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            path = spec / "TODOs.md"
            lines = path.read_text(encoding="utf-8").splitlines()
            marker_line = lines.index(MODULE.FINDING_MARKER)
            lines.insert(marker_line + 4, "| F001 | INIT-01 | Review | pending | expected | actual | src | repro | none | none |")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS236", output)

    def test_task_diagnostic_requires_its_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            path = spec / "TODOs.md"
            lines = path.read_text(encoding="utf-8").splitlines()
            row = MODULE.parse_table(path, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")[0]
            del lines[row.line - 1]
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec), "--task", "INIT-01")
            self.assertEqual(code, 1)
            self.assertIn("MVS205", output)

    def test_active_task_requires_active_stage(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            self.set_task_state(spec, "active")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS319", output)

    def test_git_revision_must_match_current_scope(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            subprocess.run(["git", "init", str(implementation)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(implementation), "add", "AGENTS.md"], check=True)
            subprocess.run(["git", "-C", str(implementation), "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "baseline"], check=True, capture_output=True)
            commit = subprocess.run(["git", "-C", str(implementation), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            self.assertTrue(MODULE.valid_revision(implementation, f"git:{commit}", ["path:."]))
            (implementation / "change.txt").write_text("changed\n", encoding="utf-8")
            self.assertFalse(MODULE.valid_revision(implementation, f"git:{commit}", ["path:."]))

    def test_repeated_managed_block_refresh_keeps_distinct_backups(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            agents = spec / "AGENTS.md"
            original = agents.read_text(encoding="utf-8")
            agents.write_text(original.replace("# MVP Specification", "# MVP Specification v1"), encoding="utf-8")
            self.assertEqual(self.run_main("--init", str(spec))[0], 0)
            agents.write_text(agents.read_text(encoding="utf-8").replace("# MVP Specification", "# MVP Specification v2"), encoding="utf-8")
            self.assertEqual(self.run_main("--init", str(spec))[0], 0)
            self.assertEqual(len(list((spec / ".dev-mvp-spec/backups").glob("AGENTS.*.old.md"))), 2)

    def test_spec_workspace_rejects_implementation_assets(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            (spec / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS004", output)

    def test_ignored_finding_requires_structured_disposition(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            path = spec / "TODOs.md"
            text = path.read_text(encoding="utf-8")
            marker = MODULE.FINDING_MARKER
            insertion = text.index(marker)
            lines = text.splitlines()
            marker_line = lines.index(marker)
            lines.insert(marker_line + 4, "| F001 | INIT-01 | review | ignored | expected | actual | src | repro | none | x |")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            code, output, _ = self.run_main("--check", str(spec))
            self.assertEqual(code, 1)
            self.assertIn("MVS235", output)

    def test_task_diagnostic_ignores_unrelated_invalid_task(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, _ = self.create(Path(temporary))
            path = spec / "TODOs.md"
            lines = path.read_text(encoding="utf-8").splitlines()
            task_rows = MODULE.parse_table(path, MODULE.TASK_MARKER, MODULE.TASK_HEADER, [], "MVS200")
            extra = task_rows[0].cells.copy()
            extra[0], extra[1], extra[5] = "OTHER-01", "Other", "invalid"
            lines.insert(task_rows[-1].line, "| " + " | ".join(extra) + " |")
            evidence_rows = MODULE.parse_table(path, MODULE.EVIDENCE_MARKER, MODULE.EVIDENCE_HEADER, [], "MVS201")
            evidence = evidence_rows[0].cells.copy()
            evidence[0] = "OTHER-01"
            offset = 1
            lines.insert(evidence_rows[-1].line + offset, "| " + " | ".join(evidence) + " |")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.assertEqual(self.run_main("--check", str(spec), "--task", "INIT-01")[0], 0)
            self.assertEqual(self.run_main("--check", str(spec))[0], 1)

    def test_concurrent_init_preserves_every_registration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary)
            roots = [parent / f"project-{index}-spec" for index in range(20)]
            for root in roots: root.mkdir()
            environment = os.environ.copy()
            with ThreadPoolExecutor(max_workers=20) as executor:
                results = list(executor.map(lambda root: subprocess.run([sys.executable, str(SCRIPT), "--init", str(root)], env=environment, capture_output=True, text=True), roots))
            self.assertTrue(all(result.returncode == 0 for result in results))
            registry = json.loads(MODULE.registry_path().read_text(encoding="utf-8"))
            self.assertEqual({entry["specification"] for entry in registry["projects"]}, {str(root.resolve()) for root in roots})

    def test_list_projects_works_from_any_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            code, output, _ = self.run_main("--list-projects")
            self.assertEqual(code, 0)
            self.assertIn(str(spec.resolve()), output)
            self.assertIn(str(implementation.resolve()), output)
            self.assertIn("schema=4", output)

    def test_default_registry_is_independent_of_codex_profile(self) -> None:
        original_override = os.environ.pop("DEV_MVP_SPEC_STATE_DIR", None)
        original_state_home = os.environ.get("XDG_STATE_HOME")
        original_codex_home = os.environ.get("CODEX_HOME")
        try:
            with tempfile.TemporaryDirectory() as temporary:
                parent = Path(temporary)
                os.environ["XDG_STATE_HOME"] = str(parent / "state")
                os.environ["CODEX_HOME"] = str(parent / "profile-a")
                spec, implementation = self.create(parent)
                os.environ["CODEX_HOME"] = str(parent / "profile-b")
                code, output, _ = self.run_main("--list-projects")
                self.assertEqual(code, 0)
                self.assertIn(str(spec.resolve()), output)
                self.assertIn(str(implementation.resolve()), output)
        finally:
            if original_override is not None:
                os.environ["DEV_MVP_SPEC_STATE_DIR"] = original_override
            if original_state_home is None:
                os.environ.pop("XDG_STATE_HOME", None)
            else:
                os.environ["XDG_STATE_HOME"] = original_state_home
            if original_codex_home is None:
                os.environ.pop("CODEX_HOME", None)
            else:
                os.environ["CODEX_HOME"] = original_codex_home

    def test_implementation_path_rejected_on_non_applicable_modes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            spec, implementation = self.create(Path(temporary))
            with self.assertRaises(SystemExit) as ctx:
                MODULE.parse_args(["--status", str(spec), "--implementation-path", str(implementation)])
            self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
