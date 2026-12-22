"""FRED / ALFRED macroeconomic data via the official API (free key required).

For each series three raw JSON payloads are stored as received:
  meta/<ID>.json            series metadata (title, units, frequency, notes, copyright)
  latest/<ID>.json          latest-vintage observations (output_type=1)
  first_release/<ID>.json   initial-release values with their publication dates
                            (output_type=4, realtime 1776-07-04..9999-12-31) for
                            series published with a lag and revised later.

The API key is read from the FRED_API_KEY environment variable and is never written
to disk, printed or stored in manifests.
"""

from __future__ import annotations

import json
import os
import time

import pandas as pd
import requests

from quantfin.data.snapshot import Snapshot, new_snapshot

API = "https://api.stlouisfed.org/fred"
USER_AGENT = "quantfin360-research/0.1"


class FredKeyMissing(RuntimeError):
    pass


def _key() -> str:
    key = os.environ.get("FRED_API_KEY", "").strip()
    if not key:
        raise FredKeyMissing("FRED_API_KEY is not set. Add it to .env (local) or Colab secrets.")
    return key


def _get(endpoint: str, params: dict, retries: int = 4) -> dict:
    params = {**params, "api_key": _key(), "file_type": "json"}
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(f"{API}/{endpoint}", params=params, timeout=60,
                             headers={"User-Agent": USER_AGENT})
        except requests.RequestException as exc:
            err = f"{type(exc).__name__}"
        else:
            if r.status_code == 200:
                return r.json()
            # Never include r.url: it contains the API key.
            try:
                message = r.json().get("error_message", "")
            except ValueError:
                message = ""
            err = f"HTTP {r.status_code}: {message}"
            if r.status_code in (400, 401, 403, 404):
                raise RuntimeError(f"FRED {endpoint} failed for {params.get('series_id')}: {err}")
        time.sleep(3 * attempt)
    raise RuntimeError(f"FRED {endpoint} failed for {params.get('series_id')} after {retries} attempts: {err}")


def _first_release(sid: str, start: str):
    """Yield (file_label, payload) with ALFRED initial-release observations.

    One request covers the full real-time history when the series has at most 2,000
    vintages. Daily series have more, so the history is requested in yearly real-time
    windows: observations dated in year Y with real-time period Y-01-01..(Y+1)-03-31, which
    contains their first publication (publication lags are days to weeks).
    """
    try:
        yield "", _get("series/observations", {
            "series_id": sid, "observation_start": start, "output_type": 4,
            "realtime_start": "1776-07-04", "realtime_end": "9999-12-31"})
        return
    except RuntimeError as exc:
        if "does not exist in ALFRED" in str(exc):
            # derived series (e.g. FRED-computed spreads) have no archived vintages
            yield "_not_in_alfred", {"observations": [], "not_in_alfred": True,
                                     "message": "Series does not exist in ALFRED (no vintages archived)"}
            return
        if "vintage dates" not in str(exc):
            raise
    # FRED rejects a real-time end after its own "today" (US Central time); stay a day behind
    today = (pd.Timestamp.now(tz="America/Chicago").normalize() - pd.Timedelta(days=1)).date().isoformat()
    first_year, last_year = int(start[:4]), int(today[:4])
    for y in range(first_year, last_year + 1):
        rt_end = min(f"{y + 1}-03-31", today)
        try:
            payload = _get("series/observations", {
                "series_id": sid, "observation_start": f"{y}-01-01", "observation_end": f"{y}-12-31",
                "output_type": 4, "realtime_start": f"{y}-01-01", "realtime_end": rt_end})
        except RuntimeError as exc:
            if "does not exist in ALFRED" not in str(exc):
                raise
            # ALFRED's archive for this series starts after this window: no vintages to record
            payload = {"observations": [], "no_vintages_in_window": True}
        payload["quantfin_chunk"] = {"observation_year": y, "realtime_window": [f"{y}-01-01", rt_end]}
        yield f"_{y}", payload
        time.sleep(0.6)


def download(cfg: dict) -> Snapshot:
    _key()  # fail fast before creating a snapshot directory
    snap = new_snapshot("fred")
    start = cfg["observation_start"]
    for s in cfg["series"]:
        sid = s["id"]
        meta = _get("series", {"series_id": sid})["seriess"][0]
        p = snap.path("meta", f"{sid}.json")
        p.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        snap.register(p, series_id=sid, kind="meta", last_updated=meta.get("last_updated"))

        latest = _get("series/observations", {"series_id": sid, "observation_start": start})
        p = snap.path("latest", f"{sid}.json")
        p.write_text(json.dumps(latest, indent=2), encoding="utf-8")
        obs = latest["observations"]
        snap.register(p, series_id=sid, kind="latest", rows=len(obs),
                      first_date=obs[0]["date"] if obs else None,
                      last_date=obs[-1]["date"] if obs else None)

        if s.get("vintage"):
            for label, payload in _first_release(sid, start):
                p = snap.path("first_release", f"{sid}{label}.json")
                p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
                fo = payload["observations"]
                snap.register(p, series_id=sid, kind="first_release", rows=len(fo),
                              first_date=fo[0]["date"] if fo else None,
                              last_date=fo[-1]["date"] if fo else None)
        print(f"  fred {sid}: {len(obs)} obs {obs[0]['date'] if obs else '-'} -> {obs[-1]['date'] if obs else '-'}")
        time.sleep(0.6)  # API limit is 120 requests/minute

    snap.finalize(request={"api": API, "observation_start": start,
                           "series": [s["id"] for s in cfg["series"]]},
                  notes=["FRED/ALFRED, Federal Reserve Bank of St. Louis. API key not stored.",
                         "Missing values are reported by FRED as '.' and are kept as missing."],
                  packages=["requests", "pandas"])
    return snap


def read_raw(manifest: dict, project_root) -> dict[str, dict]:
    """Return {series_id: {'meta': dict, 'latest': DataFrame, 'first_release': DataFrame|None}}."""
    root = project_root / manifest["raw_dir"]
    out: dict[str, dict] = {}
    for f in manifest["files"]:
        payload = json.loads((root / f["path"]).read_text(encoding="utf-8"))
        entry = out.setdefault(f["series_id"], {"meta": None, "latest": None, "first_release": None})
        if f["kind"] == "meta":
            entry["meta"] = payload
        else:
            frame = pd.DataFrame(payload["observations"])
            # first-release history may arrive in yearly chunks: concatenate them
            entry[f["kind"]] = frame if entry[f["kind"]] is None else pd.concat(
                [entry[f["kind"]], frame], ignore_index=True)
    return out
