"""Verification — the differentiator: is this a real PDF, and is it ACTUALLY this paper?

A web/OA search for a paper often surfaces plausible-but-WRONG open PDFs (different
papers on the same topic). Storing a valid-but-wrong PDF is worse than missing, so
`title_matches` confirms the extracted text really is the requested paper before we
keep it.
"""
from __future__ import annotations

import re

_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def slugify(text: str, limit: int = 120) -> str:
    t = _SAFE.sub("_", (text or "").strip()).strip("._-")
    return (t[:limit].strip("._-")) or "paper"


def pdf_text(data: bytes, pages: int = 3) -> str:
    """Extract text from the first `pages` pages (pymupdf). '' if unreadable."""
    try:
        import fitz  # pymupdf

        doc = fitz.open(stream=data, filetype="pdf")
        out = []
        for i, page in enumerate(doc):
            if i >= pages:
                break
            out.append(page.get_text())
        doc.close()
        return "\n".join(out)
    except Exception:  # noqa: BLE001
        return ""


def _alnum(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def _words(s: str) -> list[str]:
    return [w for w in re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower()).split() if len(w) >= 4]


def title_matches(text: str, title: str, authors: str | None = None) -> tuple[bool, str]:
    """True iff `text` is actually THIS paper. Strong signal: the title as a contiguous
    alphanumeric run appears. Fallback: >=85% of title tokens present AND an author
    surname present (guards generic multi-keyword titles from false positives)."""
    if not text:
        return False, "no_extractable_text"
    atext, atitle = _alnum(text), _alnum(title)
    if len(atitle) >= 12 and atitle in atext:
        return True, "exact_title_substring"
    toks = set(_words(title))
    words = set(re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split())
    frac = (sum(1 for t in toks if t in words) / len(toks)) if toks else 0.0
    surnames = _words(authors) if authors else []
    author_ok = any(s in words for s in surnames) if surnames else False
    if frac >= 0.85 and author_ok:
        return True, f"title_frac={frac:.2f}+author"
    return False, f"no_match(frac={frac:.2f},author={author_ok})"
