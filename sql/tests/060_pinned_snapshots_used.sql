-- description: Each source has one pinned snapshot and the Stage 02 build used exactly those
-- severity: error
-- Returns violating rows; zero rows = pass.
WITH pinned AS (SELECT source, snapshot_id FROM audit.source_snapshot WHERE is_pinned),
used AS (
    SELECT 'yahoo' AS source, snapshots.yahoo AS snapshot_id FROM audit.stage02_build
    UNION ALL SELECT 'ken_french', snapshots.ken_french FROM audit.stage02_build
    UNION ALL SELECT 'fred', snapshots.fred FROM audit.stage02_build)
SELECT 'used but not pinned' AS issue, u.source, u.snapshot_id FROM used u ANTI JOIN pinned p USING (source, snapshot_id)
UNION ALL
SELECT 'several pinned', source, NULL FROM pinned GROUP BY source HAVING count(*) > 1;
