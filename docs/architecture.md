# Architecture

## Overview

```
 Browser ──> React app (frontend/) ──/api──> FastAPI (backend/) ──> LiteLLM ──> provider
                 static files            │
             Vite dev server :5173       ├── pypdf + pypdfium2: PDF -> text, page images (OCR, thumbnails)
             or nginx :8080              ├── reportlab: article -> PDF
             (pdf.js renders PDFs        ├── database (SQLAlchemy): SQLite file now, Postgres via DATABASE_URL
              in the browser)            └── file store: original PDFs + thumbnails (folder now, Cloud Storage later)
```

- The **frontend** is a static single-page app. It only talks to the backend over HTTP/JSON under `/api`.
- In development, Vite forwards `/api` to `localhost:8000`. In Docker, nginx forwards `/api` to the `api`
  container. The browser sees one origin, so no CORS setup is needed.
- The **backend** keeps its data in a database (SQLite file by default), so it survives a restart (see below).
- The **LLM** is reached through one small interface, so the provider is a configuration choice.

## Backend layers

```
api/         HTTP: parse request, call a service, return response          (FastAPI)
  │
services/    use cases: create context, ideas, documents, create article     (no FastAPI)
  │
  ├── pipeline/    GenAI logic: facts, OCR, merge, writer, checks, prompts (no HTTP, no database)
  ├── llm/         LLM interface, LiteLLM adapter, token count per request
  ├── documents/   PDF in (text, page images, chunks), PDF out
  ├── files/       file store for original PDFs and thumbnails (FileStore interface, LocalFileStore)
  └── db/          models (tables), repositories, sessions, migrations      (SQLAlchemy + Alembic)
  │
schemas/     Pydantic models = API shapes, shared by all layers
core/        domain errors, ids
config/      settings (DATABASE_URL, LLM_*, ...), logging
```

A layer only imports from the layers below it. This keeps each part testable on its own:

| Layer | Knows about | Does not know about |
|---|---|---|
| `api` | FastAPI, services, schemas | how articles are written |
| `services` | pipeline, llm, repositories, documents | HTTP, status codes, SQL |
| `pipeline` | the `LLM` interface, schemas | HTTP, the database, which provider |
| `db` | SQLAlchemy, schemas | services, HTTP |
| `llm` | LiteLLM, settings | the pipeline steps |
| `files` | the local folder (later Cloud Storage) | what the files are for |

**Errors.** Lower layers raise domain errors from `core/errors.py` (`NotFoundError`, `InvalidInputError`,
`PayloadTooLargeError`, `ProviderError`, `LLMNotConfiguredError`). Each has a status code, and
`register_exception_handlers` turns them into `{"detail": "..."}` responses in one place. Errors from the model
provider become HTTP 502 with the provider's message.

**Dependency injection.** Routes get the model through `LLMDep` (`Depends(get_llm)`). Tests replace it with
`set_llm(FakeLLM())`, so the whole API is tested without a key or network.

**Blocking work.** LLM calls are blocking. `POST /api/contexts` reads the uploads asynchronously and then runs the
pipeline in a worker thread (`run_in_threadpool`); `POST /api/articles` is a plain `def` route, which FastAPI
already runs in a thread. The event loop stays free for other requests.

## Token count

Every call goes through the adapter (`llm/litellm_adapter.py`), which makes the call and
then adds its input and output tokens to the running request (`llm/usage.py`). `track_usage()` opens that count (a
`ContextVar`) around one request, so each context, "More ideas" and article returns its own `usage` (calls,
tokens); parallel chunk and OCR calls add to the same count. Nothing else is stored: no per-call log table, no
prices, no daily budget. Those belong to the production setup (per-tenant budgets and rate limits, see
[deployment](deployment.md)).

## Frontend structure

```
lib/          typed API client, types, router, formatting, pdf.js loader   (no React state)
providers/    Theme, Library (article history + saved pairs)                (shared state)
components/   ui/ (generic), layout/ (sidebar, settings menu, drawer), pdf/ (PDF viewer), brand/
features/     lumen/ (upload/ = step 1, pair/ = steps 2-3, article/ = step 4, history/, shared/),
              architecture/ (these diagrams in the app)
```

- `components/ui` is generic and has no app knowledge. Features compose these into screens.
- Design tokens (colors, fonts) live in `index.css` as CSS variables, with a dark variant. Tailwind classes use
  the tokens (`bg-panel`, `text-muted`, `bg-brand`), so dark mode works everywhere.
