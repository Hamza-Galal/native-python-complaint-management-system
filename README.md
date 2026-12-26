# Native Python Complaint Management System

## Running the Backend (Linux & Windows)

The backend uses **only the Python standard library** — no packages to
install, no virtual environment, and no `PYTHONPATH` needed. Python
automatically adds the script's folder (`src/`) to the import path, so
the same command works on both operating systems.

### Linux (Ubuntu / Debian)

```bash
python3 src/main.py
# -> HTTP Server Started On http://localhost:8880
```

### Windows — Command Prompt (CMD)

```cmd
python src\main.py
```

### Windows — PowerShell

```powershell
python src\main.py
```

> **Note:** on Linux the interpreter is usually called `python3`; on
> Windows it is `python`. If `python` is not recognized on Windows,
> install Python from python.org and tick **"Add python.exe to PATH"**
> during setup.

### Verify it is running

Open <http://localhost:8880/api/health> in your browser, or run:

- Linux: `curl http://localhost:8880/api/health`
- Windows CMD: `curl http://localhost:8880/api/health` (built into Windows 10+)

You should receive `{"status": "UP", ...}`. Stop the server with `Ctrl+C`.

---

## Authentication and Authorization

### Default Admin Account

The system automatically creates an ADMIN account when the application starts.

| Field | Value |
|---|---|
| Name | System Administrator |
| Email | admin@cms.local |
| Default Password | Admin@12345 |
| Role | ADMIN |

### Admin Password Configuration

For local development, the system uses `Admin@12345` when `CMS_ADMIN_PASSWORD` is not configured.

To use a custom password, set the environment variable before starting the application.

**Linux (bash):**

```bash
CMS_ADMIN_PASSWORD=YourStrongPassword123 python3 src/main.py
```

**Windows CMD:**

```cmd
set CMS_ADMIN_PASSWORD=YourStrongPassword123
python src\main.py
```

**Windows PowerShell:**

```powershell
$env:CMS_ADMIN_PASSWORD = "YourStrongPassword123"
python src\main.py
```

The password must contain at least 8 characters.

**Security Note:** The default password is intended for local development only. Always configure a strong password in production environments.

### Important Note

The current repositories use in-memory storage. Users and tokens are not persisted after the application stops. The default ADMIN account is recreated when the application starts.
