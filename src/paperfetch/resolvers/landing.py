"""Landing-page scrape — the `citation_pdf_url` meta tag (+ PDF-link heuristics).

Publishers/repositories that follow the Highwire/Google-Scholar convention advertise
the open PDF in a `<meta name="citation_pdf_url">`. bs4 is used when available; a regex
fallback keeps it working without the [scrape] extra.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from .._http import DEFAULT_EMAIL, get
from .urls import PDF_RE, is_pdf

try:
    from bs4 import BeautifulSoup
except ModuleNotFoundError:  # pragma: no cover
    BeautifulSoup = None

_META_NAMES = {"citation_pdf_url", "bepress_citation_pdf_url", "eprints.document_url"}


def scrape_pdf_candidates(url: str, *, email: str = DEFAULT_EMAIL, timeout: float = 30) -> list[str]:
    """Fetch a landing page and return candidate PDF URLs (the page itself if it IS a
    PDF; else the citation_pdf_url meta + any PDF/download links)."""
    try:
        body, final_url, content_type = get(
            url, email=email, timeout=timeout,
            accept="text/html,application/xhtml+xml,application/pdf,*/*", max_bytes=4_000_000,
        )
    except Exception:  # noqa: BLE001
        return []
    if is_pdf(content_type, body[:8]):
        return [final_url]
    if "html" not in content_type.lower() and b"<html" not in body[:2048].lower():
        return []

    out: list[str] = []
    if BeautifulSoup:
        soup = BeautifulSoup(body, "html.parser")
        for tag in soup.find_all("meta"):
            key = (tag.get("name") or tag.get("property") or "").strip().lower()
            value = tag.get("content")
            if key in _META_NAMES and value:
                out.append(urljoin(final_url, value))
        for link in soup.find_all("a", href=True):
            href = link["href"].strip()
            label = " ".join(link.get_text(" ", strip=True).lower().split())
            lowered = href.lower()
            if PDF_RE.search(href) or "/download/" in lowered or "pdf" in label or "download" in label:
                out.append(urljoin(final_url, href))
    else:
        text = body.decode("utf-8", errors="replace")
        for m in re.finditer(
            r'<meta[^>]+(?:name|property)=["\'](?:citation_pdf_url|bepress_citation_pdf_url|eprints.document_url)["\'][^>]+content=["\']([^"\']+)["\']',
            text, re.I,
        ):
            out.append(urljoin(final_url, m.group(1)))
        for m in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', text, re.I | re.S):
            href, label = m.group(1), re.sub(r"<[^>]+>", " ", m.group(2)).strip().lower()
            lowered = href.lower()
            if PDF_RE.search(href) or "/download/" in lowered or "pdf" in label or "download" in label:
                out.append(urljoin(final_url, href))
    return out[:12]
