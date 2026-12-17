# Antigravity Agent Workflow Manual (English)

> **Thai Edition:** [MANUAL_TH.md](./MANUAL_TH.md) | **Root Contract:** [AGENTS.md](./AGENTS.md) | **Rules Index:** [.agents/rules/rules.md](./.agents/rules/rules.md)

## 0. Install Into Another Project (Paste Into Antigravity Chat)
Open your project folder in Antigravity and paste this prompt:
```text
Install the Agent Workflow from https://github.com/Pipat99/AGENTS into this project using install.py (do not overwrite existing README.md, LICENSE, or .git).
```

## 1. Architecture Overview
| Layer | Files / Folders | Purpose |
|---|---|---|
| **1. Root Contract** | [AGENTS.md](./AGENTS.md) | Always-loaded rules ($\le 24\text{ KB}$): auto-detect defaults, 12 hard constraints, 4-role team, 2-pool model matrix, directives `0–12` |
| **2. Task-Based Rules** | [.agents/rules/rules.md](./.agents/rules/rules.md) | `coding-and-safety.md`, `commands-and-tools.md`, `agents-and-handoff.md` |
| **3. 4-Role Agent Team** | `.agents/agents/*.md` | `@lead` (orchestrator), `@builder` (implementer), `@verifier` (read-only QA/audit), `@researcher` (read-only explorer) |
| **4. 4 Modular Skills** | `.agents/skills/*/SKILL.md` | `plan-and-build`, `project-tasks`, `verify-and-debug`, `workflow-ops` (each $\le 300$ lines) |
| **5. Hooks & CLI** | [.agents/hooks.json](./.agents/hooks.json), `.agents/scripts/*.py` | Pure Python 3.10+ stdlib: startup rehydration, 3–7d bug reminders, destructive Git & `artifacts/` deletion guards, post-edit audit |
| **6. Memory & Fan-Out** | `.agents/ck/`, `artifacts/`, `.agents/workflows/` | Rolling 15 checkpoints, handoffs, blueprints, reviews, and `project_fanout.py` (`target_glob = "src/**/*"`) |

## 2. Deterministic Hooks vs. Prompt-Level Policies
- **Deterministic Runtime Hooks (`workflow_hooks.py`):**
  - `SessionStart`: Loads `.agents/ck/context.json` (+ `HANDOFF.md` when `HANDOFF_READY`) and reminds on unresolved `3–7` day bugs in `artifacts/bug-reports/README.md`.
  - `PreToolUse` (`run_command`): Blocks unauthorized Git branch creation (`checkout -b`, `switch -c`, `branch <name>`), destructive Git (`reset --hard`, `clean -f`, `checkout -- .`), and automatic deletion targeting `artifacts/`.
  - `PostToolUse`: Runs `verify_workflow.py` after workflow edits and writes/clears `.agents/ck/last_alert.log`.
  - `Stop` (`alert-stop-gate`): Disabled by default (`enabled: false`).
- **Prompt-Level Policies (`AGENTS.md` + Agents/Skills):**
  - 4-step `/approve` menu before code edits, direct `git diff -U1` reviews, English in-code comments (Thai allowed when contextually necessary), Reuse-First, Anti-Reward Hacking, and `N >= 3` Circuit Breaker escalation.

## 3. Common Commands
| Goal | Command | Behavior |
|---|---|---|
| Build/change safely end-to-end | `/vibe <goal>` | Plan -> click `/approve` -> implement -> test -> summarize with `git diff -U1` |
| Design a plan only | `/design <topic>` | Write blueprint and options under `artifacts/blueprints/` |
| Concise no-jargon answer | `/concept <question>` | 3–5 plain bullets (default chat mode) |
| Full technical details | `/more-detail` | Show exact files, line numbers, and full command output |
| Find real root cause | `/debug <issue>` | Systematic Causal-Chain RCA |
| Run tests / audit diff | `/test` or `/audit` | `@verifier` runs real checks and audits `git diff -U1` |
| Long chat -> new window | `/handoff` | Writes `.agents/ck/HANDOFF.md` + ready-to-paste starter prompt |
| Long chat -> stay in window | `/compact` | Type `/compact` in chat and press `Enter` |
| Full workflow health check | `python .agents/scripts/workflow_ops.py inspect --mode full` | Runs `verify_workflow`, unit tests, and placeholder check |

## 4. Optional Customization
- Add project-specific forbidden shell regexes to `FORBIDDEN_COMMAND_PATTERNS` in `.agents/scripts/workflow_hooks.py`.
- Add sprint tasks or domain rules in `.agents/skills/project-tasks/SKILL.md`.
- After editing workflow files, run `python .agents/scripts/workflow_ops.py inspect --mode full` to confirm `Exit 0`.
