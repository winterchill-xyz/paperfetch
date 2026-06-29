"""Pluggable storage. The library never assumes a DB or cloud — the default `LocalStore`
writes PDFs to a directory and keeps a JSON manifest. Implement `Storage` to plug in S3,
a database, an HTTP sink, etc.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Protocol, runtime_checkable

from .verify import slugify


@runtime_checkable
class Storage(Protocol):
    def has(self, key: str) -> bool: ...
    def save(self, key: str, data: bytes, meta: dict) -> str: ...
    def record_failure(self, key: str, reason: str) -> None: ...


class LocalStore:
    """Save PDFs to `out_dir/<slug>.pdf` + an `out_dir/manifest.json` index keyed by `key`."""

    def __init__(self, out_dir: str | Path = "papers"):
        self.dir = Path(out_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.dir / "manifest.json"

    def _load(self) -> dict:
        try:
            return json.loads(self.manifest_path.read_text())
        except Exception:  # noqa: BLE001
            return {}

    def _flush(self, m: dict) -> None:
        self.manifest_path.write_text(json.dumps(m, indent=2, sort_keys=True))

    def has(self, key: str) -> bool:
        e = self._load().get(key)
        return bool(e and e.get("status") == "stored" and e.get("path") and (self.dir / Path(e["path"]).name).exists())

    def save(self, key: str, data: bytes, meta: dict) -> str:
        fname = f"{slugify(key)}.pdf"
        path = self.dir / fname
        path.write_bytes(data)
        m = self._load()
        m[key] = {
            "status": "stored",
            "path": fname,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            **{k: v for k, v in meta.items() if v is not None},
        }
        self._flush(m)
        return str(path)

    def record_failure(self, key: str, reason: str) -> None:
        m = self._load()
        if (m.get(key) or {}).get("status") == "stored":
            return
        m[key] = {"status": "failed", "reason": reason}
        self._flush(m)
