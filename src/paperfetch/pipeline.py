"""The orchestrator: resolve candidate open PDF URLs (legal order) -> fetch -> VERIFY
-> store. The first candidate that is a real PDF (and, when a title is given, is
confirmed to BE that paper) wins.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ._http import DEFAULT_EMAIL
from .candidates import candidates
from .fetch import fetch_pdf
from .resolvers import arxiv as arxiv_res
from .resolvers import landing, mdpi, oa, pmc
from .resolvers import urls as url_res
from .store import LocalStore, Storage
from .verify import pdf_text, slugify, title_matches


@dataclass
class Result:
    ok: bool
    key: str
    path: str | None = None
    source_url: str | None = None
    verified: bool = False
    reason: str = ""
    tried: list = field(default_factory=list)


def resolve_candidates(*, doi=None, title=None, arxiv=None, url=None, email=DEFAULT_EMAIL,
                       search=False, search_key=None, search_model="perplexity/sonar",
                       authors=None) -> list[str]:
    """Build the prioritised candidate-URL list in LEGAL order."""
    cands: list[str] = []
    if arxiv:
        cands.append(f"https://arxiv.org/pdf/{arxiv}")
    if url:
        cands += url_res.direct_pdf_urls(url)
        cands += pmc.pmc_pdf_urls(url, email)
    doi = doi or (url_res.doi_from_url(url) if url else None) or (oa.doi_of(url) if url else None)
    if doi:
        cands += oa.oa_pdf_urls(doi, email)
        cands += mdpi.mdpi_pdf_urls(doi, email)
    if title:
        cands += arxiv_res.arxiv_by_title(title, email)
    if url and not url_res.PDF_RE.search(url):
        cands += landing.scrape_pdf_candidates(url, email=email)
    if search and title:
        from . import search as search_mod

        src = url or (f"https://doi.org/{doi}" if doi else "")
        cands += search_mod.search_pdf_urls(title, authors or "", src, key=search_key, model=search_model)
    return candidates(cands)


def fetch_paper(*, doi: str | None = None, title: str | None = None, authors: str | None = None,
                arxiv: str | None = None, url: str | None = None, out="papers", storage: Storage | None = None,
                email: str = DEFAULT_EMAIL, verify: bool = True, search: bool = False, search_key=None,
                search_model: str = "perplexity/sonar", brightdata: bool = False, use_sb: bool = False,
                timeout: float = 45) -> Result:
    """Find + download + verify the open PDF for a paper. Identify it by any of `doi`,
    `arxiv`, `url`, or `title`. With a `title`, the downloaded PDF must be confirmed to BE
    that paper (unless `verify=False`), so a wrong open PDF is never kept."""
    if not any((doi, title, arxiv, url)):
        raise ValueError("provide at least one of: doi, title, arxiv, url")
    key = doi or (f"arxiv:{arxiv}" if arxiv else None) or url or slugify(title or "paper")
    storage = storage or LocalStore(out)
    if storage.has(key):
        return Result(ok=True, key=key, reason="already_stored")

    cands = resolve_candidates(doi=doi, title=title, arxiv=arxiv, url=url, email=email,
                               search=search, search_key=search_key, search_model=search_model, authors=authors)
    tried: list[str] = []
    for u in cands:
        data, why = fetch_pdf(u, timeout, brightdata=brightdata, use_sb=use_sb)
        if not data:
            tried.append(f"{u} -> {why}")
            continue
        verified = False
        if verify and title:
            ok, mwhy = title_matches(pdf_text(data), title, authors)
            if not ok:
                tried.append(f"{u} -> wrong_paper({mwhy})")
                continue
            verified = True
        meta = {"title": title, "authors": authors, "doi": doi, "url": u, "verified": verified, "source": "paperfetch"}
        path = storage.save(key, data, meta)
        return Result(ok=True, key=key, path=path, source_url=u, verified=verified, reason="stored", tried=tried)

    storage.record_failure(key, "not_found")
    return Result(ok=False, key=key, reason="not_found", tried=tried)
