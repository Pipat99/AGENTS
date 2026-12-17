# Coding, Blast Radius & Safety Rules

> **Scope:** Read before modifying core source paths (`src/`, `app/`, `lib/`), high-blast-radius modules, or shared contracts. Core constraints live in [AGENTS.md](../../AGENTS.md) and [rules.md](./rules.md).

## 1. Blast-Radius Governance
- **High-Blast-Radius Modules:** Core business logic, authentication/authorization, database migrations, payment/billing flows, and shared schemas/contracts.
  - *Mandate:* Require explicit impact tracing (`Caller -> Changed Code -> Consumer/Side Effects`), full regression tests, and `/approve` before any modification.
- **Protected Workflow & Source Paths:** `AGENTS.md`, `.agents/`, and primary source paths (`src/`, `app/`, `lib/`).
  - *Mandate:* Workflow files are audited on `PostToolUse` via `.agents/hooks.json` (`verify_workflow.py`).

## 2. Extended Guardrails & Code Hygiene
- **Project-Specific Domain Rules:** Auto-detect and obey constraints documented in the repository (`README.md`, ADRs, and [project-tasks](../skills/project-tasks/SKILL.md)).
- **Never Cut List & Anti-Reward Hacking:** Trust-Boundary Validation, Data-Integrity Error Handling, Security Controls, and Automated Tests — **reward hacking is strictly prohibited**: never bypass issues, weaken validations/guards, or remove failing conditions/tests just to force a "completion".
- **Reuse-First, Consolidate-Before-Create & Redundant Code Alert:** Do not add new code or functions unless strictly necessary. When a task involves functionality that already exists, adapt the existing code for reuse or consolidate it into a shared, reusable function (updating 100% of callers). Whenever redundant or unnecessary code is detected, notify the user and recommend its removal.
- **In-Code Comment Language (`AGENTS.md` §6.12):** Write all in-code comments in **English** only (Thai words or phrases are allowed only when necessary to fit domain context). Keep comments concise and focused on *why* (invariants, business rules, non-obvious trade-offs), avoiding redundant comments that merely restate obvious code.
- **Shared Contract Rule:** Before renaming or changing any shared function, API schema, CLI flag, skill, or agent name, grep 100% of references across source, tests, configs, `AGENTS.md`, `.agents/`, and `hooks.json`.
- **Environment & VCS Hygiene:** Never commit `node_modules/`, `dist/`, `build/`, `__pycache__/`, `.pytest_cache/`, `.venv/`, secrets (`.env`), or `.log` files. `file:///` links are permitted only in IDE chat responses, never in committed files. On Windows terminals handling UTF-8 / non-ASCII logs, set `PYTHONIOENCODING=utf-8` (or `chcp 65001`).

## 3. Diff Review & Safe Working Tree Semantics
- Inspect working tree state with `git status --short` before editing, and review changes directly with `git diff -U1`.
- Never run destructive Git commands (`git reset --hard`, `git clean -f`, `git checkout -- .`) over uncommitted user work (blocked at runtime by `PreToolUse` hook).
- **Never auto-delete any file under `artifacts/`** (guarded at runtime by `PreToolUse` hook; if an artifact conflicts with current rules/operations, notify the user with recommendations).
