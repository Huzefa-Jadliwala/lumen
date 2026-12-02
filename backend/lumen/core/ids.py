"""Ids for stored objects."""

import uuid


def new_id(prefix: str) -> str:
    """Short, readable and unique enough for this POC: ctx_3f9a1b2c4d5e, art_..., doc_..."""
    return f"{prefix}_{uuid.uuid4().hex[:12]}"
