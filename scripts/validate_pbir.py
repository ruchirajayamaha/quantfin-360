"""Validate a Power BI Project's JSON files against Microsoft's published schemas.

Every JSON file that declares a ``$schema`` URL (report.json, page.json, visual.json,
.platform, ...) is validated against that schema. Schemas are downloaded from
developer.microsoft.com on first use and cached in ``.schema-cache/`` (git-ignored).
Nothing is uploaded.

Usage:
  .venv\\Scripts\\python.exe scripts\\validate_pbir.py <path-to-.Report-or-project-folder>
Exit code 1 if any file fails.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import requests
from jsonschema import Draft7Validator, validators
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".schema-cache"
SKIP_PARTS = {"StaticResources", ".pbi"}  # theme files and local settings are not PBIR definitions


def fetch(uri: str) -> dict:
    CACHE.mkdir(exist_ok=True)
    cached = CACHE / (hashlib.sha256(uri.encode()).hexdigest()[:24] + ".json")
    if cached.is_file():
        return json.loads(cached.read_text(encoding="utf-8"))
    r = requests.get(uri, timeout=30, headers={"User-Agent": "quantfin360-pbir-validator/0.1"})
    r.raise_for_status()
    cached.write_text(r.text, encoding="utf-8")
    return r.json()


def retrieve(uri: str) -> Resource:
    return Resource.from_contents(fetch(uri), default_specification=DRAFT7)


def validate_file(path: Path, registry: Registry) -> list[str]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return ["file starts with a UTF-8 BOM"]
    doc = json.loads(raw.decode("utf-8"))
    uri = doc.get("$schema")
    if not uri:
        return []  # definition.pbir / .pbism / .pbip carry no $schema; checked by Desktop
    schema = fetch(uri)
    cls = validators.validator_for(schema, default=Draft7Validator)
    v = cls(schema, registry=registry)
    return [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
            for e in sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))]


def main(target: str) -> int:
    base = Path(target).resolve()
    files = [p for p in base.rglob("*") if p.is_file()
             and (p.suffix == ".json" or p.name == ".platform")
             and not SKIP_PARTS.intersection(p.parts)]
    registry = Registry(retrieve=retrieve)
    failures = 0
    for p in sorted(files):
        try:
            errors = validate_file(p, registry)
        except Exception as exc:  # malformed JSON, unreachable schema, ...
            errors = [f"{type(exc).__name__}: {exc}"]
        rel = p.relative_to(base)
        if errors:
            failures += 1
            print(f"[FAIL] {rel}")
            for e in errors[:10]:
                print(f"       {e}")
        else:
            print(f"[ OK ] {rel}")
    print(f"{len(files) - failures}/{len(files)} files valid")
    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
