"""Optional web-search resolver via OpenRouter (default `perplexity/sonar`, which does
native web search). Finds the SAME paper on alternative open hosts (author pages,
ResearchGate, repositories, mirrors) when the DOI-based OA locators come up empty.
Requires OPENROUTER_API_KEY; title-verification still guards every result.
"""
from __future__ import annotations

import json
import os
import urllib.request

from .candidates import URL_RE

# Two complementary query angles lift recall (sonar's web results vary run-to-run).
_ANGLES = (
    "",
    "Also specifically check the authors' personal/university homepages, Google Scholar, "
    "ResearchGate, academia.edu, CORE, Zenodo/OSF, and open conference proceedings — list "
    "EVERY alternative mirror as direct PDF links across different domains.",
)


def openrouter_urls(title: str, authors: str = "", source_link: str = "", *, key: str | None = None,
                    model: str = "perplexity/sonar", extra: str = "", timeout: float = 70):
    """One web-search call → (content, set-of-URLs) from the answer + its citations."""
    key = key or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY not set (needed for --search)")
    prompt = (
        "Find DIRECT, openly-downloadable PDF link(s) for this EXACT academic paper.\n"
        f"Title: {title}\nAuthors: {authors}\n"
        f"DOI/publisher page (PAYWALLED — do NOT return this): {source_link}\n\n"
        "The publisher copy is blocked/paywalled, so find the SAME paper hosted ELSEWHERE — on "
        "as MANY DIFFERENT domains as you can. Return ALL direct PDF URLs you find (one per line, "
        "across different hosts): arXiv (https://arxiv.org/pdf/<id>), SSRN, NBER, RePEc, CORE, "
        "Semantic Scholar, OSF/Zenodo/TechRxiv/other preprint servers, ResearchGate, academia.edu, "
        "author/lab homepages, institutional repositories, and mirror copies. They must be THE SAME "
        "paper (same title + authors) — never a different paper. If you find none, reply NONE."
        + (f"\n\n{extra}" if extra else "")
    )
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0}).encode()
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    msg = (d.get("choices") or [{}])[0].get("message", {}) or {}
    content = msg.get("content") or ""
    urls = set(URL_RE.findall(content))
    for c in d.get("citations") or []:
        u = c.get("url_citation", {}).get("url") if isinstance(c, dict) else (c if isinstance(c, str) else None)
        if u:
            urls.add(u)
    for a in msg.get("annotations") or []:
        u = (a.get("url_citation") or {}).get("url")
        if u:
            urls.add(u)
    return content, urls


def search_pdf_urls(title: str, authors: str = "", source_link: str = "", *, key: str | None = None,
                    model: str = "perplexity/sonar") -> list[str]:
    """Merge candidate PDF URLs across the query angles."""
    urls: set[str] = set()
    for angle in _ANGLES:
        try:
            _, u = openrouter_urls(title, authors, source_link, key=key, model=model, extra=angle)
            urls |= u
        except Exception:  # noqa: BLE001
            pass
    return list(urls)
