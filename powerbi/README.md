# Power BI Project (`QUANTFIN360.pbip`)

This directory contains the complete, portable **Power BI Project (PBIP)** source code — Power Query (`M`) definitions, the TMDL star-schema semantic model, 106 DAX measures, the PBIR six-page report layout (plus two report-page tooltips, one drill-through page, and six reset bookmarks), and the custom dark-navy theme.

> **Why is there no `.pbix` or `cache.abf` in this repository?**  
> Populated `.pbix` files and `.pbi/cache.abf` contain imported data derived from Yahoo Finance, whose terms allow personal use only and do not permit redistribution. This repository therefore distributes only the portable PBIP source, screenshots of aggregate charts/KPIs, and reproducible data-acquisition scripts.

## Structure

```text
powerbi/
├── QUANTFIN360.pbip              # Entry point for Power BI Desktop
├── QUANTFIN360.Report/           # PBIR report definition (6 main + 3 hidden pages, 6 bookmarks)
├── QUANTFIN360.SemanticModel/    # TMDL semantic model (32 tables, 40 relationships, 106 measures)
│   └── DAXQueries/               # Saved DAX exploration & validation queries
└── theme/
    └── QUANTFIN360_Theme.json    # Reusable dark-navy / cyan / teal report theme
```

## Opening and Refreshing Locally

1. Run the Python pipeline in the repository root so `data/powerbi/` contains all 38 contract-tested CSV exports and `_export_manifest.json` (see the main [`README.md`](../README.md#reproducing-the-project)).
2. Open `powerbi/QUANTFIN360.pbip` in **Power BI Desktop** (tested on 2.157+).
3. Go to **Home → Transform data (arrow) → Edit parameters**.
4. Set **`DataFolder`** to the full absolute path of your local `data\powerbi\` directory, **ending with a trailing backslash** (for example `D:\Projects\quantfin-360\data\powerbi\`). Click **OK**.
   - In the public repository, `DataFolder` is sanitised to the placeholder `C:\path\to\quantfin-360\data\powerbi\`.
5. If prompted for privacy levels, choose **Organizational** for the folder source (all CSV queries share one `Folder.Files(DataFolder)` source via `fnLoadCsv`).
6. Click **Home → Refresh**. On the first refresh of a new session, Desktop can harmlessly label `DataStartDate` with `PBI_ResultType = Exception`; refreshing a second time before saving restores `Date`.

## Validation Tooling

With Power BI Desktop open on `QUANTFIN360.pbip`:

- `scripts/validate_pbir.py powerbi/QUANTFIN360.Report` — validates all report JSON definitions against Microsoft's published PBIR schemas.
- `scripts/validate_tmdl.ps1` — loads and validates the TMDL semantic model via `Microsoft.PowerBI.Tabular.dll` (Windows + Desktop).
- `scripts/check_measure_state.ps1` — confirms every DAX measure evaluates without engine errors.
- `scripts/profile_powerbi_model.ps1` — exports read-only table, column, blank-count, and relationship diagnostics.
