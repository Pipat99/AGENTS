#!/usr/bin/env python3
from __future__ import annotations

import argparse
import io
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Iterable, List, Optional

REPO_ZIP_URL = "https://github.com/Pipat99/AGENTS/archive/refs/heads/main.zip"
WORKFLOW_ITEMS = ("AGENTS.md", ".agents", "artifacts", "MANUAL_EN.md", "MANUAL_TH.md")
PROTECTED_EXISTING = ("AGENTS.md", ".agents")
GITIGNORE_ENTRIES = (".agents/ck/last_alert.log", ".env")


def _safe_extract_zip(zf: zipfile.ZipFile, dest_dir: Path) -> None:
    dest_resolved = dest_dir.resolve()
    for member in zf.infolist():
        target = (dest_dir / member.filename).resolve()
        if dest_resolved != target and dest_resolved not in target.parents:
            raise ValueError(f"Unsafe zip member path: {member.filename}")
    zf.extractall(dest_dir)


def _find_extracted_root(extract_dir: Path) -> Path:
    if (extract_dir / "AGENTS.md").is_file():
        return extract_dir
    for child in sorted(extract_dir.iterdir()):
        if child.is_dir() and (child / "AGENTS.md").is_file():
            return child
    raise RuntimeError("Downloaded archive does not contain AGENTS.md.")


def update_gitignore(target_dir: Path, entries: Iterable[str] = GITIGNORE_ENTRIES) -> List[str]:
    gitignore = target_dir / ".gitignore"
    existing_text = gitignore.read_text(encoding="utf-8") if gitignore.is_file() else ""
    existing_lines = {line.strip() for line in existing_text.splitlines()}
    added = [entry for entry in entries if entry not in existing_lines]
    if not added:
        return []
    prefix = ""
    if existing_text and not existing_text.endswith("\n"):
        prefix = "\n"
    addition = prefix + "\n".join(added) + "\n"
    gitignore.write_text(existing_text + addition, encoding="utf-8")
    return added


def adjust_hooks_python(target_dir: Path, force_python3: Optional[bool] = None) -> bool:
    hooks_file = target_dir / ".agents" / "hooks.json"
    if not hooks_file.is_file():
        return False
    need_python3 = (
        force_python3
        if force_python3 is not None
        else (os.name != "nt" and shutil.which("python") is None and shutil.which("python3") is not None)
    )
    if not need_python3:
        return False
    raw = hooks_file.read_text(encoding="utf-8")
    updated = raw.replace('"python scripts/', '"python3 scripts/')
    if updated == raw:
        return False
    hooks_file.write_text(updated, encoding="utf-8")
    return True


def install_from_zip_bytes(
    zip_bytes: bytes,
    target_dir: Path,
    force: bool = False,
    skip_verify: bool = False,
) -> int:
    target_dir = target_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    conflicts = [name for name in PROTECTED_EXISTING if (target_dir / name).exists()]
    if conflicts and not force:
        joined = ", ".join(conflicts)
        print(
            f"[Install Aborted] Existing workflow files detected ({joined}) in {target_dir}. "
            "Re-run with --force to overwrite."
        )
        return 1

    with tempfile.TemporaryDirectory() as tmp:
        extract_dir = Path(tmp)
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            _safe_extract_zip(zf, extract_dir)
        source_root = _find_extracted_root(extract_dir)

        copied: List[str] = []
        for item in WORKFLOW_ITEMS:
            src = source_root / item
            dst = target_dir / item
            if not src.exists():
                continue
            if dst.exists():
                if dst.is_dir():
                    shutil.rmtree(dst)
                else:
                    dst.unlink()
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
            copied.append(item)

    added_ignores = update_gitignore(target_dir)
    patched_hooks = adjust_hooks_python(target_dir)

    print(f"[Install OK] Installed into {target_dir}: {', '.join(copied)}")
    if added_ignores:
        print(f"[Gitignore] Added entries: {', '.join(added_ignores)}")
    if patched_hooks:
        print("[Hooks] Adjusted .agents/hooks.json to use python3.")

    if not skip_verify:
        verifier = target_dir / ".agents" / "scripts" / "verify_workflow.py"
        if verifier.is_file():
            proc = subprocess.run([sys.executable, str(verifier)], cwd=str(target_dir), check=False)
            if proc.returncode != 0:
                print(f"[Verify FAIL] verify_workflow.py exited with code {proc.returncode}")
                return proc.returncode

    print("[Next Step] Open this folder in Antigravity and start with /vibe <your goal>.")
    return 0


def download_zip(url: str = REPO_ZIP_URL, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Antigravity-Workflow-Installer/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install Antigravity Agent Workflow directly into a project folder."
    )
    parser.add_argument("--target", default=".", help="Target project folder (default: current directory)")
    parser.add_argument("--url", default=REPO_ZIP_URL, help="Archive ZIP URL")
    parser.add_argument("--force", action="store_true", help="Overwrite existing AGENTS.md or .agents/")
    parser.add_argument("--skip-verify", action="store_true", help="Skip post-install verify_workflow.py check")
    args = parser.parse_args(argv)

    zip_bytes = download_zip(args.url)
    return install_from_zip_bytes(
        zip_bytes,
        target_dir=Path(args.target),
        force=args.force,
        skip_verify=args.skip_verify,
    )


if __name__ == "__main__":
    raise SystemExit(main())
