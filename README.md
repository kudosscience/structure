# Invoice Structurer (v1 MVP)

Multi-tenant SaaS backend + Windows agent skeleton for extracting invoice data from unstructured documents and persisting validated output to SQL.

## v1 Scope

- Included: extract + validate + review + SQL persist
- Excluded: vendor-master mapping, GL coding, ERP posting

## Quick start

1. Create a Python 3.11+ virtual environment.
2. Install dependencies:
   - `pip install -e .`
3. Apply database migrations:
   - `python -m alembic upgrade head`
4. Run API:
   - `uvicorn app.main:app --reload --app-dir src`
5. Open API docs:
   - `http://127.0.0.1:8000/docs`

## Non-technical desktop GUI (recommended)

### One-click launcher (Windows)

- Double-click `launch_gui.bat` in the project folder.
- It opens one window for the API.
- It opens one window for the GUI.
- Keep both windows open while processing.

### Create Desktop Shortcut (Windows)

- Double-click `create_desktop_shortcut.bat` once.
- It creates an **Invoice Structurer** shortcut on your Desktop.
- Afterwards, users can launch the app by double-clicking the desktop icon.

1. Start the API first (`uvicorn app.main:app --reload --app-dir src`).
2. Launch the GUI:
   - `python -m agent.gui`
3. In the GUI:
   - Select **Input directory** (where your PDFs/Office files live)
   - Select **Output directory** (where processing reports will be written)
   - Enter **Enrollment token** (from tenant admin workflow)
   - Press **Start Processing**
4. Review output files in the output directory:
   - `processing-summary.csv`
   - `processing-results.json`

## Agent CLI mode (technical)

- Continuous watch mode:
  - `python -m agent.main`

## Demo scripts

- Seed demo tenant and baseline data:
  - `python scripts/seed_demo.py`
- Run API smoke test (tenant -> enrollment -> upload -> review -> approve):
  - `python scripts/smoke_test.py`

## Key environment variables

- `DATABASE_URL` (default: `sqlite:///./invoice_structurer.db`)
- `ENROLLMENT_TOKEN_TTL_SECONDS` (default: 1800)
- `DEVICE_TOKEN_TTL_SECONDS` (default: 2592000)

## Architecture notes

- Cloud/model agnostic adapter interfaces in `src/app/providers/base.py`
- AWS v1 adapter scaffolding in `src/app/providers/aws.py`
- Worker message contracts in `src/app/worker/contracts.py`
- Agent skeleton in `src/agent/`
