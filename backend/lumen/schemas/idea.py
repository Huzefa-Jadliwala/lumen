"""Article ideas: angles the two PDFs can support, suggested after the facts are extracted."""

from pydantic import BaseModel, Field

from .usage import TokenTotals


class IdeaDraft(BaseModel):
    """What the model returns per idea (Structured Outputs)."""

    title: str = Field(description="The angle as the editor would type it: one line, max 12 words")
    why: str = Field(description="One sentence naming the concrete receiver need and the sender strength that meet")
    fact_ids: list[str] = Field(description="The fact ids (S.. and R..) that support this angle; at least one of each side")


class IdeaList(BaseModel):  # what the ideas call returns
    ideas: list[IdeaDraft]


class ArticleIdea(IdeaDraft):
    """A stored idea. Only ideas whose fact ids all exist are kept (checked in code)."""

    id: str


class IdeasResponse(BaseModel):
    """Answer of POST /contexts/{id}/ideas: all ideas of the context (new ones last) and the tokens the new ones used."""

    ideas: list[ArticleIdea]
    usage: TokenTotals
