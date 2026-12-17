#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Portable Agent Workflow — Unified Operations CLI
Pure Python 3.10+ Standard Library only.
Commands:
  inspect             Run unified workflow health gates (+ optional --tool scripts under artifacts/tools/)
  log-turn            Append daily conversation log, update README, rotate Rolling 15 Checkpoints
  handoff             Generate new-window handoff packet (.agents/ck/HANDOFF.md + artifacts/handoffs/)
  check-placeholders  Scan workflow templates for remaining {{PLACEHOLDER}} tokens
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
MAX_CHECKPOINTS = 15
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
ALLOWED_INSPECT_SCRIPT_ROOTS: Tuple[Tuple[str, ...], ...] = (
    ("artifacts", "tools"),
    (".agents", "scripts"),
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _format_rfc3339_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _format_basic_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


def _render_context_markdown(history_items: List[Dict[str, Any]], updated_at: str) -> str:
    lines = [
        "# Durable Context Checkpoints (Rolling 15 Snapshots)",
        "",
        f"- **Last Updated:** {updated_at}",
        f"- **Architecture:** Rolling FIFO Ring Buffer (max {MAX_CHECKPOINTS} checkpoints)",
        "- **Active Pointer:** `.agents/ck/context.json` (always reflects $t_0$)",
        "- **History:** `.agents/ck/history/` (O(1) context rollback)",
        "",
        "---",
        "",
        "## Recent Trajectory (Latest 15 Turns)",
        "",
        "| Checkpoint | Time (UTC) | Active Objective | Files | Status |",
        "|---|---|---|---|---|",
    ]
    for idx, item in enumerate(history_items):
        label = "**$t_0$ (Current)**" if idx == 0 else f"**$t_{{-{idx}}}$**"
        ts_raw = str(item.get("saved_at", ""))
        time_part = ts_raw.split("T", 1)[1] if "T" in ts_raw else ts_raw
        obj = str(item.get("active_objective", "-")).replace("|", "\\|")
        touched = item.get("touched_files") or []
        if touched:
            extra = f" (+{len(touched) - 1} more)" if len(touched) > 1 else ""
            files_col = f"`{touched[0]}`{extra}"
        else:
            files_col = "-"
        status = str(item.get("status", "-")).replace("|", "\\|")
        lines.append(f"| {label} | `{time_part}` | {obj} | {files_col} | {status} |")
    lines.append("")
    return "\n".join(lines)


def save_checkpoint(
    objective: str,
    status: str = "COMPLETED",
    touched_files: Optional[List[str]] = None,
    key_decisions: Optional[List[str]] = None,
    pending_next_steps: Optional[List[str]] = None,
    active_handoff: Optional[str] = None,
    repo_root: Optional[Path] = None,
) -> Path:
    """Saves a checkpoint snapshot using RFC 3339 UTC microsecond precision and Rolling 15 FIFO."""
    root = (repo_root or REPO_ROOT).resolve()
    ck_dir = root / ".agents" / "ck"
    history_dir = ck_dir / "history"
    history_dir.mkdir(parents=True, exist_ok=True)

    now = _utc_now()
    saved_at = _format_rfc3339_utc(now)
    stamp = _format_basic_utc(now)

    payload: Dict[str, Any] = {
        "schema_version": "1.2.0",
        "saved_at": saved_at,
        "project": root.name,
        "active_objective": objective,
        "status": status,
        "key_decisions": key_decisions or [],
        "touched_files": touched_files or [],
        "pending_next_steps": pending_next_steps or [],
    }
    if active_handoff:
        payload["active_handoff"] = active_handoff

    # Monotonic ISO 8601 UTC microsecond + 4-digit sequence prevents collisions and FIFO self-deletion.
    prefix = f"context_{stamp}_"
    same_tick = sorted(history_dir.glob(f"{prefix}*.json"))
    next_seq = 0
    if same_tick:
        tail = same_tick[-1].stem.rsplit("_", 1)[-1]
        if tail.isdigit():
            next_seq = int(tail) + 1
    history_file = history_dir / f"{prefix}{next_seq:04d}.json"

    history_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    all_history = sorted(history_dir.glob("context_*.json"))
    while len(all_history) > MAX_CHECKPOINTS:
        drop_idx = 1 if all_history[0] == history_file else 0
        all_history.pop(drop_idx).unlink(missing_ok=True)

    shutil.copy2(history_file, ck_dir / "context.json")

    recent_items: List[Dict[str, Any]] = []
    for path in reversed(all_history):
        try:
            recent_items.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue

    (ck_dir / "CONTEXT.md").write_text(
        _render_context_markdown(recent_items, saved_at), encoding="utf-8"
    )
    return history_file


def _insert_readme_bullet(readme_path: Path, bullet: str, default_heading: str = "# Conversations Vault") -> None:
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    if not readme_path.exists():
        readme_path.write_text(f"{default_heading}\n\n{bullet}\n", encoding="utf-8")
        return
    lines = readme_path.read_text(encoding="utf-8").splitlines()
    insert_idx = 0
    for idx, line in enumerate(lines):
        if line.lstrip().startswith("# "):
            insert_idx = idx + 1
            break
    new_lines = lines[:insert_idx] + ["", bullet]
    tail = lines[insert_idx:]
    if tail and tail[0].strip() != "":
        new_lines.append("")
    new_lines.extend(tail)
    readme_path.write_text("\n".join(new_lines).rstrip() + "\n", encoding="utf-8")


def run_log_turn(
    title: str,
    summary: str,
    objective: Optional[str] = None,
    status: str = "COMPLETED",
    touched: Optional[List[str]] = None,
    decisions: Optional[List[str]] = None,
    next_steps: Optional[List[str]] = None,
    test_status: Optional[str] = None,
    role: str = "[👑 @lead]",
    repo_root: Optional[Path] = None,
) -> Dict[str, str]:
    """Appends a turn record, updates Conversations/README.md, and saves a checkpoint."""
    root = (repo_root or REPO_ROOT).resolve()
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    ymd = now.strftime("%Y%m%d")

    conv_dir = root / "artifacts" / "Conversations" / date_str
    conv_dir.mkdir(parents=True, exist_ok=True)
    conv_file = conv_dir / f"{ymd}_conversations.md"

    touched_list = touched or []
    decisions_list = decisions or []
    next_list = next_steps or []
    effective_test_status = test_status or "No tests executed in this turn"

    entry_lines = [
        f"## Topic: {title}",
        f"- **Primary Intake:** `{role}`",
        f"- **Test Status:** {effective_test_status}",
    ]
    if touched_list:
        entry_lines.append("- **Touched Files:**")
        for item in touched_list:
            entry_lines.append(f"  - `{item}`")
    entry_lines.extend(["", "### Summary", summary])
    if decisions_list:
        entry_lines.extend(["", "### Key Decisions"])
        for dec in decisions_list:
            entry_lines.append(f"- {dec}")
    if next_list:
        entry_lines.extend(["", "### Next Steps"])
        for nxt in next_list:
            entry_lines.append(f"- {nxt}")

    entry_block = "\n".join(entry_lines) + "\n"
    if conv_file.exists():
        existing = conv_file.read_text(encoding="utf-8").rstrip()
        updated = f"{existing}\n\n---\n\n{entry_block}" if existing else entry_block
    else:
        updated = f"# Conversation Log ({date_str})\n\n{entry_block}"
    conv_file.write_text(updated, encoding="utf-8")

    readme_path = root / "artifacts" / "Conversations" / "README.md"
    bullet = f"- {date_str} — {role}: [{title}](./{date_str}/{ymd}_conversations.md) — {summary}"
    _insert_readme_bullet(readme_path, bullet)

    history_file = save_checkpoint(
        objective=objective or title,
        status=status,
        touched_files=touched_list,
        key_decisions=decisions_list,
        pending_next_steps=next_list,
        repo_root=root,
    )
    print(
        f"[LogTurn] Updated {conv_file.relative_to(root).as_posix()} "
        f"and {readme_path.relative_to(root).as_posix()}"
    )
    return {
        "conversation_file": str(conv_file),
        "readme_file": str(readme_path),
        "checkpoint_file": str(history_file),
    }


def run_handoff(
    objective: str,
    summary: Optional[str] = None,
    completed: Optional[List[str]] = None,
    settled: Optional[List[str]] = None,
    next_steps: Optional[List[str]] = None,
    blockers: Optional[List[str]] = None,
    touched: Optional[List[str]] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, str]:
    """Generates a new-window handoff packet (.agents/ck/HANDOFF.md + artifacts/handoffs/) and marks HANDOFF_READY."""
    root = (repo_root or REPO_ROOT).resolve()
    now = _utc_now()
    ts_iso = _format_rfc3339_utc(now)
    ts_basic = _format_basic_utc(now)
    date_str = now.strftime("%Y-%m-%d")

    handoff_dir = root / "artifacts" / "handoffs" / date_str
    handoff_dir.mkdir(parents=True, exist_ok=True)
    handoff_file = handoff_dir / f"{ts_basic}_handoff.md"
    seq = 1
    while handoff_file.exists():
        handoff_file = handoff_dir / f"{ts_basic}_{seq:02d}_handoff.md"
        seq += 1

    completed_list = completed or []
    settled_list = settled or []
    next_list = next_steps or ["Continue from the active objective after verifying disk state"]
    blockers_list = blockers or []
    touched_list = touched or []

    lines: List[str] = [
        "# Session Handoff Packet",
        "",
        f"- **Generated (UTC):** `{ts_iso}`",
        f"- **Project:** `{root.name}`",
        f"- **Active Objective:** {objective}",
        "- **Status:** `HANDOFF_READY` *(verify disk state before editing; handoff never equals `/approve`)*",
        "",
    ]
    if summary:
        lines.extend(["## Context Summary", summary, ""])
    lines.append("## Completed & Verified")
    lines.extend([f"- {item}" for item in completed_list] or ["- None recorded"])
    lines.extend(["", "## Key Touched Files"])
    lines.extend([f"- `{item}`" for item in touched_list] or ["- None recorded"])
    lines.extend(["", "## Session-Settled Decisions (`session-settled:`)"])
    lines.extend([f"- {item}" for item in settled_list] or ["- None recorded"])
    lines.extend(["", "## Pending Next Steps"])
    lines.extend([f"- {item}" for item in next_list])
    lines.extend(["", "## Open Risks, Blockers & Untested Scope"])
    lines.extend([f"- {item}" for item in blockers_list] or ["- None recorded"])
    lines.extend(
        [
            "",
            "## Ready-to-Paste New-Window Starter Prompt",
            "```text",
            "Resume from handoff: read `.agents/ck/HANDOFF.md`, `.agents/ck/context.json`, and the top 3 lines of `artifacts/Conversations/README.md`.",
            f"Active objective: {objective}",
            "Verify current files on disk before proposing edits (handoff status is not /approve).",
            "```",
            "",
        ]
    )
    content = "\n".join(lines)
    handoff_file.write_text(content, encoding="utf-8")

    active_pointer = root / ".agents" / "ck" / "HANDOFF.md"
    active_pointer.parent.mkdir(parents=True, exist_ok=True)
    active_pointer.write_text(content, encoding="utf-8")

    handoffs_readme = root / "artifacts" / "handoffs" / "README.md"
    rel_from_cat = handoff_file.relative_to(root / "artifacts" / "handoffs").as_posix()
    bullet = f"- {date_str} (`{ts_iso}`) — [{objective}](./{rel_from_cat})"
    _insert_readme_bullet(handoffs_readme, bullet, default_heading="# Session Handoffs Vault")

    root_art_readme = root / "artifacts" / "README.md"
    if root_art_readme.is_file():
        art_text = root_art_readme.read_text(encoding="utf-8")
        if "handoffs" not in art_text:
            art_text = art_text.rstrip() + "\n- [handoffs](./handoffs/README.md) — New-window session handoff packets (`/handoff`)\n"
            root_art_readme.write_text(art_text, encoding="utf-8")

    history_file = save_checkpoint(
        objective=objective,
        status="HANDOFF_READY",
        touched_files=touched_list,
        key_decisions=settled_list,
        pending_next_steps=next_list,
        active_handoff=".agents/ck/HANDOFF.md",
        repo_root=root,
    )
    rel_handoff = handoff_file.relative_to(root).as_posix()
    print(f"[Handoff] Created {rel_handoff} and updated .agents/ck/HANDOFF.md")
    return {
        "handoff_file": str(handoff_file),
        "active_handoff": str(active_pointer),
        "checkpoint_file": str(history_file),
    }


def _placeholder_target_files(root: Path) -> List[Path]:
    targets: List[Path] = []
    agents_md = root / "AGENTS.md"
    if agents_md.is_file():
        targets.append(agents_md)
    for folder, pattern in (
        (root / ".agents" / "rules", "*.md"),
        (root / ".agents" / "agents", "*.md"),
        (root / ".agents" / "skills", "*/SKILL.md"),
        (root / ".agents" / "workflows", "*"),
    ):
        if folder.is_dir():
            targets.extend(sorted(p for p in folder.glob(pattern) if p.is_file()))
    hooks_py = root / ".agents" / "scripts" / "workflow_hooks.py"
    if hooks_py.is_file():
        targets.append(hooks_py)
    for extra_file in (
        root / ".agents" / "ck" / "context.json",
        root / "artifacts" / "README.md",
    ):
        if extra_file.is_file():
            targets.append(extra_file)
    return targets


def scan_placeholders(repo_root: Optional[Path] = None) -> Dict[str, List[Tuple[str, int]]]:
    """Scans active workflow config, rule, agent, skill, hook, and workflow files for {{PLACEHOLDERS}}."""
    root = (repo_root or REPO_ROOT).resolve()
    targets = _placeholder_target_files(root)

    found: Dict[str, List[Tuple[str, int]]] = {}
    for path in targets:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for idx, line in enumerate(text.splitlines(), 1):
            for match in PLACEHOLDER_RE.finditer(line):
                token = match.group(0)
                if token in ("{{PLACEHOLDERS}}", "{{PLACEHOLDER}}"):
                    continue
                found.setdefault(token, []).append((rel, idx))
    return dict(sorted(found.items()))


def run_check_placeholders(repo_root: Optional[Path] = None, fail_on_found: bool = False) -> int:
    found = scan_placeholders(repo_root=repo_root)
    if not found:
        print("[Placeholders] All workflow placeholders have been filled (0 remaining).")
        return 0
    total_refs = sum(len(locs) for locs in found.values())
    print(f"[Placeholders] Found {len(found)} unique placeholder(s) ({total_refs} reference(s)):")
    for token, locs in found.items():
        sample = ", ".join(f"{rel}:{ln}" for rel, ln in locs[:4])
        extra = f" (+{len(locs) - 4} more)" if len(locs) > 4 else ""
        print(f"  - {token}: {sample}{extra}")
    return 1 if fail_on_found else 0


def resolve_inspect_script(raw_path: str, repo_root: Path) -> Path:
    """Resolves a --tool script strictly inside artifacts/tools/ or .agents/scripts/."""
    root = repo_root.resolve()
    candidate = Path(raw_path.strip())
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    try:
        rel = resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Script path outside repository root is blocked: {raw_path}") from exc
    parts_lower = tuple(p.lower() for p in rel.parts)
    in_allowed = any(
        len(parts_lower) > len(prefix) and parts_lower[: len(prefix)] == prefix
        for prefix in ALLOWED_INSPECT_SCRIPT_ROOTS
    )
    if not in_allowed:
        raise ValueError(
            f"Script must reside under artifacts/tools/ or .agents/scripts/: {rel.as_posix()}"
        )
    if resolved.suffix.lower() != ".py":
        raise ValueError(f"Only .py scripts are supported for --tool: {rel.as_posix()}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Tool script not found: {rel.as_posix()}")
    return resolved


def run_inspect(
    mode: str = "quick",
    tools: Optional[Sequence[str]] = None,
    timeout: int = 120,
    fail_fast: bool = False,
    json_output: bool = False,
    report: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Runs standardized workflow health gates and optional --tool scripts in one command."""
    root = (repo_root or REPO_ROOT).resolve()
    gates: List[Tuple[str, str, List[str]]] = []

    if mode in ("quick", "full"):
        verifier = root / ".agents" / "scripts" / "verify_workflow.py"
        if verifier.is_file():
            gates.append(("verify_workflow", "workflow", [sys.executable, str(verifier), "--root", str(root)]))
        scripts_dir = root / ".agents" / "scripts"
        if scripts_dir.is_dir() and list(scripts_dir.glob("test_*.py")):
            gates.append(
                (
                    "workflow_unittest",
                    "test",
                    [sys.executable, "-m", "unittest", "discover", "-s", ".agents/scripts", "-p", "test_*.py"],
                )
            )
    if mode == "full":
        ops_script = root / ".agents" / "scripts" / "workflow_ops.py"
        if ops_script.is_file():
            gates.append(
                (
                    "check_placeholders",
                    "setup",
                    [sys.executable, str(ops_script), "check-placeholders", "--fail-on-found", "--repo-root", str(root)],
                )
            )

    for raw_tool in tools or []:
        resolved_tool = resolve_inspect_script(raw_tool, root)
        rel_tool = resolved_tool.relative_to(root).as_posix()
        gates.append((f"tool:{rel_tool}", "tool", [sys.executable, str(resolved_tool)]))

    results: List[Dict[str, Any]] = []
    failed = 0
    for name, category, cmd in gates:
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            exit_code = proc.returncode
            combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            tail = "\n".join(line.rstrip() for line in combined.splitlines()[-12:])
            status = "PASS" if exit_code == 0 else "FAIL"
        except subprocess.TimeoutExpired:
            exit_code = 124
            tail = f"Timed out after {timeout}s"
            status = "FAIL"
        duration = round(time.monotonic() - t0, 3)
        results.append(
            {
                "name": name,
                "category": category,
                "status": status,
                "exit_code": exit_code,
                "duration_sec": duration,
                "tail_output": tail,
            }
        )
        if status != "PASS":
            failed += 1
            if fail_fast:
                break

    summary: Dict[str, Any] = {
        "timestamp": _format_rfc3339_utc(_utc_now()),
        "mode": mode,
        "overall_status": "PASS" if failed == 0 else "FAIL",
        "exit_code": 0 if failed == 0 else 1,
        "total_gates": len(results),
        "failed_gates": failed,
        "gates": results,
    }
    if report is not None:
        out_path = (report if report.is_absolute() else root / report).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if json_output:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(
            f"[Inspect {summary['overall_status']}] mode={mode} gates={len(results)} failed={failed}"
        )
        for item in results:
            print(
                f"  - [{item['status']}] {item['name']} (exit={item['exit_code']}, {item['duration_sec']}s)"
            )
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Portable Agent Workflow — Unified Ops CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ins = subparsers.add_parser(
        "inspect", help="Run unified workflow health gates (+ optional --tool scripts under artifacts/tools/)"
    )
    ins.add_argument(
        "--mode",
        choices=("quick", "full", "tools-only"),
        default="quick",
        help="Inspection depth profile (default: quick)",
    )
    ins.add_argument(
        "--tool",
        action="append",
        default=[],
        help="Reusable .py tool script under artifacts/tools/ or .agents/scripts/ (repeatable)",
    )
    ins.add_argument("--timeout", type=int, default=120, help="Per-gate timeout in seconds (default: 120)")
    ins.add_argument("--fail-fast", action="store_true", help="Stop immediately on first failing gate")
    ins.add_argument("--json", action="store_true", dest="json_output", help="Output JSON report to stdout")
    ins.add_argument("--report", default=None, help="Optional output path to save JSON report")
    ins.add_argument("--repo-root", default=None, help="Override repository root")

    lg = subparsers.add_parser("log-turn", help="Log turn to Conversations/ and rotate checkpoints")
    lg.add_argument("--title", required=True, help="Turn title")
    lg.add_argument("--summary", required=True, help="Turn summary")
    lg.add_argument("--objective", default=None, help="Checkpoint active objective")
    lg.add_argument("--status", default="COMPLETED", help="Checkpoint status")
    lg.add_argument("--touched", nargs="*", default=None, help="Touched file paths")
    lg.add_argument("--decisions", nargs="*", default=None, help="Key decisions")
    lg.add_argument("--next", nargs="*", default=None, dest="next_steps", help="Pending next steps")
    lg.add_argument("--test-status", default=None, help="Test status summary")
    lg.add_argument("--role", default="[👑 @lead]", help="Active role tag")
    lg.add_argument("--repo-root", default=None, help="Override repository root")

    cp = subparsers.add_parser("check-placeholders", help="List remaining {{PLACEHOLDERS}} in workflow files")
    cp.add_argument("--fail-on-found", action="store_true", help="Exit 1 if unfilled placeholders remain")
    cp.add_argument("--repo-root", default=None, help="Override repository root")

    ho = subparsers.add_parser("handoff", help="Generate new-window handoff packet (/handoff)")
    ho.add_argument("--objective", required=True, help="Active objective for the new chat window")
    ho.add_argument("--summary", default=None, help="Brief context summary")
    ho.add_argument("--completed", nargs="*", default=None, help="Completed and verified items")
    ho.add_argument("--settled", nargs="*", default=None, help="Session-settled decisions")
    ho.add_argument("--next", nargs="*", default=None, dest="next_steps", help="Pending next steps")
    ho.add_argument("--blockers", nargs="*", default=None, help="Open risks, blockers, or untested scope")
    ho.add_argument("--touched", nargs="*", default=None, help="Key touched relative file paths")
    ho.add_argument("--repo-root", default=None, help="Override repository root")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.repo_root) if getattr(args, "repo_root", None) else None
    if args.command == "inspect":
        result = run_inspect(
            mode=args.mode,
            tools=args.tool,
            timeout=args.timeout,
            fail_fast=args.fail_fast,
            json_output=args.json_output,
            report=Path(args.report) if args.report else None,
            repo_root=root,
        )
        return int(result["exit_code"])
    if args.command == "log-turn":
        run_log_turn(
            title=args.title,
            summary=args.summary,
            objective=args.objective,
            status=args.status,
            touched=args.touched,
            decisions=args.decisions,
            next_steps=args.next_steps,
            test_status=args.test_status,
            role=args.role,
            repo_root=root,
        )
        return 0
    if args.command == "check-placeholders":
        return run_check_placeholders(repo_root=root, fail_on_found=args.fail_on_found)
    if args.command == "handoff":
        run_handoff(
            objective=args.objective,
            summary=args.summary,
            completed=args.completed,
            settled=args.settled,
            next_steps=args.next_steps,
            blockers=args.blockers,
            touched=args.touched,
            repo_root=root,
        )
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
