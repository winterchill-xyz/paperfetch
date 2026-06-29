"""DOI-based open-access resolvers — the highest-recall, lowest-cost path.

Ask the purpose-built OA locators directly BY DOI (no web-index lag, no wrong-paper
ambiguity): Unpaywall, OpenAlex, Semantic Scholar, Crossref. All keyless — they just
want a contact email (the polite pool). Returns candidate PDF URLs; the pipeline then
fetches + title-verifies before keeping anything.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from .._http import DEFAULT_EMAIL, get_json
from .urls import PDF_RE

_DOI_RE = re.compile(r"10\.\d{4,9}/\S+", re.I)


def doi_of(text: str) -> str | None:
    """Pull a DOI out of a DOI string or a doi.org URL."""
    from urllib.parse import unquote

    m = _DOI_RE.search(unquote(text or ""))
    return m.group(0).rstrip(").,;") if m else None


def unpaywall(doi: str, email: str = DEFAULT_EMAIL) -> list[str]:
    d = get_json(f"https://api.unpaywall.org/v2/{quote(doi)}?email={email}", email=email)
    if not d:
        return []
    return [loc["url_for_pdf"] for loc in [d.get("best_oa_location")] + (d.get("oa_locations") or [])
            if loc and loc.get("url_for_pdf")]


def openalex(doi: str, email: str = DEFAULT_EMAIL) -> list[str]:
    d = get_json(f"https://api.openalex.org/works/doi:{quote(doi)}?mailto={email}", email=email)
    if not d:
        return []
    locs = [d.get("best_oa_location"), d.get("primary_location")] + (d.get("locations") or [])
    return [loc["pdf_url"] for loc in locs if loc and loc.get("pdf_url")]


def semantic_scholar(doi: str, email: str = DEFAULT_EMAIL) -> list[str]:
    d = get_json(
        f"https://api.semanticscholar.org/graph/v1/paper/DOI:{quote(doi)}?fields=openAccessPdf",
        email=email,
    )
    u = (d or {}).get("openAccessPdf") or {}
    return [u["url"]] if u.get("url") else []


def crossref(doi: str, email: str = DEFAULT_EMAIL) -> list[str]:
    d = get_json(f"https://api.crossref.org/works/{quote(doi, safe='')}", email=email)
    if not d:
        return []
    msg = d.get("message") or {}
    out = []
    for link in msg.get("link") or []:
        url = link.get("URL")
        ct = (link.get("content-type") or "").lower()
        if url and ("pdf" in ct or PDF_RE.search(url)):
            out.append(url)
    primary = ((msg.get("resource") or {}).get("primary") or {}).get("URL")
    if primary and PDF_RE.search(primary):
        out.append(primary)
    return out


def oa_pdf_urls(doi: str, email: str = DEFAULT_EMAIL) -> list[str]:
    """All OA PDF URLs for a DOI, aggregated across the four locators."""
    out: list[str] = []
    for fn in (unpaywall, openalex, semantic_scholar, crossref):
        out += fn(doi, email)
    return out
