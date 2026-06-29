"""paperfetch — find, download, and VERIFY open-access academic-paper PDFs, legally.

    from paperfetch import fetch_paper
    r = fetch_paper(doi="10.1145/3772326.3774721", title="…", out="papers")
    if r.ok: print(r.path, "verified=", r.verified)
"""
from .pipeline import Result, fetch_paper, resolve_candidates
from .store import LocalStore, Storage
from .verify import pdf_text, title_matches

__version__ = "0.1.0"
__all__ = [
    "fetch_paper", "resolve_candidates", "Result",
    "Storage", "LocalStore",
    "title_matches", "pdf_text",
    "__version__",
]
