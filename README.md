# AGENTS — Streamlined Antigravity Agent Workflow with Auto-Swarm

> **Language / เลือกภาษา:** [English](#english) | [ภาษาไทย](#ภาษาไทย)  
> **Manuals / คู่มือ:** [MANUAL_EN.md](./MANUAL_EN.md) | [MANUAL_TH.md](./MANUAL_TH.md)

A **zero-placeholder, drop-in Antigravity Agent Workflow** adapted from [strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm](https://github.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm) (GPL-3.0).

---

## English

### Key Customizations in This Edition
- **Zero-Placeholder Auto-Detect:** Stack, directories, naming conventions, and `install`/`run`/`build`/`test`/`lint` commands are auto-detected from repository files (`package.json`, `pyproject.toml`, `Makefile`, etc.) — ready to use immediately after install.
- **No Language Picker Lock-In:** System docs (`AGENTS.md`, `.agents/`) and internal thinking stay in English to save tokens; chat replies and `artifacts/` naturally match whatever language the user uses.
- **Practical In-Code Comments:** Write concise in-code comments in **English** (Thai words/phrases allowed when contextually necessary) instead of banning comments in code.
- **Direct `git diff -U1` & No Backup Overhead:** Removed `backup/`, `rollback`, `prune`, and Pre-Action Backup hooks; inspect changes directly with `git diff -U1` while keeping `PreToolUse` protection against destructive Git commands and `artifacts/` deletion.
- **Full 4-Role Team & 3-Tier Auto-Swarm:** Keeps `@lead`, `@builder`, `@verifier` (read-only), and `@researcher` (read-only), clickable `/approve` & `/handoff` menus, Rolling 15 Checkpoints, 3–7 day unresolved bug reminders, Anti-Reward Hacking, and `N >= 3` Circuit Breaker.

### 1-Command Install (Into Any Project)
- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/Pipat99/AGENTS/main/install.py | python
  ```
- **macOS / Linux:**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/Pipat99/AGENTS/main/install.py | python3
  ```
- **Or ask Antigravity directly in your project folder:**
  ```text
  Install the Antigravity Agent Workflow into this project by running https://raw.githubusercontent.com/Pipat99/AGENTS/main/install.py (do not overwrite existing README.md, LICENSE, or .git), then run python .agents/scripts/workflow_ops.py inspect --mode full.
  ```

---

## ภาษาไทย

### จุดเด่นของเวอร์ชันนี้ (ปรับแต่งให้พร้อมใช้ทันที)
- **พร้อมใช้ทันที ไม่ต้องกรอก 30 Placeholders:** ระบบ Auto-detect ค่า Stack, โฟลเดอร์ (`src/`, `app/`, `lib/`), รูปแบบการตั้งชื่อ และคำสั่ง `install`/`run`/`build`/`test`/`lint` จากไฟล์โปรเจกต์อัตโนมัติ (`package.json`, `pyproject.toml`, `Makefile` ฯลฯ)
- **ตัดเมนูเลือกภาษาออก (ไม่ล็อกภาษา):** ไฟล์ระบบและการคิดภายในเป็นอังกฤษเพื่อประหยัด Token ส่วนแชตและ `artifacts/` ตอบตามภาษาที่ผู้ใช้พิมพ์คุยโดยอัตโนมัติ
- **คอมเมนต์ในโค้ดได้ตามปกติ:** เขียนคอมเมนต์ในโค้ดเป็น **ภาษาอังกฤษ** (แทรกคำไทยได้เมื่อจำเป็นเพื่อให้เข้ากับบริบท)
- **ตัดระบบ Backup ออกทั้งหมด & ใช้ `git diff -U1` ตรงๆ:** ไม่ต้องรัน backup ก่อนแก้ไฟล์ แต่ยังคง `PreToolUse` hook กันคำสั่ง Git อันตราย (`checkout -b`, `reset --hard`, `clean -f`, `checkout -- .`) และการลบไฟล์ใน `artifacts/`
- **คงความสามารถทีม AI 4 บทบาท & Auto-Swarm ครบ:** `@lead`, `@builder`, `@verifier` (อ่านอย่างเดียว), `@researcher` (อ่านอย่างเดียว), เมนูคลิก `/approve` และ `/handoff`, Rolling 15 Checkpoints, เตือนบั๊กค้าง 3–7 วัน, Anti-Reward Hacking และหยุดปรึกษาเมื่อพลาดครบ 3 รอบ

### ติดตั้งลงในโปรเจกต์อื่นในคำสั่งเดียว
- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/Pipat99/AGENTS/main/install.py | python
  ```
- **macOS / Linux:**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/Pipat99/AGENTS/main/install.py | python3
  ```
- **หรือสั่ง Antigravity ในโฟลเดอร์โปรเจกต์ของคุณโดยตรง:**
  ```text
  ช่วยติดตั้ง Antigravity Agent Workflow ลงในโฟลเดอร์โปรเจกต์นี้โดยรันตัวติดตั้งจาก https://raw.githubusercontent.com/Pipat99/AGENTS/main/install.py (ห้ามเขียนทับ README.md, LICENSE หรือ .git เดิมของฉัน) เมื่อเสร็จแล้วให้รัน python .agents/scripts/workflow_ops.py inspect --mode full
  ```

---

## License & Attribution
- Licensed under **GNU General Public License v3.0 (GPL-3.0)** — see [LICENSE](./LICENSE).
- Adapted from [strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm](https://github.com/strongerea-ops/Antigravity-Agent-Workflow-with-Auto-Swarm).
