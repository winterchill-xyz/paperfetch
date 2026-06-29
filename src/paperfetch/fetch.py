"""PDF fetching — browser-TLS direct fetch, with optional BrightData fallbacks.

Most legitimately-open PDFs (arXiv, repositories, author pages, gold-OA publishers)
download with `_direct_fetch` alone. The BrightData fallbacks are OPTIONAL and only
exist to fetch an *already-open* PDF past anti-bot/Cloudflare on a host that serves
it openly — never to bypass a paywall. They no-op gracefully without creds.
"""
from __future__ import annotations

import os

MAX_BYTES = 80 * 1024 * 1024
_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"


def _direct_fetch(url: str, timeout: float) -> tuple[bytes | None, str]:
    """curl_cffi (browser TLS) then plain urllib. Most open mirrors need nothing more."""
    first = ""
    try:
        from curl_cffi import requests as creq

        r = creq.get(url, impersonate="safari", timeout=timeout, allow_redirects=True)
        data = r.content or b""
        if r.status_code == 200 and data[:5] == b"%PDF-":
            return data, "ok"
        first = f"curl_cffi status={r.status_code} ct={r.headers.get('content-type', '')[:40]}"
    except Exception as exc:  # noqa: BLE001
        first = f"curl_cffi {type(exc).__name__}"
    try:
        from urllib.request import Request, urlopen

        req = Request(url, headers={"User-Agent": _UA, "Accept": "application/pdf,*/*"})
        with urlopen(req, timeout=timeout) as resp:
            data = resp.read(MAX_BYTES)
        if data[:5] == b"%PDF-":
            return data, "ok"
        return None, f"not_pdf (urllib ok but no %PDF; {first})"
    except Exception as exc:  # noqa: BLE001
        return None, f"{type(exc).__name__}; {first}"


def _via_brightdata(url: str, timeout: float) -> tuple[bytes | None, str]:
    """Fetch through the BrightData Web Unlocker proxy. Needs BRIGHTDATA_WU_* env
    (else a no-op). NOTE: Web Unlocker often 502s on direct PDF *binaries* (it's built
    to unlock HTML) — the Scraping Browser fallback is usually the better bet."""
    u, p = os.environ.get("BRIGHTDATA_WU_USERNAME"), os.environ.get("BRIGHTDATA_WU_PASSWORD")
    h, port = os.environ.get("BRIGHTDATA_WU_HOST"), os.environ.get("BRIGHTDATA_WU_PORT")
    if not all((u, p, h, port)):
        return None, "no_brightdata_wu"
    proxy = f"http://{u}:{p}@{h}:{port}"
    try:
        from curl_cffi import requests as creq

        r = creq.get(
            url, impersonate="chrome", timeout=max(timeout, 90),
            proxies={"http": proxy, "https": proxy}, verify=False, allow_redirects=True,
        )
        data = r.content or b""
        if r.status_code == 200 and data[:5] == b"%PDF-":
            return data, "ok_brightdata"
        return None, f"brightdata status={r.status_code}"
    except Exception as exc:  # noqa: BLE001
        return None, f"brightdata {type(exc).__name__}"


def _via_scraping_browser(url: str, timeout: float) -> tuple[bytes | None, str]:
    """Fetch through the BrightData Scraping Browser (a real headless Chromium over CDP
    that auto-solves challenges). Needs BRIGHTDATA_SB_* env + the `playwright` extra.
    Best-effort: some hosts still 403 the SB datacenter IP — graceful None then."""
    u, p = os.environ.get("BRIGHTDATA_SB_USERNAME"), os.environ.get("BRIGHTDATA_SB_PASSWORD")
    if not (u and p):
        return None, "no_brightdata_sb"
    ep = os.environ.get("BRIGHTDATA_SB_ENDPOINT") or f"wss://{u}:{p}@brd.superproxy.io:9222"
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(ep, timeout=120000)
            try:
                ctx = browser.contexts[0] if browser.contexts else browser.new_context()
                page = ctx.new_page()
                resp = page.goto(url, timeout=int(max(timeout, 120) * 1000), wait_until="commit")
                body = resp.body() if resp else b""
                if body[:5] == b"%PDF-":
                    return body, "ok_sb"
                page.wait_for_timeout(8000)  # give SB time to clear a challenge
                r2 = ctx.request.get(url, timeout=120000)
                body = r2.body()
                if body[:5] == b"%PDF-":
                    return body, "ok_sb"
                return None, f"sb status={getattr(r2, 'status', '?')}"
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001
        return None, f"sb {type(exc).__name__}"


def fetch_pdf(url: str, timeout: float = 45, *, brightdata: bool = False, use_sb: bool = False) -> tuple[bytes | None, str]:
    """Download `url`; return (pdf_bytes, reason) or (None, reason). The BrightData
    paths are opt-in (`brightdata` = Web Unlocker, `use_sb` = Scraping Browser) and
    no-op without their respective creds."""
    data, why = _direct_fetch(url, timeout)
    if data:
        return data, why
    parts = [why]
    if brightdata:
        bd, bwhy = _via_brightdata(url, timeout)
        if bd:
            return bd, bwhy
        if bwhy != "no_brightdata_wu":
            parts.append(bwhy)
    if use_sb:
        sb, swhy = _via_scraping_browser(url, timeout)
        if sb:
            return sb, swhy
        if swhy != "no_brightdata_sb":
            parts.append(swhy)
    return None, "; ".join(parts)
