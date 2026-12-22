# Technical Architecture Overview

QUANTFIN 360 is engineered around a **single-source-of-truth quantitative pipeline** linking immutable raw data snapshots, a constraint-enforced DuckDB warehouse, independent analytical reconciliation, and a code-first Power BI Project (PBIP).

![End-to-End Architecture](../../assets/diagrams/architecture.svg)

## Layer Responsibilities

| Layer | Location | Key Engineering Controls |
|---|---|---|
| **Ingestion & Lineage** | `src/quantfin/data/`, `config/datasets.yaml` | Timestamped immutable raw snapshots; SHA-256 manifests; issuer-verified dividend corrections in `config/data_corrections.yaml` |
| **Data Quality Gate** | `src/quantfin/data/validate.py` | 80 checks (69 PASS, 3 WARN, 0 FAIL, 8 INFO); NYSE session completeness via `exchange_calendars`; no forward-filling |
| **Warehouse & Marts** | `sql/staging/`, `sql/core/`, `sql/marts/` | Enforced PK/FK/NOT NULL constraints; DuckDB `ASOF JOIN` point-in-time macro mart (`available_date <= date`); 46 SQL tests |
| **Quantitative Engines** | `src/quantfin/{analytics,backtest,predictive}/` | Independent Python calculations for KPIs, FF5+MOM Newey-West regressions, Ledoit-Wolf / Bayes-Stein walk-forward backtests, EWMA(0.94), Kupiec VaR, efficient frontier |
| **Export Contract** | `config/powerbi_export_contract.yaml` | 38 UTF-8 CSV exports with ISO dates, explicit NULL convention, and `_export_manifest.json` SHA-256 verification |
| **Power Query (M)** | `powerbi/QUANTFIN360.SemanticModel/definition/expressions.tmdl` | 47 queries: `DataFolder` & `DataStartDate` parameters, `fnLoadCsv`, 12 staging queries, 32 loaded tables (Append, Merge ×2, Unpivot, Filter) |
| **Semantic Model** | `powerbi/QUANTFIN360.SemanticModel/definition/` | Constellation star schema: 9 dimensions, 18 facts, 5 standalone DQ/audit tables; 40 active many-to-one single-direction relationships |
| **DAX & Report** | `Returns.tmdl`, `powerbi/QUANTFIN360.Report/` | 106 DAX measures (94 visible in 10 folders, 12 hidden helpers), 6 main pages, 2 tooltips, drill-through, 6 reset bookmarks, dark-navy theme |

## Related Architecture Docs

- [`WAREHOUSE.md`](WAREHOUSE.md) — DuckDB schema layering, point-in-time macro design, and SQL verification.
- [`ER_DIAGRAM.md`](ER_DIAGRAM.md) — Mermaid entity-relationship diagram for the DuckDB `core` and `mart` schemas.
- [`../../assets/diagrams/semantic_model.svg`](../../assets/diagrams/semantic_model.svg) — Visual constellation star-schema diagram for Power BI.
- [`../powerbi/POWER_QUERY.md`](../powerbi/POWER_QUERY.md) — Query-by-query Power Query documentation and null-handling rules.
- [`../powerbi/DATA_MODEL.md`](../powerbi/DATA_MODEL.md) — Relationship-by-relationship semantic model reference.