- The layout follows a classic agent-app pattern: logo and collapse button at the top of the sidebar, an
  **Agents** group (Lumen), and a Settings menu at the bottom (architecture diagrams, API docs, theme).
- Lumen is four steps, each with its own URL (React Router): `/agents/lumen` (1 upload), `…/pdfs/{id}/facts` (2 review
  facts), `…/pdfs/{id}/ideas` (3 pick an idea), `/articles/{id}` (4 the article). nginx sends `index.html` for any
  app URL, so a reload or a shared link opens the same screen. The step strip on every screen is
  also the navigation. Steps 2 and 3 are one component, so a typed angle survives switching.
- The PDF viewer (`components/pdf/`) is shared by step 2 and step 4: pdf.js draws each page, and `findQuote`
  highlights a fact's quote using the same normalising as the backend's quote check.
- An agent's history sits in a full-height drawer on the right of its own pages (Lumen and its articles),
  opened and closed only with the **History** button in the header; it is closed on every start. It belongs to
  the agent, so a second agent would get its own history. On a phone it slides over the page.

## Data model

```
Context   context_id, sender + receiver SourceDocument (pages), sender_facts + receiver_facts (FactSheet)
Fact      id (S1.. / R1..), statement, exact quote, page
Article   headline, lead, body[3], call_to_action                  <- the agency's template, exactly
ArticleResponse  article + sources (fact ids per sentence) + QualityReport + usage
```

## Database

Built like a production service, so moving from SQLite to Postgres is a configuration change:

- **`DATABASE_URL`** picks the database. Default: `sqlite:///backend/data/lumen.db` (one file, nothing to
  install). Cloud: `postgresql+psycopg://…` plus the driver; models, repositories and migrations stay the same.
- **Models** (`db/models/`, one table per file) say what is stored. **Schemas** (`schemas/`) are the API's JSON.
  **Repositories** (`db/repositories/`) are the only code that reads or writes tables and translate between the
  two. Services call `ContextRepository(db).get(id)`, never SQL.
- **Migrations** (`backend/migrations/`, Alembic): every change to the tables is a numbered, reviewable file.
  The app applies them at startup (`db/migrate.py`); a test checks that migrations and models match.
- **Sessions:** one per HTTP request (`DbDep`), committed when the request succeeds and rolled back when it
  fails, so a request that fails halfway writes nothing.
- **Tests** use a fresh SQLite file per test with the same repositories, so the real database code is tested.

Tables:

```
documents      one uploaded PDF: role, filename, company, pages (JSON: text per page), page_count, chunks,
               ocr_pages, unreadable_pages, file_key + thumbnail_key (into the file store), sha256 (the file's
               fingerprint: the same file uploaded again in the same role reuses this row and its facts)
facts          the fact sheet entries of a document: label (S1/R1..), statement, quote, page -> documents
contexts       one sender document + one receiver document; articles are written from it
article_ideas  suggested angles per context: title, why, fact_ids -> contexts
articles       one article with its sources, quality report and token count, stored whole as JSON -> contexts
```

- A document and its facts are real rows, so every fact links to the document it came from.
- Articles and page texts are always read whole, so they are JSON columns.
- An article is its own row, not a list inside the context: history and lookups by id stay cheap, and two
  articles written at the same time cannot overwrite each other.
- The original PDF and a page-1 thumbnail are kept in the **file store** (`files/`: a folder now, Cloud Storage
  in production behind the same `FileStore` methods); the table holds only their keys.
- Times are stored in UTC (`db/types.py`), also on SQLite, which has no time zone type.
- Limit of SQLite: one file on one machine. Several cloud instances need Postgres (a URL change).

## POC limits and next steps

| POC | Production |
|---|---|
| SQLite file on one machine | Postgres via `DATABASE_URL` (same models and migrations) + object storage for PDFs |
| No users, no login | SSO / OIDC, users and agencies (tenants), token budget per tenant |
| Synchronous requests (10–90 s) | Job queue + worker, status polling or streaming |
| Scanned pages read by Gemini, page by page | Document AI for high-volume or difficult scans |
| One model for all steps | Cheaper model for extraction, stronger one for writing; chosen with an eval set |
| Quality checked on a handful of live runs | Eval set of real sender/receiver pairs, editor ratings, tracked metrics |

See [deployment](deployment.md) for the proposed cloud setup.
