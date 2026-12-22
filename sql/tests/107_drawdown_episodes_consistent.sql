-- description: Drawdown episodes match metric_reference and have ordered peak < trough < recovery dates
-- severity: error
-- requires: analytics
-- Independent SQL re-implementation of Stage 04 Python analytics. Zero rows = pass.
SELECT d.window_code, d.series_code, d.max_drawdown, m.value FROM analytics.drawdown_episode d
JOIN analytics.metric_reference m ON m.window_code = d.window_code AND m.series_code = d.series_code AND m.metric = 'max_drawdown'
WHERE abs(d.max_drawdown - m.value) > 1e-15
   OR d.max_drawdown > 0
   OR (d.peak_date IS NOT NULL AND d.peak_date >= d.trough_date)
   OR (d.recovery_date IS NOT NULL AND d.recovery_date <= d.trough_date);
