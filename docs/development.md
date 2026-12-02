# Development

## Setup

```bash
cp .env.example .env                     # add LLM_API_KEY (or run scripts/set-key.sh with the key copied)
cd backend && python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cd ../frontend && npm install
```

Run the backend (`cd backend && .venv/bin/uvicorn lumen.main:app --reload`) and the frontend
(`cd frontend && npm run dev`) in two terminals, then open http://localhost:5173.

## Checks

| | Backend (`backend/`) | Frontend (`frontend/`) |
|---|---|---|
| Tests | `.venv/bin/python -m pytest` | – |
| Lint | `.venv/bin/ruff check .` | `npm run lint` |
| Format | `.venv/bin/ruff format .` | – |
| Types / build | – | `npm run build` (runs `tsc -b` first) |

Backend tests never call a real model. `tests/conftest.py` provides:

- `FakeLLM`, which answers each pipeline step by its schema: it returns one fact with an invented quote (to prove
  the quote check drops it), ideas that cite missing facts (to prove they are dropped), and a fact check that rates
  every real sentence of the article (`unsupported_first=True` makes the first check fail, to test the repair loop),
- `client` (FastAPI `TestClient`) and `fake_llm` fixtures,
- `make_pdf()`, `make_multipage_pdf()` and `make_scanned_pdf()` (an image-only page, for OCR) to build test PDFs,
- an autouse fixture that gives every test a fresh SQLite database file (same repositories as the app) and no model.

## Adding a backend endpoint

1. **Schema** in `lumen/schemas/<topic>.py`, exported from `lumen/schemas/__init__.py`.
2. **Service** function in `lumen/services/<resource>.py`. It gets the `db` session from the route and uses a
   repository from `lumen/db/repositories/`. Raise errors from `lumen/core/errors.py`, never `HTTPException`.
3. **Route** in `lumen/api/routes/<resource>.py`: parse the request, call the service, return its result.
   Add new route modules to `lumen/api/router.py`.
4. **Test** in `tests/`, using the `client` fixture and `/api/...` paths.
5. Add the type and a function to `frontend/src/lib/types.ts` and `frontend/src/lib/api.ts`.
6. Document it in [api.md](api.md).

## Changing a table

1. Change or add the model in `lumen/db/models/` (one table per file; export it in `models/__init__.py`).
2. From `backend/`: `.venv/bin/alembic revision --autogenerate -m "add x"`. Read the new file in
   `migrations/versions/` and fix what autogenerate cannot know (renames, data moves).
3. Update the repository that reads/writes the table. `test_repositories.py` fails if models and migrations differ.
4. The app applies the migration at its next start (or run `.venv/bin/alembic upgrade head`).

## Changing a prompt

Prompts live only in `lumen/pipeline/prompts.py`. Run a few real articles with the sample PDFs and compare the
quality report and token use before and after (see [pipeline](pipeline.md#evaluation-next-step)).

## Adding a frontend screen

1. Folder `src/features/<name>/` with a `<Name>Page.tsx` and its parts (a new step of Lumen: a folder in
   `src/features/lumen/`; files several steps use go to `features/lumen/shared/`).
2. Add its URL to `lib/paths.ts` (`PATTERNS` + a builder in `paths`) and a `<Route>` in `App.tsx` (React Router).
3. Link it from the sidebar (`components/layout/Sidebar.tsx`) or the settings menu (`components/layout/SettingsMenu.tsx`).
4. Build with `components/ui` parts and the color tokens; check light and dark mode.

## Conventions

- Backend: type hints everywhere, Pydantic models at the edges, one responsibility per module, logs as
  `key=value` pairs. Line length 130 (ruff).
- Frontend: function components, state shared via providers, no direct `fetch` outside `lib/api.ts` (pdf.js loads a
  PDF from the URL `api.documents.fileUrl` gives). Lint must have no warnings.
- Quality rules the model cannot be trusted with (word counts, quote matching, citation rules) live in code
  (`pipeline/quality.py`, `pipeline/claims.py`), each with unit tests.
- No secrets in code, logs or commits.
