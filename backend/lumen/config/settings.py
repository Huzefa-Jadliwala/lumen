"""Application settings, read from environment variables or a `.env` file."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Every setting, with its default. The environment variable is the field name in capitals (LLM_MODEL ...)."""

    # The project-root .env is shared with docker compose; backend/.env (optional) overrides it.
    model_config = SettingsConfigDict(env_file=(PROJECT_DIR / ".env", BACKEND_DIR / ".env"), extra="ignore")

    # --- LLM provider. Default: Google Gemini (free tier). ---
    # LiteLLM talks to the provider (llm/litellm_adapter.py); the provider is the model prefix, e.g. gemini/...,
    # vertex_ai/..., azure/..., anthropic/...
    # Set it in .env, never in code. Empty = every route that needs the model answers 503.
    llm_api_key: str = ""
    # For model names without a provider prefix: an OpenAI-compatible endpoint (default: Google Gemini's).
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    # One model for every step keeps the POC simple; it can be split per step later.
    llm_model: str = "gemini-4-hydrogen"
    # Bigger models on a busy free tier can take over a minute per call (gemini-4-hydrogen: 30–80 s seen on 2026-11-26).
    llm_timeout_seconds: float = 120
    # Free tiers often answer 503 "high demand"; the SDK retries with exponential backoff.
    llm_max_retries: int = 5

    # --- Pipeline ---
    # How often the writer may repair an article that breaks template rules or has unsupported claims.
    max_repair_rounds: int = 2
    # A document longer than this (estimated tokens) is read in page-aligned chunks; shorter ones in one call.
    chunk_max_tokens: int = 6000
    # Pages shared by neighbouring chunks, so a fact over a page break is not cut in half.
    chunk_overlap_pages: int = 1
    # How many model calls may run at the same time (chunks, OCR pages). Low, because free tiers limit requests per minute.
    llm_concurrency: int = 3

    # --- Fact selection (long fact lists) ---
    # Above this many facts (both companies together), one call first picks the facts that fit the editor's angle,
    # and the writer, checker and repairs get only those. At or below it, sending every fact is cheaper and safer.
    select_facts_above: int = 40
    # How many facts the selection aims for, and the least it must keep per company (fewer = all facts are used).
    selected_facts_target: int = 25
    selected_facts_min_per_company: int = 8

    # --- Article ideas ---
    # Angles suggested after the facts are extracted, and per "More ideas" click (one model call each time).
    ideas_per_request: int = 4

    # --- Original files (uploaded PDFs, page-1 thumbnails) ---
    # Local folder now; Cloud Storage / S3 in production (another FileStore with the same methods).
    files_dir: Path = BACKEND_DIR / "data" / "files"

    # --- Sample PDFs ("Try with sample PDFs" on the start screen) ---
    sample_sender_pdf: Path = PROJECT_DIR / "samples" / "sender-ml6.pdf"
    sample_receiver_pdf: Path = PROJECT_DIR / "samples" / "receiver-dhl.pdf"

    # --- OCR for scanned pages (no text layer) ---
    # The page is rendered as an image and the model transcribes it. Off = scanned pages are skipped.
    ocr_enabled: bool = True
    # A page with fewer characters than this counts as "no text" (scans often have only a page number).
    ocr_min_chars: int = 20
    # Guard rail: OCR costs one model call per page.
    max_ocr_pages: int = 20
    # Render scale for the page image (1 = 72 dpi).
    ocr_render_scale: float = 2.0
    # OCR calls fail fast: a page the model cannot read is reported as unreadable instead of blocking for minutes.
    # (Seen 2026-11-26: gemini-3.5-flash-lite hung on dense scanned text, every try.)
    ocr_timeout_seconds: float = 45
    ocr_max_retries: int = 1

    # --- Database (SQLAlchemy URL) ---
    # Default: one SQLite file in backend/data/. Postgres in the cloud: postgresql+psycopg://user:pass@host/lumen
    # (plus the psycopg driver); the models, repositories and migrations stay the same.
    database_url: str = f"sqlite:///{BACKEND_DIR / 'data' / 'lumen.db'}"

    # --- Upload guard rails (checked before any model call) ---
    max_pdf_mb: int = 15  # bigger uploads answer 413
    max_pages_per_pdf: int = 60  # longer PDFs answer 422

    # --- HTTP ---
    # Only needed when the UI is hosted on another domain, e.g. ["https://lumen.example.com"].
    cors_origins: list[str] = []
    log_level: str = "INFO"  # DEBUG, INFO, WARNING ...


settings = Settings()
