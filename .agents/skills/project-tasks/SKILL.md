---
name: project-tasks
description: "Project-specific objectives, active task backlog, acceptance criteria, and domain constraints. Activate before planning, implementing, or verifying project tasks."
---

# Skill: project-tasks

> **Auto-Detect Ready:** Stack, directories, and commands are auto-detected from repository files by default. Add project-specific tasks or domain rules below as your roadmap evolves.

## 1. Project Mission & Objectives
- **Project Name:** Auto-detect from repository root / `README.md`
- **Primary Objective:** Auto-detect from repository `README.md` and docs
- **Technology Stack:** Auto-detect from project files (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Makefile`, etc.)
- **Primary Directories:** Auto-detect from repository structure (e.g., `src/`, `app/`, `lib/`, `tests/`)

## 2. Active Project Task Catalog
Add, reorder, or remove tasks here as your roadmap evolves:

*(No fixed template tasks yet — add active sprint tasks with Objective, Target Scope, and Acceptance Criteria when needed.)*

## 3. Domain Constraints & Never Cut List
- **Domain Constraints (Hard Don'ts):** Follow all constraints documented in the repository (`README.md`, ADRs, and security policies).
- **High-Blast-Radius Modules:** Core business logic, authentication/authorization, database migrations, payment/billing flows, and shared contracts.
- **Never Cut List:** Trust-Boundary Validation, Data-Integrity Error Handling, Security Controls, and Automated Tests.

## 4. Authoritative Verification Commands
- **Install / Setup:** Auto-detect from project files (`package.json`, `pyproject.toml`, `Makefile`, etc.)
- **Run / Dev:** Auto-detect from project files (`package.json`, `pyproject.toml`, `Makefile`, etc.)
- **Build:** Auto-detect from project files (`package.json`, `pyproject.toml`, `Makefile`, etc.)
- **Test:** Auto-detect from project files (`package.json`, `pyproject.toml`, `Makefile`, etc.)
- **Lint / Typecheck:** Auto-detect from project files (`package.json`, `pyproject.toml`, `Makefile`, etc.)

## 5. Task Readiness Checklist
Before requesting `/approve` on any task above:
1. Map the task to concrete files, callers, and data/config contracts (`Static-confirmed`).
2. Confirm zero Conflict/Redundancy with existing modules or rules.
3. Define measurable acceptance criteria and rollback steps (`U1, U2...`).
