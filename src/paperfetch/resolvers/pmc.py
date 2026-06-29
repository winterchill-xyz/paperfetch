"""Europe PMC / PubMed Central — free full-text PDFs for biomedical papers."""
from __future__ import annotations

import re

from .._http import DEFAULT_EMAIL, get_json

_PMID_RE = re.compile(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", re.I)


def pmid_of(source: str) -> str | None:
    m = _PMID_RE.search(source or "")
    return m.group(1) if m else None


def pmcid_for_pmid(pmid: str, email: str = DEFAULT_EMAIL) -> str | None:
    """pubmed -> pmc link via NCBI E-utilities; returns the PMCID (digits) or None."""
    data = get_json(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/elink.fcgi"
        f"?dbfrom=pubmed&db=pmc&id={pmid}&retmode=json",
        email=email,
    )
    if not data:
        return None
    for linkset in data.get("linksets", []):
        for linksetdb in linkset.get("linksetdbs", []):
            if linksetdb.get("dbto") == "pmc" and linksetdb.get("links"):
                return str(linksetdb["links"][0])
    return None


def pdf_url_for_pmcid(pmcid: str, email: str = DEFAULT_EMAIL) -> str | None:
    """Europe PMC REST: resolve a PMCID to a direct PDF URL, if free full text exists."""
    data = get_json(
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
        f"?query=PMCID:PMC{pmcid}&format=json&resultType=core",
        email=email,
    )
    if not data:
        return None
    for result in data.get("resultList", {}).get("result", []) or []:
        for entry in result.get("fullTextUrlList", {}).get("fullTextUrl", []) or []:
            if entry.get("documentStyle") == "pdf" and entry.get("url"):
                return entry["url"]
    return None


def pmc_pdf_urls(source: str, email: str = DEFAULT_EMAIL) -> list[str]:
    """For a pubmed.ncbi.nlm.nih.gov/<pmid> link, return the Europe PMC PDF URL if any."""
    pmid = pmid_of(source)
    if not pmid:
        return []
    pmcid = pmcid_for_pmid(pmid, email)
    if not pmcid:
        return []
    url = pdf_url_for_pmcid(pmcid, email)
    return [url] if url else []
