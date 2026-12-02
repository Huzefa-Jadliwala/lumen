"""Tokens and model calls of one request."""

from pydantic import BaseModel, computed_field


class TokenTotals(BaseModel):
    """Counted by llm/usage.py while one request runs; returned with every context, article and idea batch."""

    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    @computed_field
    @property
    def total_tokens(self) -> int:
        """Input plus output tokens."""
        return self.input_tokens + self.output_tokens
