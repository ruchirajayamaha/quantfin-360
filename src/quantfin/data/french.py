"""Kenneth R. French Data Library: Fama-French factors and momentum.

Raw ZIP files are stored exactly as downloaded. Parsing extracts the first data table
(daily or monthly section) and leaves values in percent; conversion to decimals happens
in the cleaning step.
"""

from __future__ import annotations

import io
import re
import time
import zipfile

import pandas as pd
import requests

from quantfin.data.snapshot import Snapshot, new_snapshot

USER_AGENT = "quantfin360-research/0.1 (academic portfolio project)"
MISSING_CODES = {-99.99, -999.0}


def download(cfg: dict) -> Snapshot:
    snap = new_snapshot("ken_french")
    for i, item in enumerate(cfg["files"]):
        if i:
            time.sleep(1.0)
        url = f"{cfg['base_url']}/{item['file']}"
        r = requests.get(url, timeout=60, headers={"User-Agent": USER_AGENT})
        r.raise_for_status()
        out = snap.path(item["file"])
        out.write_bytes(r.content)
        text = extract_csv_text(out.read_bytes())
        table, header = parse_first_table(text)
        snap.register(out, key=item["key"], frequency=item["frequency"], url=url,
                      rows=len(table), columns=list(table.columns),
                      first_period=str(table.index.min()), last_period=str(table.index.max()),
                      header_text=header,
                      http_last_modified=r.headers.get("Last-Modified"))
        print(f"  french {item['key']}: {len(table)} rows {table.index.min()} -> {table.index.max()}")
    snap.finalize(request={"base_url": cfg["base_url"], "files": [f["file"] for f in cfg["files"]]},
                  notes=["Kenneth R. French Data Library, Tuck School of Business, Dartmouth College.",
                         "Values in the raw files are percentages."],
                  packages=["requests", "pandas"])
    return snap


def extract_csv_text(zip_bytes: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError(f"Expected one CSV in archive, found {names}")
        return z.read(names[0]).decode("latin-1")


def parse_first_table(text: str) -> tuple[pd.DataFrame, str]:
    """Return (first data table indexed by period string, description header text).

    The files start with free-text description lines, then a header row whose first
    cell is empty (",Mkt-RF,SMB,..."), then rows keyed by YYYYMMDD (daily) or YYYYMM
    (monthly). The table ends at the first blank or non-numeric line (monthly files
    continue with an 'Annual Factors' section, which is ignored).
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    header_idx = None
    for i, line in enumerate(lines):
        cells = [c.strip() for c in line.split(",")]
        if len(cells) > 1 and cells[0] == "" and all(cells[1:]) and i + 1 < len(lines) \
                and re.match(r"^\s*\d{6,8}\s*,", lines[i + 1]):
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("Could not locate the data table header")

    columns = [c.strip() for c in lines[header_idx].split(",")[1:]]
    rows = []
    for line in lines[header_idx + 1:]:
        if not re.match(r"^\s*\d{6,8}\s*,", line):
            break
        cells = [c.strip() for c in line.split(",")]
        rows.append([cells[0]] + [float(x) for x in cells[1:len(columns) + 1]])
    df = pd.DataFrame(rows, columns=["period"] + columns).set_index("period")
    if not df.index.is_unique:
        raise ValueError("Duplicate periods in factor table")
    description = " ".join(l.strip() for l in lines[:header_idx] if l.strip())
    return df, description


def read_raw(manifest: dict, project_root) -> dict[str, tuple[pd.DataFrame, str]]:
    root = project_root / manifest["raw_dir"]
    out = {}
    for f in manifest["files"]:
        text = extract_csv_text((root / f["path"]).read_bytes())
        out[f["key"]] = parse_first_table(text)
    return out
