# คู่มือการใช้งาน Antigravity Agent Workflow (ฉบับภาษาไทย)

> **คู่มือฉบับภาษาอังกฤษ:** [MANUAL_EN.md](./MANUAL_EN.md) | **กฎหลัก:** [AGENTS.md](./AGENTS.md) | **สารบัญกฎ:** [.agents/rules/rules.md](./.agents/rules/rules.md)

## 0. วิธีติดตั้งลงในโปรเจกต์อื่น (คัดลอกไปวางในแชต Antigravity)
เปิดโฟลเดอร์โปรเจกต์ใน Antigravity แล้ววางข้อความนี้ในแชตได้เลย:
```text
ช่วยติดตั้ง Agent Workflow จาก https://github.com/Pipat99/AGENTS ลงในโปรเจกต์นี้ด้วย install.py (ห้ามเขียนทับ README.md, LICENSE หรือ .git เดิม)
```

## 1. โครงสร้างระบบ
| ชั้นระบบ | ไฟล์ / โฟลเดอร์ | หน้าที่ |
|---|---|---|
| **1. กฎหลัก** | [AGENTS.md](./AGENTS.md) | กติกาหลัก ($\le 24\text{ KB}$): Auto-Detect โปรเจกต์, ข้อห้าม 12 ข้อ, ทีม AI 4 ตำแหน่ง, Model Matrix 2 พูล และ Directives `0–12` |
| **2. กฎแยกตามงาน** | [.agents/rules/rules.md](./.agents/rules/rules.md) | `coding-and-safety.md`, `commands-and-tools.md`, `agents-and-handoff.md` |
| **3. ทีม AI 4 บทบาท** | `.agents/agents/*.md` | `@lead` (วางแผน/คุมงาน), `@builder` (แก้โค้ด), `@verifier` (ตรวจ/เทสต์แบบอ่านอย่างเดียว), `@researcher` (ค้นหาแบบอ่านอย่างเดียว) |
| **4. สกิล 4 ชุด** | `.agents/skills/*/SKILL.md` | `plan-and-build`, `project-tasks`, `verify-and-debug`, `workflow-ops` (ทุกไฟล์ $\le 300$ บรรทัด) |
| **5. Hooks & CLI** | [.agents/hooks.json](./.agents/hooks.json), `.agents/scripts/*.py` | Pure Python 3.10+ stdlib: โหลดความจำตอนเริ่มแชต, เตือนบั๊กค้าง 3–7 วัน, บล็อก Git อันตรายและการลบ `artifacts/`, ตรวจสุขภาพอัตโนมัติ |
| **6. คลังงาน & Fan-Out** | `.agents/ck/`, `artifacts/`, `.agents/workflows/` | Rolling 15 Checkpoints, Handoff, Blueprints, Reviews และ `project_fanout.py` (`target_glob = "src/**/*"`) |

## 2. สิ่งที่ระบบบังคับอัตโนมัติ เทียบกับ กฎระดับ Prompt
- **บังคับจริงด้วย Python Hook (`workflow_hooks.py`):**
  - `SessionStart`: โหลด `.agents/ck/context.json` (+ `HANDOFF.md` ถ้าพร้อม) และเตือนบั๊กที่ยังไม่แก้ใน `artifacts/bug-reports/README.md` อายุ 3–7 วัน
  - `PreToolUse` (`run_command`): บล็อกสร้าง Git branch พลการ (`checkout -b`, `switch -c`, `branch <name>`), บล็อก `git reset --hard` / `git clean -f` / `git checkout -- .`, บล็อกการลบไฟล์ใน `artifacts/`
  - `PostToolUse`: รัน `verify_workflow.py` หลังแก้ไฟล์เวิร์กโฟลว์ และจด/เคลียร์ `.agents/ck/last_alert.log`
  - `Stop` (`alert-stop-gate`): ปิดไว้เป็นค่าเริ่มต้น (`enabled: false`)
- **กำกับระดับ Prompt (`AGENTS.md` + Agents/Skills):**
  - เมนูคลิก `/approve` 4 ขั้นตอนก่อนแก้โค้ด, การใช้ `git diff -U1` ตรวจงาน, คอมเมนต์ในโค้ดเป็นภาษาอังกฤษ (ใช้คำไทยแทรกได้เมื่อจำเป็นให้เข้ากับบริบท), Reuse-First, Anti-Reward Hacking, หยุดปรึกษาเมื่อพลาด 3 รอบ ($N \ge 3$)

## 3. ตารางคำสั่งที่ใช้บ่อย
| เป้าหมาย | คำสั่ง | ผลลัพธ์ |
|---|---|---|
| สร้าง/แก้ฟีเจอร์ครบวงจร | `/vibe <เป้าหมาย>` | วางแผน → คลิก `/approve` → ลงมือแก้ → ทดสอบ → สรุปพร้อม `git diff -U1` |
| ออกแบบแผนก่อน (ยังไม่แก้ไฟล์) | `/design <หัวข้อ>` | เขียนพิมพ์เขียวพร้อมทางเลือกใน `artifacts/blueprints/` |
| อธิบายแบบสั้นๆ เข้าใจง่าย | `/concept <คำถาม>` | ตอบเฉพาะหลักการ 3–5 ข้อ (ค่าเริ่มต้นของแชต) |
| ดูรายละเอียดเชิงลึก | `/more-detail` | แสดงไฟล์ บรรทัด และผลคำสั่งละเอียด |
| หาต้นตอบั๊กจริง | `/debug <อาการ>` | ไล่สมมติฐานและ Causal Chain แทนการเดาสุ่ม |
| ทดสอบจริง / ตรวจ Diff | `/test` หรือ `/audit` | ให้ `@verifier` รันเทสต์และตรวจ `git diff -U1` |
| แชตเริ่มยาว (ย้ายหน้าต่างใหม่) | `/handoff` | สร้าง `.agents/ck/HANDOFF.md` + Starter Prompt |
| แชตเริ่มยาว (อยู่หน้าต่างเดิม) | `/compact` | พิมพ์ `/compact` ในแชตแล้วกด `Enter` |
| ตรวจสุขภาพระบบทั้งหมด | `python .agents/scripts/workflow_ops.py inspect --mode full` | รัน `verify_workflow`, unit tests และ placeholder check |

## 4. การปรับแต่งเพิ่มเติม (ไม่บังคับ)
- หากต้องการเพิ่มคำสั่งต้องห้ามเฉพาะโปรเจกต์ ให้เพิ่ม tuple `(regex, reason)` ใน `FORBIDDEN_COMMAND_PATTERNS` ที่ `.agents/scripts/workflow_hooks.py`
- หากต้องการเพิ่มกฎเฉพาะโปรเจกต์หรือ Task Backlog ให้เขียนลงใน `.agents/skills/project-tasks/SKILL.md`
- หลังปรับแต่งไฟล์เวิร์กโฟลว์ ให้รัน `python .agents/scripts/workflow_ops.py inspect --mode full` เพื่อยืนยันว่าทุกอย่างผ่าน `Exit 0`
