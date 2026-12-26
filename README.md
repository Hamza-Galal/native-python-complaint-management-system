# Complaint Management System — Final Integrated Project

A complete, standalone **Native Python Complaint Management System**:
the latest backend plus a full desktop GUI built on top of it.

## Backend provenance (exact source)

- **Repository:** <https://github.com/Hamza-Galal/native-python-complaint-management-system>
- **Branch:** `feature/backend-final-version`
- **Commit:** `174e4647c1c43b5b54c551c219a7ff14b6c5022c` (`174e464`)
- The `src/` tree in this folder is a **verbatim copy** of that commit
  (verified file-by-file). No backend code was modified for this
  integration; the GUI adapts to the backend, never the other way round.

## Project structure

```
Complaint-Management-System-Final/
├── src/                         # Backend (upstream commit 174e464, verbatim)
│   ├── main.py                  #   entry point — http://localhost:8880
│   ├── app_container.py         #   dependency wiring
│   ├── handlers/                #   HTTP handlers per resource
│   ├── services/                #   business logic (workflow, SLA, ...)
│   ├── repositories/            #   in-memory repositories
│   ├── validators/              #   input + status-transition rules
│   ├── dtos/ mappers/ models/ events/ listeners/ routing/ servers/
│   └── tests/                   #   backend test suite (17 files)
├── gui/                         # Desktop GUI (CustomTkinter)
│   ├── main.py                  #   app entry point
│   ├── api_client.py  auth.py  config.py
│   ├── views/                   #   login, register, dashboards, complaints, details, users
│   ├── components/  theme.py
│   ├── requirements.txt
│   └── tests/                   #   GUI test suite (28 tests)
├── run.sh                       # One-command setup + launcher (Ubuntu/Linux)
├── Postman Collection/          # Upstream API collection
└── README.md                    # this file (see gui/README.md for GUI details)
```

## Prerequisites

Backend: **Python 3.10+ standard library only** — nothing to install.
GUI: CustomTkinter stack (installed into `.venv` automatically).

**Ubuntu/Debian (once):**

```bash
sudo apt update
sudo apt install python3 python3-tk python3-venv curl
```

**Windows:** install Python from <https://python.org> and tick
**"Add python.exe to PATH"**. (Tkinter ships with the Windows installer;
the GUI dependencies are installed by `run.bat`-equivalent steps below.)

## Quick start — ONE command (Linux)

```bash
cd Complaint-Management-System-Final
bash run.sh
```

`run.sh` checks prerequisites (and prints the apt fix instead of running
`sudo`), creates/reuses `.venv`, installs `gui/requirements.txt` inside
it, starts the backend with `.venv/bin/python` (waiting for a real
HTTP 200 on `/api/health`), then launches the GUI. A backend you started
yourself is reused and never stopped by the script.

## Manual start (Linux & Windows)

Backend (either OS, from the project root):

```bash
# Linux
python3 src/main.py
```
```bat
:: Windows CMD / PowerShell
python src\main.py
```

GUI (either OS, from the project root, after one-time dependency install):

```bash
# Linux
python3 -m venv .venv
.venv/bin/python -m pip install -r gui/requirements.txt
.venv/bin/python gui/main.py
```
```bat
:: Windows CMD / PowerShell
python -m venv .venv
.venv\Scripts\python -m pip install -r gui/requirements.txt
.venv\Scripts\python gui\main.py
```

Verify the backend: open <http://localhost:8880/api/health> →
`{"status": "UP", ...}` (or `curl http://localhost:8880/api/health`).

## Configuration

| Setting | Where | Default |
|---|---|---|
| Backend host/port | `src/main.py` (`host="localhost", port=8880`) | `http://localhost:8880` |
| GUI backend URL | `gui/config.py` → `BASE_URL` | `http://localhost:8880` |
| Admin password | env var `CMS_ADMIN_PASSWORD` (≥8 chars) | `Admin@12345` (dev only) |

Set a custom admin password before starting the backend:

```bash
# Linux
CMS_ADMIN_PASSWORD=YourStrongPassword123 python3 src/main.py
```
```bat
:: Windows CMD
set CMS_ADMIN_PASSWORD=YourStrongPassword123
python src\main.py
```
```powershell
# Windows PowerShell
$env:CMS_ADMIN_PASSWORD = "YourStrongPassword123"
python src\main.py
```

**Default admin:** `admin@cms.local` / `Admin@12345` (local development only).

## Implemented features (GUI ↔ real backend APIs)

**Admin** — dashboard with live summary/by-priority/agent-performance
reports; customer & agent management (create/list/activate/deactivate
where the backend supports it); complaint table with search, status
filter, sorting, pagination; assign/unassign; priority changes; overdue
complaints view; SLA display; internal notes; resolve/reopen/close;
feedback visibility via reports; audit logs backend-side.

**Agent** — assigned complaints only; details with status history and
comment timeline; status updates (with mandatory reason where the
backend requires it); WAITING_FOR_CUSTOMER handling; public comments
and internal notes (both backend-authorized for the assigned agent);
SLA/deadline/overdue indicators; resolve assigned complaints.

**Customer** — register/login; submit complaints (title, description,
category); own complaints only with search/filter/sort/pagination;
complaint details with status + (status-change) history; public
comments and replies (replying while WAITING_FOR_CUSTOMER resumes work,
per backend rule); feedback (rating + comment) on RESOLVED/CLOSED
complaints.

All permissions, transitions, SLA deadlines (LOW 72h / MEDIUM 48h /
HIGH 24h / URGENT 4h from creation), required reasons, and comment
rules are enforced **by the backend**; the GUI surfaces its errors
verbatim and never fabricates success.

## Tests

Backend must be running for the integration tests.

```bash
# Backend suite — 17 files (run from project root):
for f in src/tests/test_*.py src/tests/integration/test_*.py; do
  PYTHONPATH=src python3 "$f"
done

# GUI suite — 28 tests (once per environment: install pytest in .venv):
.venv/bin/python -m pip install pytest
xvfb-run -a .venv/bin/python -m pytest gui/tests -q   # headless
.venv/bin/python -m pytest gui/tests -q               # on a desktop
```

## Known limitations

- **In-memory backend:** users, tokens and complaints reset when the
  backend restarts (upstream design, unchanged).
- **Fixed port 8880** in `src/main.py` (upstream), matched by
  `gui/config.py`.
- **Escalations are backend-internal** (auto-escalation on SLA breach /
  late first response); there is no escalations HTTP endpoint — the GUI
  surfaces SLA deadline/overdue/responded state from `/sla`.
- **Dark theme only** (mandated palette); light theme is not included.
- **English-only interface (LTR)** — Arabic/i18n support has been
  removed (see `gui/README.md` §14). The window opens maximized
  (F11 toggles fullscreen; Escape exits) with a 900x620 minimum size.
- `run.sh` targets Ubuntu/Linux; on Windows use the manual commands above.
