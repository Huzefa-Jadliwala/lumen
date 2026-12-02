"""Tables. Importing this package registers every table on Base.metadata (Alembic reads it from there).

documents      one uploaded PDF: role, filename, company, the text of each page, how it was read
facts          the fact sheet entries of a document (S1.. / R1..), each with exact quote and page
contexts       one sender document + one receiver document; articles are written from it
article_ideas  suggested angles per context, each grounded in fact ids
articles       one article with its sources, quality report and token count (stored as JSON)
"""

from .article import ArticleModel
from .context import ContextModel
from .document import DocumentModel
from .fact import FactModel
from .idea import ArticleIdeaModel

__all__ = [
    "ArticleIdeaModel",
    "ArticleModel",
    "ContextModel",
    "DocumentModel",
    "FactModel",
]
