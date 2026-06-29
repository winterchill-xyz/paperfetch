"""MDPI — a gold open-access publisher. Every article has a free PDF advertised on its
landing page via `citation_pdf_url`, so resolve a 10.3390/* DOI through the scraper."""
from __future__ import annotations

from .._http import DEFAULT_EMAIL
from .landing import scrape_pdf_candidates


def mdpi_pdf_urls(doi: str | None, email: str = DEFAULT_EMAIL) -> list[str]:
    if not doi or not doi.lower().startswith("10.3390/"):
        return []
    # doi.org redirects to the mdpi.com article page, whose citation_pdf_url is the PDF.
    return scrape_pdf_candidates(f"https://doi.org/{doi}", email=email)
