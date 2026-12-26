# Complaint Manager – Desktop GUI (CustomTkinter)

A polished, modern desktop client for the existing Complaint
Management System backend. Built with **Python 3 + CustomTkinter +
Tkinter/ttk + requests (+ Pillow for the logo)** — no web technologies.

The GUI talks to the backend exclusively through its REST API over
HTTP. It never imports backend classes, services or repositories and
never duplicates backend business logic: the backend stays the single
source of truth for data, validation and authorization.

---

## 1. Architecture

```
gui/
├── main.py                  # App(ctk.CTk): window, view router,
│                            #   sidebar+topbar shell, background
│                            #   thread executor, error dialogs
├── config.py                # BASE_URL, timeout, app name (edit this)
├── theme.py                 # design tokens: colors, status accents, fonts
├── api_client.py            # centralized HTTP client (Bearer token,
│                            #   JSON, timeouts, connection/HTTP errors)
├── auth.py                  # Session: login/register/logout, token, role
├── utils.py                 # small shared helpers
├── components/              # reusable UI pieces
│   ├── sidebar.py           # navigation + profile + logout (role-aware)
│   ├── topbar.py            # page title, welcome, role badge, refresh
│   ├── buttons.py           # primary / ghost / danger button factories
│   ├── cards.py             # StatCard / InfoCard rounded cards
│   └── tables.py            # dark ttk.Treeview + colored status tags
├── views/
│   ├── login_view.py        # unified login (all roles)
│   ├── register_view.py     # Create Account (CUSTOMER only, real API)
│   ├── customer_dashboard.py
│   ├── agent_dashboard.py
│   ├── admin_dashboard.py
│   ├── complaints_view.py   # table, search, filter, sorting, pagination, new
│   ├── complaint_details_view.py  # info, actions, history, SLA
│   ├── comments_view.py     # conversation + internal notes section
│   └── users_view.py        # admin customer/agent management
├── assets/logo.png          # application logo
├── tests/                   # API + GUI integration tests
├── requirements.txt
└── README.md
```

**Threading model:** every network call runs on a worker thread via
`App.run_in_background()`; results are delivered to the Tk main thread
through a queue polled by `App._poll_background()`. The UI never
freezes, and worker threads never touch widgets.

**Design:** premium dark "liquid glass" theme — all colors live in
`theme.py` (bg `#10131C`, surface `#1C2230`, primary `#7167F8`,
text `#E8ECF5`, …). CustomTkinter has no native blur, so the glass
feel comes from layered rounded surfaces, hairline borders and a
Pillow-generated soft-glow backdrop (`assets/bg_glow.png`) behind the
auth screens — no fake effects.

### API mapping (feature → real backend endpoint)

| GUI feature | Backend endpoint(s) |
|---|---|
| Login (all roles) | `POST /api/auth/login` |
| Create Account | `POST /api/auth/register` (CUSTOMER only) |
| Logout | `POST /api/auth/logout` |
| Complaints list / search / filter / sort / paging | `GET /api/complaints` |
| Submit complaint | `POST /api/complaints` |
| Complaint details | `GET /api/complaints/{id}` |
| Status changes | `PATCH /api/complaints/{id}/status` |
| Priority changes | `PATCH /api/complaints/{id}/priority` |
| Assign / unassign | `PATCH /api/complaints/{id}/assign` |
| Resolve / close / reopen | `POST /api/complaints/{id}/{resolve,close,reopen}` |
| Feedback | `POST /api/complaints/{id}/feedback` |
| Public comments + internal notes | `GET/POST /api/complaints/{id}/comments` |
| History | `GET /api/complaints/{id}/history` |
| SLA line | `GET /api/complaints/{id}/sla` (ADMIN / assigned agent) |
| Categories | `GET /api/categories` |
| Customers (admin) | `GET /api/customers` |
| Agents (admin) | `GET/POST /api/agents`, `PATCH /api/agents/{id}/{deactivate,activate}` |
| Admin reports & system info | `GET /api/reports/{summary,by-priority,agent-performance}`, `GET /api/complaints/overdue`, `GET /api/health` |

