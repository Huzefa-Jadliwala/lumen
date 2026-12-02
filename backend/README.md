# Lumen backend

FastAPI service with the GenAI pipeline. API only: the UI lives in [`../frontend`](../frontend/README.md).
All routes are under `/api`. Interactive docs: http://localhost:8000/api/docs

## Run

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn lumen.main:app --reload       # reads ../.env (and backend/.env if present)
```

| Task | Command |
|---|---|
| Tests | `.venv/bin/python -m pytest` |
| Lint | `.venv/bin/ruff check .` |
| Format | `.venv/bin/ruff format .` |
| Apply migrations | `.venv/bin/alembic upgrade head` (the app also does this at startup) |
| New migration | change `lumen/db/models`, then `.venv/bin/alembic revision --autogenerate -m "add x"` and review it |
| Docker image | `docker build -t lumen-api .` |

## Layout

```
alembic.ini            Alembic settings (the database URL comes from DATABASE_URL)
migrations/            versioned database changes
  env.py               compares the database with lumen/db/models
  versions/            0001_initial_schema.py, ...
lumen/
  main.py              create_app(): logging, CORS, error handlers, router; startup runs the migrations
  config/              settings.py (typed settings from env / .env), logging.py
  core/                used by every layer
    errors.py          domain errors (NotFound, InvalidInput, ProviderError ...) -> HTTP status
    ids.py             new_id("ctx") -> ctx_3f9a1b2c4d5e
  api/                 HTTP only: parse the request, call a service, return the response
    router.py          mounts all routes under /api
    deps.py            FastAPI dependencies: LLMDep (the model), DbDep (one DB session per request), FilesDep
    responses.py       shared PDF / PNG file responses (Content-Disposition, cache header)
    routes/            health, contexts, documents, samples, articles
  services/            use cases: one function per thing the API can do
    contexts.py        read PDFs (OCR for scans) -> chunks -> fact sheets -> keep files -> first ideas -> save
    ideas.py           "More ideas"
    documents.py       original PDF and thumbnail of a document
    articles.py        write + check an article, history, PDF
    samples.py         the sample PDF pair
  pipeline/            the GenAI logic; knows nothing about HTTP or the database
    facts.py           PDF text -> fact sheet (quotes verified in code); long PDFs per chunk
    merge.py           chunk fact sheets -> one, without duplicates
    ocr.py             scanned page image -> text
    ideas.py           fact sheets -> article ideas (cited fact ids checked)
    parallel.py        model calls at the same time (chunks, OCR pages)
    writer.py          write -> rule check -> fact check (+ recheck) -> repair loop
    quality.py         template rules, word counting, quote matching
    claims.py          hard rules on the fact checker's verdicts: every sentence rated, numbers need a source,
                       writer and checker agree, cited ids exist
    prompts.py         every prompt in one place
  llm/
    base.py            the LLM interface the pipeline uses + what both adapters share (messages, token count)
    client.py          creates the LiteLLM client from .env (get_llm / set_llm)
    litellm_adapter.py LiteLLM: 100+ providers, the provider is the model prefix
    usage.py           tokens and calls per request (one PDF pair, one article)
  documents/
    reader.py          PDF -> clean text per page (pypdf), page image for OCR (pypdfium2)
    chunker.py         long document -> page-aligned chunks with overlap
    renderer.py        article -> PDF (reportlab): page 1 = client-ready newsletter, page 2 on = fact check
                       (verdict + sources); DRAFT watermark when the checks failed
  files/               file store for original PDFs + thumbnails (LocalFileStore; Cloud Storage later)
  db/                  database layer (SQLAlchemy 2)
    session.py         engine + sessions from DATABASE_URL
    migrate.py         applies migrations/ at startup
    base.py, types.py  declarative base, UTC datetime column
    models/            one table per file: document, fact, context, article, idea
    repositories/      the only code that reads/writes tables; converts rows <-> schemas
  schemas/             Pydantic models = API shapes: source, context, idea, article (+ the TEMPLATE numbers), usage
tests/
  conftest.py          FakeLLM, test client, PDF factories; a fresh SQLite file per test
  test_articles_api.py  upload, write, repair loop, errors          test_claims.py     hard rules on verdicts
  test_chunking.py      long PDFs                                  test_llm_adapters.py  LiteLLM routing + calls
  test_ocr.py           scanned pages                              test_quality.py    template rules, quotes
  test_renderer.py      newsletter + fact-check PDF                test_repositories.py  tables (+ migrations)
  test_samples.py       sample PDFs                                test_usage.py      tokens per request
  test_workspace.py     stored files, thumbnails, grounded ideas
```

**Models vs schemas.** `db/models` are the tables (what is stored). `schemas/` are the API's JSON (what goes in
and out). Repositories translate between them, so the tables can change without breaking the API.

**Dependency rule:** `api → services → pipeline / llm / documents / db → schemas, core, config`.
A layer only imports from layers to its right. Services raise plain domain errors from `core/errors.py`;
`register_exception_handlers` maps them to HTTP status codes in one place.

More: [architecture](../docs/architecture.md), [pipeline](../docs/pipeline.md), [API](../docs/api.md).
