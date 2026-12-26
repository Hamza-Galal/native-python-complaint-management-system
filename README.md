# Complaint Management System

A desktop complaint management application: a native Python REST backend and a CustomTkinter GUI that talks to it over HTTP.

## Features

| Role | What they can do |
|---|---|
| **Customer** | Register and log in, submit complaints, follow status and history, comment, send feedback on resolved or closed complaints |
| **Agent** | View assigned complaints, update status and priority, add public comments and internal notes, resolve complaints |
| **Admin** | View reports, manage customers and agents, assign complaints, change priority, track overdue complaints, close and reopen |

SLA deadlines from creation: **URGENT** 4h, **HIGH** 24h, **MEDIUM** 48h, **LOW** 72h.
All permissions and workflow rules are enforced by the backend.

## Requirements

- Python 3.10+
- Backend: standard library only
- GUI: `customtkinter`, `requests`, `pillow` (see `gui/requirements.txt`)
- Linux only: `sudo apt install python3-tk python3-venv curl`

## Quick start

From the project root:

```bash
python run.py        # Windows
python3 run.py       # Linux
```

This creates `.venv`, installs the GUI packages if missing (needs internet the first time), starts the backend and opens the GUI. Closing the window stops the backend if the script started it.

On Linux you can also use `bash run.sh`.

### Default admin (local development only)

- Email: `admin@cms.local`
- Password: `Admin@12345`

To change the password, set `CMS_ADMIN_PASSWORD` (at least 8 characters) before starting:

```powershell
# Windows PowerShell
$env:CMS_ADMIN_PASSWORD = "YourStrongPassword123"
python run.py
```

```bash
# Linux
CMS_ADMIN_PASSWORD=YourStrongPassword123 python3 run.py
```

## Manual start

Create the environment once:

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r gui/requirements.txt     # Windows
.venv/bin/python -m pip install -r gui/requirements.txt         # Linux
```

Then use two terminals (on Linux, use `.venv/bin/python`):

```bash
.venv\Scripts\python src/main.py     # terminal 1: backend
.venv\Scripts\python gui/main.py     # terminal 2: GUI
```

Health check: <http://localhost:8880/api/health>

## Project structure

```
├── src/                  Backend
│   ├── main.py           Entry point and route registration
│   ├── app_container.py  Dependency wiring
│   ├── routing/ servers/ HTTP layer
│   ├── handlers/         Request handlers
│   ├── services/         Business logic
│   ├── repositories/     In-memory storage
│   ├── models/ dtos/ mappers/ validators/
│   ├── events/ listeners/ exceptions/
│   └── tests/            Backend tests
├── gui/                  Desktop client
│   ├── main.py           Entry point
│   ├── api_client.py     HTTP client
│   ├── auth.py           Session handling
│   ├── config.py         Backend URL and timeout
│   ├── views/ components/ assets/
│   └── tests/            GUI tests
├── Postman Collection/   API collection
├── run.py                Cross-platform launcher
└── run.sh                Linux launcher
```

## Main API endpoints

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/register`, `login`, `logout`; `GET /api/auth/me` |
| Complaints | `GET, POST /api/complaints`; `GET /api/complaints/{id}`; `GET /api/complaints/overdue` |
| Workflow | `PATCH /api/complaints/{id}/status`, `priority`, `assign`, `unassign`; `POST .../resolve`, `close`, `reopen` |
| Details | `/api/complaints/{id}/comments`, `history`, `sla`, `feedback` |
| Management | `/api/customers`, `/api/agents`, `/api/categories` |
| Monitoring | `/api/reports/*`, `/api/audit-logs`, `/api/notifications`, `/api/health` |

## Tests

Start the backend first.

```bash
# Backend tests (Linux)
for f in src/tests/test_*.py src/tests/integration/test_*.py; do
  PYTHONPATH=src python3 "$f"
done

# GUI tests
.venv/bin/python -m pip install pytest
.venv/bin/python -m pytest gui/tests -q
```

## Configuration

The backend runs on `localhost:8880` (set in `src/main.py`). If you change it, update `gui/config.py`, `run.py` and `run.sh` too.

## Known limitations

- Data is stored in memory and is lost when the backend restarts.
- No delete endpoints.
- The interface is English only, with a dark theme.