No GUI feature calls an endpoint that does not exist above.

---

## 2. Prerequisites (install once on Ubuntu/Debian)

```bash
sudo apt update
sudo apt install python3 python3-tk python3-venv curl
```

| Prerequisite | Needed for | What `run.sh` does if it is missing |
|---|---|---|
| `python3` | running the backend and the GUI | prints the apt command above and exits |
| `python3-tk` | Tkinter (the GUI toolkit) | prints `sudo apt install python3-tk` and exits |
| `python3-venv` | creating the `.venv` environment | prints `sudo apt install python3-venv` and exits |
| `curl` | checking the backend health endpoint | prints `sudo apt install curl` and exits |

`run.sh` checks **all** prerequisites before changing anything and
**never runs `sudo` by itself** — you stay in control of installs.

All Python packages (`customtkinter`, `requests`, `pillow`) are
installed into `.venv/` automatically from `gui/requirements.txt` —
never into system Python and never with `--break-system-packages`.
The backend itself needs only the Python standard library.

---

## 3. Quick start — ONE command

```bash
git clone <repository-url>
cd <repository-folder>
bash run.sh
```

That is all a new user needs. `run.sh` then:

1. **checks the prerequisites** (section 2) and stops with the exact
   apt command if one is missing — no silent `sudo`;
2. **creates `.venv/`** on the first run and reuses it afterwards;
3. **installs `gui/requirements.txt` inside `.venv`** — a checksum
   stamp skips the install on later runs until the requirements file
   actually changes; a broken `.venv` is recreated automatically;
4. **backend** — if `http://localhost:8880/api/health` already
   returns **HTTP 200**, that backend is reused and will *never* be
   stopped by the script; otherwise the backend is started with
   `.venv/bin/python` and the script waits (up to 30 s) for a real
   **HTTP 200** response — not merely an open port. On timeout it
   prints the last lines of `/tmp/complaint-manager-backend.log`
   and aborts without claiming success;
5. **GUI** — launched in the foreground with `.venv/bin/python`.
   Closing the window (or Ctrl+C) exits the script, which then stops
   **only** a backend it started itself; a backend you started
   yourself is left running. Interrupts are handled the same way, so
   no orphaned backend processes are left behind.

### Troubleshooting common setup errors

| Message you may see | What to do |
|---|---|
| `python3 is not installed` / `tkinter is missing` / `Python venv support is missing` / `curl is not installed` | run the `sudo apt install …` command printed by the script (once) |
| `ERROR: dependency installation failed` | check your internet connection and re-run `bash run.sh`; for a clean retry: `rm -rf .venv && bash run.sh` |
| `something answers on port 8880 but … returned HTTP …` | another process owns the port — stop it (e.g. `fuser -k 8880/tcp`) and re-run |
| `backend did not return HTTP 200 within 30s` | read the printed log tail; usually a Python/import error in the checkout |
| `.venv exists but is broken — recreating it` | handled automatically; no action needed |
| pip notice about a newer pip release | harmless; optionally `.venv/bin/python -m pip install --upgrade pip` |

---

## 4. Running the backend separately (optional)

```bash
# from the repository root — .venv already exists after one `bash run.sh`;
# to create it manually:
python3 -m venv .venv
.venv/bin/python -m pip install -r gui/requirements.txt

# start the backend:
.venv/bin/python src/main.py
# -> HTTP Server Started On http://localhost:8880
```

Quick check: `curl -i http://localhost:8880/api/health` — expect
`HTTP/1.1 200` with `{"status":"UP", ...}`.

---

## 5. Running the GUI separately (optional)

```bash
# from the repository root, in a second terminal
.venv/bin/python gui/main.py
```

The backend keeps running independently; the GUI reconnects on every
request and can be restarted at any time. `run.sh` detects an
already-healthy backend and reuses it instead of starting a second one.

---

## 6. Configuring the Backend URL

All connection settings live in **`gui/config.py`**:

