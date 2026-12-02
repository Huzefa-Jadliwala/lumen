# Configuration

All settings are environment variables (case-insensitive). Locally they come from `.env` in the project root
(shared with Docker Compose); an optional `backend/.env` overrides it. Start from `.env.example`.
Defined in [`backend/lumen/config/settings.py`](../backend/lumen/config/settings.py).

| Variable | Default | Meaning |
|---|---|---|
| `LLM_API_KEY` | *(empty)* | Key for the model provider. Without it, AI endpoints return 503. |
| `LLM_BASE_URL` | Gemini OpenAI-compatible endpoint | For a model name without provider prefix: the OpenAI-compatible base URL. Also for self-hosted endpoints |
| `LLM_MODEL` | `gemini-4-hydrogen` | Model used for every step |
| `LLM_TIMEOUT_SECONDS` | `120` | Timeout per call (bigger free-tier models can take over a minute) |
| `LLM_MAX_RETRIES` | `5` | SDK retries with backoff (free tiers often answer 503 "high demand") |
| `MAX_REPAIR_ROUNDS` | `2` | Repair rounds after the first draft |
| `SELECT_FACTS_ABOVE` | `40` | Above this many facts (both companies), one call first picks the facts for the angle |
| `SELECTED_FACTS_TARGET` | `25` | How many facts that selection aims for |
| `SELECTED_FACTS_MIN_PER_COMPANY` | `8` | Fewer from one company = the writer gets every fact |
| `IDEAS_PER_REQUEST` | `4` | Article ideas suggested after an upload and per "More ideas" (one model call each) |
| `FILES_DIR` | `backend/data/files` | Where original PDFs and thumbnails are kept (production: Cloud Storage) |
| `SAMPLE_SENDER_PDF`, `SAMPLE_RECEIVER_PDF` | `samples/sender-ml6.pdf`, `samples/receiver-dhl.pdf` | The pair behind "Try with sample PDFs" |
| `CHUNK_MAX_TOKENS` | `6000` | A document bigger than this (estimated tokens) is read in page-aligned chunks |
| `CHUNK_OVERLAP_PAGES` | `1` | Pages shared by neighbouring chunks |
| `LLM_CONCURRENCY` | `3` | Model calls at the same time (chunks, OCR pages); keep low on free tiers |
| `OCR_ENABLED` | `true` | Read pages without a text layer (scans) with the model |
| `OCR_MIN_CHARS` | `20` | A page with less text than this counts as scanned |
| `MAX_OCR_PAGES` | `20` | Scanned pages per PDF that OCR may read (checked before any call) |
| `OCR_RENDER_SCALE` | `2.0` | Page image size for OCR (1 = 72 dpi) |
| `OCR_TIMEOUT_SECONDS` | `45` | Timeout per OCR call; a failed page is reported as unreadable |
| `OCR_MAX_RETRIES` | `1` | Retries per OCR call |
| `DATABASE_URL` | `sqlite:///…/backend/data/lumen.db` | SQLAlchemy URL. Postgres: `postgresql+psycopg://user:pass@host/lumen` (add the `psycopg` driver). Delete the SQLite file to start fresh |
| `MAX_PDF_MB` | `15` | Max PDF size |
| `MAX_PAGES_PER_PDF` | `60` | Max pages per PDF |
| `CORS_ORIGINS` | `[]` | JSON list, only if the UI is on another domain, e.g. `["https://lumen.example.com"]` |
| `LOG_LEVEL` | `INFO` | Python log level |

Frontend (dev only): `LUMEN_API_URL` sets where Vite forwards `/api` (default `http://localhost:8000`).

## Providers

The pipeline only talks to the `LLM` interface (`backend/lumen/llm/base.py`). Behind it sits one adapter,
[LiteLLM](https://github.com/BerriAI/litellm) (MIT), which gives one call style for 100+ providers, so changing
provider is a `.env` change, never a code change. The provider is the prefix of `LLM_MODEL`; `LLM_API_KEY` is that provider's key:

| `LLM_MODEL` | Goes to |
|---|---|
| `gemini-3.5-flash-lite` (no prefix) | `LLM_BASE_URL` as an OpenAI-compatible model (how existing `.env` files keep working) |
| `gemini/<model>` | Google AI Studio, native API |
| `vertex_ai/<model>` | Vertex AI (production; EU region) |
| `azure/<deployment>` | Azure OpenAI (`LLM_BASE_URL` = the Azure endpoint) |
| `openai/<model>`, `anthropic/<model>`, `groq/<model>`, `ollama/<model>` | that provider |

Settings a provider does not support (e.g. `temperature` on some Gemini models) are left out (`drop_params`), not an
error. Tested live on 2026-11-27 with `gemini-3.5-flash-lite` both without prefix and as `gemini/…` (text and image).

A model name without a prefix works with any OpenAI-compatible `LLM_BASE_URL`, e.g.
`https://api.openai.com/v1`, `https://api.groq.com/openai/v1` or `http://localhost:11434/v1` (Ollama).

The model must support Structured Outputs (JSON schema response format) and, for OCR, image input.

## Secrets

`.env` is git-ignored and Docker-ignored. `scripts/set-key.sh` writes a key from the clipboard into `.env`
without printing it. In the cloud, keys come from a secret manager (see [deployment](deployment.md)).
