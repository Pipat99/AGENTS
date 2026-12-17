#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic unit tests for workflow_hooks.py, workflow_ops.py, verify_workflow.py, and install.py.
Uses isolated temporary directories so real workspace files are never mutated.
"""

import io
import json
import re
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

RFC3339_UTC_US_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$")
BASIC_UTC_US_CK_RE = re.compile(r"^context_\d{8}T\d{12}Z_\d{4}\.json$")

SCRIPT_DIR = Path(__file__).resolve().parent
TEMPLATE_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(TEMPLATE_ROOT) not in sys.path:
    sys.path.insert(0, str(TEMPLATE_ROOT))

import install  # noqa: E402
import verify_workflow  # noqa: E402
import workflow_hooks  # noqa: E402
import workflow_ops  # noqa: E402


class TestWorkflowOps(unittest.TestCase):
    def test_log_turn_and_rolling_15_checkpoints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for idx in range(17):
                workflow_ops.run_log_turn(
                    title=f"Turn {idx}",
                    summary=f"Summary {idx}",
                    touched=[f"src/file_{idx}.py"],
                    repo_root=root,
                )
            history = list((root / ".agents" / "ck" / "history").glob("context_*.json"))
            self.assertEqual(len(history), workflow_ops.MAX_CHECKPOINTS)
            ck = json.loads((root / ".agents" / "ck" / "context.json").read_text(encoding="utf-8"))
            self.assertEqual(ck["active_objective"], "Turn 16")
            self.assertTrue((root / ".agents" / "ck" / "CONTEXT.md").is_file())
            self.assertTrue((root / "artifacts" / "Conversations" / "README.md").is_file())

    def test_save_checkpoint_burst_same_second_fifo_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for idx in range(20):
                workflow_ops.save_checkpoint(objective=f"Burst {idx}", repo_root=root)
            history = sorted((root / ".agents" / "ck" / "history").glob("context_*.json"))
            self.assertEqual(len(history), workflow_ops.MAX_CHECKPOINTS)
            for p in history:
                self.assertRegex(p.name, BASIC_UTC_US_CK_RE)
            objectives = [json.loads(p.read_text(encoding="utf-8"))["active_objective"] for p in history]
            self.assertEqual(objectives, [f"Burst {i}" for i in range(5, 20)])
            ck = json.loads((root / ".agents" / "ck" / "context.json").read_text(encoding="utf-8"))
            self.assertEqual(ck["active_objective"], "Burst 19")
            self.assertRegex(ck["saved_at"], RFC3339_UTC_US_RE)
            ctx_md = (root / ".agents" / "ck" / "CONTEXT.md").read_text(encoding="utf-8")
            self.assertIn("Burst 19", ctx_md)
            self.assertIn("Burst 5", ctx_md)
            self.assertNotIn("Burst 4", ctx_md)

    def test_check_placeholders_detects_and_clears(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("# {{PROJECT_NAME}}\n", encoding="utf-8")
            self.assertEqual(workflow_ops.run_check_placeholders(repo_root=root, fail_on_found=True), 1)
            (root / "AGENTS.md").write_text("# Clean Project\n", encoding="utf-8")
            self.assertEqual(workflow_ops.run_check_placeholders(repo_root=root, fail_on_found=True), 0)

    def test_handoff_generates_packet_and_clears_on_next_log_turn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = workflow_ops.run_handoff(
                objective="Continue API refactor",
                completed=["Unit 1 done"],
                next_steps=["Run integration tests"],
                repo_root=root,
            )
            self.assertTrue(Path(res["handoff_file"]).is_file())
            self.assertTrue((root / ".agents" / "ck" / "HANDOFF.md").is_file())
            ck = json.loads((root / ".agents" / "ck" / "context.json").read_text(encoding="utf-8"))
            self.assertEqual(ck["status"], "HANDOFF_READY")
            self.assertEqual(ck["active_handoff"], ".agents/ck/HANDOFF.md")

            workflow_ops.run_log_turn(title="Resumed", summary="Done", repo_root=root)
            ck2 = json.loads((root / ".agents" / "ck" / "context.json").read_text(encoding="utf-8"))
            self.assertNotIn("active_handoff", ck2)

    def test_inspect_tool_path_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tools_dir = root / "artifacts" / "tools"
            tools_dir.mkdir(parents=True, exist_ok=True)
            good_tool = tools_dir / "check_ok.py"
            good_tool.write_text("print('ok')\n", encoding="utf-8")

            bad_tool = root / "evil.py"
            bad_tool.write_text("print('no')\n", encoding="utf-8")

            self.assertEqual(workflow_ops.resolve_inspect_script("artifacts/tools/check_ok.py", root), good_tool.resolve())
            with self.assertRaises(ValueError):
                workflow_ops.resolve_inspect_script("evil.py", root)

            summary = workflow_ops.run_inspect(
                mode="tools-only",
                tools=["artifacts/tools/check_ok.py"],
                repo_root=root,
            )
            self.assertEqual(summary["overall_status"], "PASS")
            self.assertEqual(summary["exit_code"], 0)


class TestWorkflowHooks(unittest.TestCase):
    def test_pre_tool_blocks_git_branch_and_destructive_git(self) -> None:
        for cmd in (
            "git checkout -b feature/test",
            "git switch -c feat",
            "git branch new-branch",
            "git reset --hard HEAD~1",
            "git clean -fd",
            "git checkout -- .",
        ):
            res = workflow_hooks.handle_pre_tool(
                {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}}
            )
            self.assertEqual(res["decision"], "deny", f"Expected deny for: {cmd}")

        ok = workflow_hooks.handle_pre_tool(
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "git diff -U1"}}}
        )
        self.assertEqual(ok["decision"], "allow")

    def test_pre_tool_blocks_artifacts_deletion(self) -> None:
        for cmd in (
            "rm -rf artifacts/blueprints",
            "Remove-Item -Recurse artifacts/reviews",
            "del artifacts\\diffs\\old.diff",
            "python -c \"import shutil; shutil.rmtree('artifacts/blueprints')\"",
        ):
            res = workflow_hooks.handle_pre_tool(
                {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}}
            )
            self.assertEqual(res["decision"], "deny", f"Expected deny for: {cmd}")

    def test_pre_tool_allows_edit_without_backup(self) -> None:
        res = workflow_hooks.handle_pre_tool(
            {"toolCall": {"name": "edit_file", "args": {"Path": "src/app.py"}}}
        )
        self.assertEqual(res["decision"], "allow")

    def test_session_start_rehydration_and_stale_bug_reminder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workflow_ops.run_handoff(objective="Ship v2", repo_root=root)
            bugs_dir = root / "artifacts" / "bug-reports"
            bugs_dir.mkdir(parents=True, exist_ok=True)
            (bugs_dir / "README.md").write_text(
                "# Bug Reports\n"
                "| Date | Bug | Status |\n"
                "|---|---|---|\n"
                "| 2026-12-12 | [Timeout on login](./2026-12-12/bug.md) | 🔴 Open |\n"
                "| 2026-12-11 | [Fixed typo](./2026-12-11/fixed.md) | ✅ Resolved |\n",
                encoding="utf-8",
            )
            res = workflow_hooks.handle_session_start({}, repo_root=root, today=date(2026, 12, 17))
            msg = res["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("Ship v2", msg)
            self.assertIn("HANDOFF.md", msg)
            self.assertIn("Timeout on login", msg)
            self.assertNotIn("Fixed typo", msg)

    def test_stop_gate_respects_alert_and_continuation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(workflow_hooks.handle_stop({}, repo_root=root)["decision"], "stop")
            alert = root / ".agents" / "ck" / "last_alert.log"
            alert.parent.mkdir(parents=True, exist_ok=True)
            alert.write_text("alert\n", encoding="utf-8")
            self.assertEqual(workflow_hooks.handle_stop({}, repo_root=root)["decision"], "continue")
            self.assertEqual(
                workflow_hooks.handle_stop({"continuationActive": True}, repo_root=root)["decision"],
                "stop",
            )


class TestTemplateIntegrityAndInstaller(unittest.TestCase):
    def test_template_audit_clean_and_zero_placeholders(self) -> None:
        errors = verify_workflow.audit_workspace(TEMPLATE_ROOT)
        self.assertEqual(errors, [], f"Workflow audit errors: {errors}")
        self.assertEqual(
            workflow_ops.run_check_placeholders(repo_root=TEMPLATE_ROOT, fail_on_found=True),
            0,
        )

    def test_installer_from_zip_bytes(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            for item in ("AGENTS.md", "MANUAL_EN.md", "MANUAL_TH.md"):
                p = TEMPLATE_ROOT / item
                if p.is_file():
                    zf.write(p, f"AGENTS-main/{item}")
            for folder in (".agents", "artifacts"):
                base = TEMPLATE_ROOT / folder
                for file_path in base.rglob("*"):
                    if file_path.is_file() and "__pycache__" not in file_path.parts:
                        rel = file_path.relative_to(TEMPLATE_ROOT).as_posix()
                        zf.write(file_path, f"AGENTS-main/{rel}")

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "demo_project"
            rc = install.install_from_zip_bytes(buf.getvalue(), target_dir=target, skip_verify=False)
            self.assertEqual(rc, 0)
            self.assertTrue((target / "AGENTS.md").is_file())
            self.assertTrue((target / ".agents" / "hooks.json").is_file())
            self.assertIn(".agents/ck/last_alert.log", (target / ".gitignore").read_text(encoding="utf-8"))
            self.assertNotIn("backup/", (target / ".gitignore").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
