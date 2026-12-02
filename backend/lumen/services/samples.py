"""The sample PDF pair, so a first-time user (or a live demo) can start with one click."""

from ..config import settings
from ..core.errors import NotFoundError
from ..schemas import Role


def sample_pdf(role: Role) -> tuple[bytes, str]:
    """(PDF bytes, filename) of the configured sample for this role."""
    path = settings.sample_sender_pdf if role == "sender" else settings.sample_receiver_pdf
    if not path.is_file():
        raise NotFoundError(f"No sample {role} PDF configured")
    return path.read_bytes(), path.name
