-- description: Rolling 63/252-session volatility, beta and correlation equal SQL window functions (1e-9)
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
WITH 
series AS (
    SELECT r.date, a.ticker AS series_code, r.total_return AS r
    FROM core.fact_return_daily r JOIN core.dim_asset a USING (asset_key)
    UNION ALL
    SELECT p.date, d.portfolio_code, p.portfolio_return
    FROM analytics.portfolio_return_daily p JOIN analytics.dim_portfolio d USING (portfolio_key)
),
b AS (SELECT date, total_return AS b FROM core.fact_return_daily
      WHERE asset_key = (SELECT asset_key FROM core.dim_asset WHERE is_benchmark)),
w AS (
    SELECT s.date, s.series_code,
           count(*)               OVER w63  AS n63,
           stddev_samp(s.r)       OVER w63 * sqrt(252) AS vol63,
           covar_samp(s.r, b.b)   OVER w63 / var_samp(b.b) OVER w63 AS beta63,
           count(*)               OVER w252 AS n252,
           stddev_samp(s.r)       OVER w252 * sqrt(252) AS vol252,
           covar_samp(s.r, b.b)   OVER w252 / var_samp(b.b) OVER w252 AS beta252,
           corr(s.r, b.b)         OVER w252 AS corr252
    FROM series s JOIN b USING (date)
    WINDOW w63  AS (PARTITION BY s.series_code ORDER BY s.date ROWS BETWEEN 62 PRECEDING AND CURRENT ROW),
           w252 AS (PARTITION BY s.series_code ORDER BY s.date ROWS BETWEEN 251 PRECEDING AND CURRENT ROW))
SELECT w.date, w.series_code, w.vol63, x.rolling_vol_63, w.beta252, x.rolling_beta_252
FROM w JOIN analytics.rolling_reference x USING (date, series_code)
WHERE (w.n63 = 63 AND (abs(w.vol63 - x.rolling_vol_63) > 1e-9 OR abs(w.beta63 - x.rolling_beta_63) > 1e-9))
   OR (w.n63 < 63 AND (x.rolling_vol_63 IS NOT NULL OR x.rolling_beta_63 IS NOT NULL))
   OR (w.n252 = 252 AND (abs(w.vol252 - x.rolling_vol_252) > 1e-9 OR abs(w.beta252 - x.rolling_beta_252) > 1e-9
                         OR abs(w.corr252 - x.rolling_corr_252) > 1e-9))
   OR (w.n252 < 252 AND x.rolling_vol_252 IS NOT NULL);
