"""Tiny stdlib HTTP helpers shared by the resolvers (keyless, polite-pool aware)."""
from __future__ import annotations

import json
import urllib.request

# A descriptive UA with a contact mailto is the "polite pool" convention the OA
# APIs (Unpaywall/OpenAlex/Crossref) ask for; callers pass their own email.
UA = "paperfetch/0.1 (+https://github.com/winterchill-xyz/paperfetch; mailto:%s)"
DEFAULT_EMAIL = "paperfetch@example.com"


def get(url: str, *, email: str = DEFAULT_EMAIL, timeout: float = 30, accept: str = "*/*",
        max_bytes: int | None = None) -> tuple[bytes, str, str]:
    """Return (body, final_url, content_type). Raises on network error."""
    req = urllib.request.Request(url, headers={"User-Agent": UA % email, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if max_bytes is None:
            body = r.read()
        else:
            chunks, total = [], 0
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total >= max_bytes:
                    break
            body = b"".join(chunks)
        return body, r.geturl(), r.headers.get("Content-Type", "")


def get_json(url: str, *, email: str = DEFAULT_EMAIL, timeout: float = 30):
    """GET + parse JSON, or None on any error (network or parse)."""
    try:
        body, _, _ = get(url, email=email, accept="application/json", timeout=timeout, max_bytes=8_000_000)
        return json.loads(body.decode("utf-8", errors="replace"))
    except Exception:  # noqa: BLE001
        return None
