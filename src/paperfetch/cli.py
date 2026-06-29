"""`paperfetch` command-line interface."""
from __future__ import annotations

import argparse
import json as _json
import sys

from . import __version__, fetch_paper
from ._http import DEFAULT_EMAIL


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="paperfetch",
        description="Find, download, and verify an open-access academic-paper PDF (legal sources only).",
    )
    ap.add_argument("--doi", help="DOI, e.g. 10.1145/3772326.3774721")
    ap.add_argument("--title", help="Exact paper title (enables title verification + arXiv/web search)")
    ap.add_argument("--authors", help="Author string, e.g. 'A. Smith; B. Lee' (sharpens verification)")
    ap.add_argument("--arxiv", help="arXiv id, e.g. 2502.07868")
    ap.add_argument("--url", help="A landing-page or PDF URL on a known open host")
    ap.add_argument("--out", default="papers", help="Output directory (default: ./papers)")
    ap.add_argument("--email", default=DEFAULT_EMAIL, help="Contact email for the OA APIs' polite pool")
    ap.add_argument("--no-verify", action="store_true", help="Skip the 'is this actually the paper' title check")
    ap.add_argument("--search", action="store_true", help="Also web-search for alt mirrors (needs OPENROUTER_API_KEY)")
    ap.add_argument("--brightdata", action="store_true", help="Optional Web-Unlocker fetch fallback (needs BRIGHTDATA_WU_*)")
    ap.add_argument("--use-sb", action="store_true", help="Optional Scraping-Browser fetch fallback (needs BRIGHTDATA_SB_* + playwright)")
    ap.add_argument("--json", action="store_true", help="Emit the result as JSON")
    ap.add_argument("--version", action="version", version=f"paperfetch {__version__}")
    args = ap.parse_args(argv)

    if not any((args.doi, args.title, args.arxiv, args.url)):
        ap.error("provide at least one of --doi / --title / --arxiv / --url")

    r = fetch_paper(
        doi=args.doi, title=args.title, authors=args.authors, arxiv=args.arxiv, url=args.url,
        out=args.out, email=args.email, verify=not args.no_verify, search=args.search,
        brightdata=args.brightdata, use_sb=args.use_sb,
    )

    if args.json:
        print(_json.dumps({
            "ok": r.ok, "key": r.key, "reason": r.reason, "path": r.path,
            "source_url": r.source_url, "verified": r.verified, "tried": r.tried,
        }, indent=2))
    elif r.ok and r.path:
        print(f"[ok] {r.reason}: {r.path}  (verified={r.verified})  via {r.source_url}")
    elif r.ok:
        print(f"[ok] {r.reason}: {r.key}")
    else:
        print(f"[fail] {r.reason}: {r.key}  (tried {len(r.tried)} url(s))", file=sys.stderr)
        for t in r.tried[:8]:
            print(f"    {t}", file=sys.stderr)
    return 0 if r.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
