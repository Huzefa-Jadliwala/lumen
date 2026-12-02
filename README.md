# Lumen

**Lumen brings the right facts to light.** It turns two company PDFs into a B2B newsletter article in which
every claim can be traced back to the PDFs.

A proof of concept for a B2B marketing agency that wants to show that GenAI can
write personalised newsletter articles: a **sender** company addresses a **receiver** company, based only on one
PDF about each.

```
 sender.pdf ─┐                                                                  ┌─> article JSON (agency template)
             ├─> facts with exact quotes ─> writer ─> template + fact checks ─> repair ─┤
receiver.pdf ┘                                                                  └─> quality report + PDF
```

For the editor it is four steps: **1 Upload PDFs → 2 Review facts → 3 Pick an idea → 4 Get the article**, where every
sentence links to its facts and the quote highlighted in the original PDF. Live demo: https://lumen.zavex.in
(login required).

## What is in this repository

| Folder | What | Tech |
|---|---|---|
| [`backend/`](backend/README.md) | REST API and the GenAI pipeline | Python 3.12, FastAPI, Pydantic, LiteLLM, SQLAlchemy + Alembic, pypdf, pypdfium2, reportlab |
| [`frontend/`](frontend/README.md) | Web app (the "Lumen" agent: upload, review facts, pick an idea, the article with its evidence) | React 19, TypeScript, Vite, Tailwind CSS 4, pdf.js, React Flow |
| [`docs/`](docs/) | Architecture, pipeline, API, configuration, development, deployment | Markdown |
| `samples/` | Example input PDFs (not committed) | |
| `scripts/` | Helper scripts (e.g. `set-key.sh`: API key from the clipboard into `.env`) | bash |
| `deploy/` | Deploys the demo to one Google Cloud VM (`deploy.sh`) | bash, Caddy |
| `docker-compose.yml` | Runs both parts together | Docker |

## Quick start

You need Python 3.12, Node 22 and an API key for an OpenAI-compatible model (Google Gemini's free tier works).

```bash
cp .env.example .env              # then put your key in LLM_API_KEY

# backend  ->  http://localhost:8000/api/docs
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn lumen.main:app --reload

# frontend (second terminal)  ->  http://localhost:5173
cd frontend
npm install
npm run dev
```

Or everything in Docker: `docker compose up --build`, then open http://localhost:8080 (another port:
`LUMEN_PORT=8081 docker compose up --build`).

Tests need no API key (they use a fake model): `cd backend && .venv/bin/python -m pytest`

## Documentation

| Document | Read it to learn |
|---|---|
| [Architecture](docs/architecture.md) | How the parts fit together, the backend layers, the frontend structure |
| [GenAI pipeline](docs/pipeline.md) | How an article is made and checked, and why it is built this way |
| [API reference](docs/api.md) | Every endpoint with request, response and error codes |
| [Configuration](docs/configuration.md) | All environment variables |
| [Development](docs/development.md) | Running, testing, linting, adding a new endpoint or page |
| [Deployment](docs/deployment.md) | Docker, the demo VM, and the proposed cloud architecture |

## Main ideas in one minute

- **Facts first, then writing.** The model first extracts numbered facts, each with an exact quote and page. Code
  throws away any fact whose quote is not really in the PDF. The writer only sees these facts.
- **Check in code what code can check.** Word counts and paragraph counts are counted in Python, not by the model.
- **An independent fact checker** labels every sentence supported / unsupported / no factual claim, and **hard rules
  in code** decide the edge cases: every sentence must be rated, a number always needs a source, writer and checker
  must agree. A targeted repair loop fixes problems (max 2 rounds). Anything still wrong is shown to the editor as
  "needs review" (and a DRAFT watermark on the PDF), never hidden.
- **Tokens are counted.** Every model call adds to its request, so each article shows its tokens and AI calls.
- **Provider-neutral.** One `LLM` interface, implemented with LiteLLM (100+ providers: Gemini, Vertex AI, Azure
  OpenAI, Anthropic, Bedrock, Ollama …). Changing provider is a `.env` change.

## POC limits

PDFs must be in English; scanned pages are read by OCR. Data lives in a database (SQLite file
`backend/data/lumen.db` by default, Postgres via `DATABASE_URL`); delete the file to start fresh. The app has no
users or login (the demo VM puts one shared login in front of it). A human editor reviews every article before it
is sent. See [Architecture](docs/architecture.md#poc-limits-and-next-steps) for what changes in production.
