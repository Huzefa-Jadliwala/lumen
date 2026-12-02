"""More article ideas for a saved context ("More ideas" button)."""

from sqlalchemy.orm import Session

from ..config import settings
from ..db.repositories import IdeaRepository
from ..llm import LLM, track_usage
from ..pipeline import suggest_ideas
from ..schemas import IdeasResponse
from .contexts import get_context


def more_ideas(llm: LLM, db: Session, context_id: str) -> IdeasResponse:
    """One model call for new ideas (never repeating earlier titles); returns all ideas of the context."""
    ctx = get_context(db, context_id)
    repo = IdeaRepository(db)
    existing = repo.list(context_id)
    with track_usage() as usage:
        drafts = suggest_ideas(llm, ctx, settings.ideas_per_request, existing=[i.title for i in existing])
    repo.add(context_id, drafts)
    return IdeasResponse(ideas=repo.list(context_id), usage=usage)
