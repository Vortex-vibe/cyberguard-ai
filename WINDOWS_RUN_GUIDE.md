# CyberGuard AI — Run on Windows

## Install once

- Python 3.12: https://www.python.org/downloads/ — tick **Add python.exe to PATH**.
- Node.js 20 LTS or newer: https://nodejs.org/

## Easiest way

Open the project folder, then double-click:

```text
START_CYBERGUARD_WINDOWS.bat
```

The first run installs packages and can take a few minutes. It then opens
http://localhost:3000. Keep the backend and frontend terminal windows open.

There is no demo/default login. Register in the browser -- the first
registered account becomes Administrator. Alternatively set `ADMIN_EMAIL`
and `ADMIN_PASSWORD` environment variables before running `python seed.py`
to create an administrator account.

## Manual way — PowerShell Terminal 1 (backend)

Run from inside the project folder:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python seed.py
python -m uvicorn app.main:app --reload --port 8000
```

If PowerShell blocks activation, run this once in that terminal and try again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Note: run `python seed.py` on first setup. It creates roles and the model,
and creates an administrator only if `ADMIN_EMAIL`/`ADMIN_PASSWORD` are set
in the environment -- there is no default admin password.

## Manual way — PowerShell Terminal 2 (frontend)

Open a second PowerShell window inside the project folder:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Then open:

- Website: http://localhost:3000
- API docs: http://localhost:8000/docs

## Stop the site

Press `Ctrl+C` in both terminal windows.

## Common problems

- `py` or `python` not recognised: reinstall Python 3.12 and tick **Add python.exe to PATH**, then reopen PowerShell.
- `npm` not recognised: install Node.js 20 LTS, then reopen PowerShell.
- Port already in use: close the old backend/frontend terminal, or stop the app using port 3000/8000, then run again.
- Package install fails on a very new Python: use Python 3.12 for this project.
