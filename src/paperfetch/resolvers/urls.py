"""Direct-URL resolvers: construct a PDF URL straight from a known open host's page URL."""
from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlparse

PDF_RE = re.compile(r"\.pdf(?:$|[?#])", re.I)
ARXIV_ID_RE = re.compile(r"(?P<id>\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+/\d{7}(?:v\d+)?)")


def is_pdf(content_type: str, first_bytes: bytes) -> bool:
    return "application/pdf" in (content_type or "").lower() or first_bytes.startswith(b"%PDF")


def doi_from_url(url: str) -> str | None:
    """Extract a DOI from a doi.org URL (None if not a doi.org link)."""
    parsed = urlparse(url)
    if parsed.netloc.lower() not in {"doi.org", "www.doi.org", "dx.doi.org"}:
        return None
    doi = unquote(parsed.path.lstrip("/"))
    return doi or None


def arxiv_pdf_url(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.netloc.lower() not in {"arxiv.org", "www.arxiv.org"}:
        return None
    match = ARXIV_ID_RE.search(parsed.path)
    return f"https://arxiv.org/pdf/{match.group('id')}" if match else None


def openreview_pdf_url(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.netloc.lower() != "openreview.net":
        return None
    paper_id = parse_qs(parsed.query).get("id", [None])[0]
    return f"https://openreview.net/pdf?id={paper_id}" if paper_id else None


def acl_pdf_url(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.netloc.lower() not in {"aclanthology.org", "www.aclweb.org"}:
        return None
    return url if PDF_RE.search(url) else url.rstrip("/") + ".pdf"


def aaai_pdf_url(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.netloc.lower() not in {"ojs.aaai.org", "aaai.org", "www.aaai.org"}:
        return None
    if PDF_RE.search(url):
        return url
    if "/article/view/" in parsed.path:
        return url.replace("/article/view/", "/article/download/")
    return None


_DIRECT = (arxiv_pdf_url, openreview_pdf_url, acl_pdf_url, aaai_pdf_url)


def direct_pdf_urls(url: str) -> list[str]:
    """All direct-PDF URLs derivable from a known open host's page URL."""
    out = [r(url) for r in _DIRECT]
    if PDF_RE.search(url):
        out.append(url)
    return [u for u in out if u]