```python
BASE_URL = "http://localhost:8880"   # change host/port here
REQUEST_TIMEOUT = 10                 # seconds
APP_NAME = "Complaint Manager"
```

Restart the GUI after editing.

---

## 7. Supported roles & login

One unified login screen serves all roles; the role comes back from
the backend's `POST /api/auth/login` response and decides which
dashboard opens:

| Role | Dashboard | Capabilities |
|---|---|---|
| **CUSTOMER** | `customer_dashboard` | own complaints (server-filtered), create complaints, details, public comments only, feedback |
| **AGENT** | `agent_dashboard` | assigned complaints only (server-filtered), status/priority updates, public comments, internal notes, history |
| **ADMIN** | `admin_dashboard` | all complaints, full workflow, assignment, user management, reports/system info |

**Login:** use the account credentials — the backend seeds one admin
on startup (see the project README for the default admin email and
password). Never hardcode credentials in the GUI.

**Logout** clears the token from memory and returns to the login
screen. An expired/invalid token (401) anywhere in the app
automatically ends the session and returns to login.

---

## 8. Registration (Create Account)

The backend **does** expose `POST /api/auth/register`, so the Create
Account screen is connected to the real endpoint:

- fields: Full name, Email, Password, Confirm password (exactly what
  the backend requires; password ≥ 8 characters);
- the backend **always assigns the CUSTOMER role itself** — the GUI
  never sends a role value, and public ADMIN/AGENT registration does
  not exist;
- duplicate emails, invalid data and other failures show the
  backend's own error message;
- on success the user is returned to the login screen.

AGENT and ADMIN accounts are created only through the admin **User
Management** screen (`POST /api/agents`) or backend mechanisms.

---

## 9. Screens and features

- **Login** – logo, welcome message, email/password with visibility
  toggle, loading state, inline errors, Create Account link.
- **Register** – validation (required fields, email format, password
  length, confirmation), loading state, success + redirect.
- **Dashboards** – role-specific summary cards computed only from
  real backend data (admin: `/api/reports/*`, overdue SLA, health;
  customer/agent: counts over their visible complaints), recent
  complaints table, system information.
- **Complaints** – dark `ttk.Treeview` with Complaint ID, Title,
  Category, Status (colored), Priority (colored), Created, Assigned
  agent; text search, status filter, sorting, pagination, refresh, Open
  Details (double-click), New Complaint dialog (customers).
- **Complaint Details** – full information, description, SLA line
  (admin/assigned agent), colored status badge, and role/status based
  actions: change status, change priority, assign/unassign (admin),
  resolve, close (admin), reopen, feedback; history table.
- **Comments & Internal Notes** – conversation-style public bubbles
  (own messages highlighted) with a composer; internal notes live in
  a separate amber-bordered section with their own composer that is
  only rendered for ADMIN/AGENT. Customers never receive internal
  notes — the backend filters them out of the API response.
- **User Management** (admin) – customers tab (activate/deactivate),
  agents tab (create, activate/deactivate).

Buttons are a usability convenience only: **every operation is
authorized again by the backend**.

---

## 10. Error handling

- Invalid credentials / backend messages → inline on the login form.
- Missing fields / password mismatch → inline on the register form.
- Connection refused / timeout → friendly "Cannot connect…" dialog.
- HTTP 400/401/403/404/409/500 → the backend's `message` is shown.
- 401 anywhere → session cleared, back to login.
- Unexpected errors → generic friendly dialog; **tracebacks are
  never shown to users** (`App.report_callback_exception`).
- Empty lists → empty-state labels instead of blank tables.

---

## 11. Tests

With the backend running on `localhost:8880`:

```bash
# once per environment: .venv/bin/python -m pip install pytest
# the backend must be running (or just run: bash run.sh)
.venv/bin/python -m pytest gui/tests -q               # on a desktop
xvfb-run -a .venv/bin/python -m pytest gui/tests -q   # headless server
# (drop xvfb-run on a desktop with a display)
```

