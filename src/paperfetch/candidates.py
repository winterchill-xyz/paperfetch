"""Prioritise + dedupe candidate PDF URLs, and drop known paywalled-publisher hosts."""
from __future__ import annotations

import re

# Publisher hosts that gate the PDF behind a paywall — never worth fetching directly
# (we want the OPEN copy elsewhere). doi.org resolves to the publisher, so it's here too.
_PAYWALL = (
    "ieeexplore.ieee.org", "onlinelibrary.wiley.com", "sciencedirect.com", "link.springer.com",
    "tandfonline.com", "sagepub.com", "journals.sagepub.com", "dl.acm.org", "doi.org", "/doi/",
)
# Hosts that usually serve an open PDF — nudge these up the try-order.
_PREFER = (".edu", "ac.uk", "repec", "core.ac.uk", "ssrn", "researchgate", "semanticscholar",
           "repository", "eprint", "ojs", "nber.org", "zenodo", "osf.io")
_ARXIV_RE = re.compile(r"arxiv\.org/(?:abs|pdf|html)/([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", re.I)
URL_RE = re.compile(r"https?://[^\s)>\]\"']+")


def candidates(urls, limit: int = 12) -> list[str]:
    """Clean, canonicalise (arXiv abs/html -> pdf), drop paywall hosts, dedupe, and
    sort so direct-PDF / arXiv / preferred-OA hosts are tried first."""
    out = []
    for u in urls:
        u = u.rstrip(".,);]'\"")
        if any(p in u for p in _PAYWALL):
            continue
        m = _ARXIV_RE.search(u)
        if m:
            u = f"https://arxiv.org/pdf/{m.group(1)}"
        out.append(u)
    seen: set[str] = set()
    uniq = [x for x in out if not (x in seen or seen.add(x))]

    def score(u: str) -> int:
        s = 0
        lu = u.lower()
        if lu.endswith(".pdf") or "/pdf/" in lu:
            s -= 3
        if "arxiv.org" in lu:
            s -= 1
        if any(k in lu for k in _PREFER):
            s -= 1
        return s

    uniq.sort(key=score)
    return uniq[:limit]
