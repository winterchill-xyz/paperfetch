"""arXiv title search — finds the preprint directly, with no web-index dependency."""
from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET

from .._http import DEFAULT_EMAIL, get


def arxiv_by_title(title: str, email: str = DEFAULT_EMAIL) -> list[str]:
    """Search arXiv by title; return /pdf/ URLs for the top hits (title-verified later)."""
    q = urllib.parse.quote(f'ti:"{title[:200]}"')
    try:
        body, _, _ = get(
            f"http://export.arxiv.org/api/query?search_query={q}&max_results=5",
            email=email, accept="application/atom+xml",
        )
        root = ET.fromstring(body)
    except Exception:  # noqa: BLE001
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in root.findall("a:entry", ns):
        idu = e.findtext("a:id", default="", namespaces=ns) or ""
        m = re.search(r"abs/([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", idu)
        if m:
            out.append(f"https://arxiv.org/pdf/{m.group(1)}")
    return out
