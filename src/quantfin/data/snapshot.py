"""Immutable raw-data snapshots and their manifests.

Layout:
  data/raw/<source>/<snapshot_id>/...         raw files exactly as received (git-ignored)
  data/manifests/<source>_<snapshot_id>.json  provenance record (committed)

A snapshot directory is never modified after its manifest is written. Re-downloading
creates a new snapshot; analysis datasets record which snapshot they were built from.
"""

from __future__ import annotations

import hashlib
import json
import platform
from dataclasses import dataclass, field
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any

from quantfin.paths import MANIFEST_DIR, PROJECT_ROOT, RAW_DIR


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _versions(packages: list[str]) -> dict[str, str]:
    out = {"python": platform.python_version()}
    for p in packages:
        try:
            out[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pass
    return out


@dataclass
class Snapshot:
    source: str
    snapshot_id: str
    root: Path
    started_at_utc: str
    files: list[dict[str, Any]] = field(default_factory=list)

    def path(self, *parts: str) -> Path:
        p = self.root.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def register(self, path: Path, **info: Any) -> None:
        """Record a file written into this snapshot (rows, first/last date, ...)."""
        self.files.append({
            "path": path.relative_to(self.root).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            **info,
        })

    def finalize(self, request: dict[str, Any], notes: list[str] | None = None,
                 packages: list[str] | None = None) -> Path:
        manifest = {
            "source": self.source,
            "snapshot_id": self.snapshot_id,
            "raw_dir": self.root.relative_to(PROJECT_ROOT).as_posix(),
            "started_at_utc": self.started_at_utc,
            "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "request": request,
            "software": _versions(packages or []),
            "notes": notes or [],
            "files": sorted(self.files, key=lambda f: f["path"]),
        }
        MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
        out = MANIFEST_DIR / f"{self.source}_{self.snapshot_id}.json"
        out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return out


def new_snapshot(source: str) -> Snapshot:
    now = datetime.now(timezone.utc)
    sid = now.strftime("%Y%m%dT%H%M%SZ")
    root = RAW_DIR / source / sid
    if root.exists():
        raise FileExistsError(f"Snapshot directory already exists: {root}")
    root.mkdir(parents=True)
    return Snapshot(source, sid, root, now.isoformat(timespec="seconds"))


def load_manifest(source: str, snapshot_id: str | None = None) -> dict[str, Any]:
    """Load a snapshot manifest: the pinned one if given, else the most recent."""
    if snapshot_id:
        path = MANIFEST_DIR / f"{source}_{snapshot_id}.json"
    else:
        candidates = sorted(MANIFEST_DIR.glob(f"{source}_*.json"))
        if not candidates:
            raise FileNotFoundError(f"No manifest for source '{source}'. Run the download step first.")
        path = candidates[-1]
    return json.loads(path.read_text(encoding="utf-8"))


def verify_snapshot(manifest: dict[str, Any]) -> list[str]:
    """Re-hash every raw file; return a list of problems (empty if intact)."""
    root = PROJECT_ROOT / manifest["raw_dir"]
    problems = []
    for f in manifest["files"]:
        p = root / f["path"]
        if not p.is_file():
            problems.append(f"missing: {f['path']}")
        elif sha256_file(p) != f["sha256"]:
            problems.append(f"hash mismatch: {f['path']}")
    return problems
