# Data Directory

The actual datasets of the project, wherever the providers' terms allow it. Nothing here is synthetic, sampled or shortened.

**[Open the full data catalogue](../docs/data-dictionary/DATA_CATALOGUE.md)** · [Why some files are missing](../docs/data-dictionary/DATA_SOURCES_AND_LICENSING.md) · [Column schemas](../docs/data-dictionary/DATASET_SCHEMAS.md)

| Directory | Contents | Published here | Kept local | Rebuilt by |
|---|---|--:|--:|---|
| [`powerbi/`](powerbi/) | CSV files loaded by the Power BI dashboard | 22 of 38 | 16 | `scripts/run_stage03.py all` |
| [`curated/`](curated/) | Cleaned tables as CSV | 5 of 14 | 9 | `scripts/run_stage02.py build` |
| [`staging/`](staging/) | The same cleaned tables as Parquet | 5 of 14 | 9 | `scripts/run_stage02.py build` |
| [`analytics/`](analytics/) | Risk metrics, correlations, regressions | 9 of 11 | 2 | `scripts/run_stage04.py all` |
| [`backtest/`](backtest/) | Strategy weights, rebalances, metrics | 6 of 8 | 2 | `scripts/run_stage05.py all` |
| [`predictive/`](predictive/) | Forecasts, VaR summary, efficient frontier | 6 of 7 | 1 | `scripts/run_stage06.py all` |
| [`manifests/`](manifests/) | SHA-256 records of the raw snapshots and of all outputs | All | – | Written by each stage |
| `raw/` | Original provider downloads | None | All | `scripts/run_stage02.py download` |
| `warehouse/` | DuckDB database | None | 1 | `scripts/run_stage03.py build` |

- `analytics/csv/`, `backtest/csv/` and `predictive/csv/` hold 6 **CSV conversions** of outputs that exist only as Parquet. Only the format changed.
- [`PUBLICATION_MANIFEST.json`](PUBLICATION_MANIFEST.json) lists every file with its SHA-256, publication status and reason.
- Running the pipeline in this folder overwrites the published files with newly calculated ones.

Check the published files:

```bash
python scripts/verify_published_data.py
```

No open-source licence is granted over third-party data. To rebuild the local files, download the data from each provider under its own terms.