Covered (31 tests): login (success + failure), register validation
and real registration, all three role dashboards, complaints table,
details, public comments, internal notes restricted to authorized
roles, logout, connection errors, background-thread marshalling,
window resizing, **English-only enforcement** (no i18n module, no
Arabic text in GUI source, no language toggle), **maximized start,
toolbar fit at minimum size, and fullscreen toggle**, **stat-card
count-up animation end values**, **search debounce + filtering**, and
the **horizontal scrollbar** layout of every table.

The interactive role audit (`/tmp/audit_gui.py`, 37 checks — widget
presence, real API data, dialog fit) also passes: `37/37`.

---

## 12. Backend fixes applied in this distribution

The repository at GitHub HEAD cannot start; two wiring bugs were
fixed **with the owner's approval** while packaging this copy:

- `src/app_container.py`: `customer_service.create` →
  `customer_service.create_profile_for_user` (startup `AttributeError`);
- `src/app_container.py`: pass `audit_event_repository` to
  `AuthenticationService` (audit events were silently never recorded);
- `src/tests/integration/test_agent_comments.py`: assign an agent
  before `IN_PROGRESS` to match the intentional backend rule
  "Assign an agent before starting work" (409).

All 17 backend test scripts pass after these fixes.

## 13. Known backend limitations (reported, not worked around)

- **No DELETE endpoints** are registered → the GUI offers no delete
  actions.
- **No endpoint to list all users** in one place → user management
  uses the admin-only `/api/customers` and `/api/agents` lists.
- Agents can only be **created and renamed** server-side (plus
  status changes); no email/password editing → the GUI offers
  create/activate/deactivate only.
- Reports, agent/customer lists and audit logs are **admin-only**
  → hidden from other roles.
- Storage is **in-memory**: users, tokens and complaints disappear
  when the backend restarts (the admin account and categories are
  re-seeded).


---

## 14. English-only UI, animations & responsiveness

### English-only interface (LTR)
- The UI is **English-only, left-to-right everywhere**. The former
  bilingual layer has been removed entirely: there is no `gui/i18n.py`,
  no Arabic translations, no language toggle (topbar or login card),
  and no per-language font swapping — every label is a plain English
  literal. Business codes (`ADMIN`, `SUBMITTED`, `HIGH`, ...) were
  never translated anyway.
- Tests guard this: a source scan asserts **no Arabic-script text**
  remains in the GUI code, the `i18n` module does not exist, and no
  language-switch controls are present.

### Animations (real, no fake effects)
- **Stat-card count-up**: `components/anim.py::count_up` animates
  integer card values and always ends **exactly** at the API value
  (tests assert the final number).
- **Indeterminate progress bars** on login and registration while
  the request is in flight.
- Buttons keep their pressed/disabled states; no fake effects.

### Search
- Typing in the complaints search box schedules **one debounced
  request 350 ms after the last keystroke** (`_schedule_search`);
  Enter and the Search/Clear buttons still work immediately.

### Responsiveness & window management
- The app **opens maximized** (sized to the full screen, then clamped
  to the work area by the window manager; the taskbar stays
  accessible — this is not borderless fullscreen).
- **F11** toggles borderless fullscreen; **Escape** exits it.
- Minimum window size is **900x620**: the window manager refuses to
  shrink below it, so controls can never be clipped away by resizing.
- Dashboard stat cards use weighted grids and stretch/shrink with
  the window. The complaints toolbar is **two rows** (search/status/
  sort filters above, action buttons below) with an expanding search
  field, so it fits at the minimum width (covered by a test).
- Every `Treeview` uses **vertical + horizontal scrollbars**
  (`make_treeview`), so narrow windows scroll sideways instead of
  clipping columns. Complaint IDs are displayed shortened
  (`a3b3f5b0...`) while the row `iid` keeps the full id.
- Details and comments pages scroll vertically; dialogs use
  `fit_dialog` to size themselves to their content.

### Bug fixed in an earlier round
- Switching between complaints kept the previously loaded data: a
  wait could pass on the **old** complaint and the comment composer
  could post to the **wrong** complaint id. `on_show` now drops stale
  data and the composer target when the complaint id changes.
