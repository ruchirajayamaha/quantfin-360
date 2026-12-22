-- description: No Stage 02 data-quality check failed
-- severity: error
-- Returns violating rows; zero rows = pass.
SELECT dataset, check_id, detail FROM audit.dq_check WHERE status = 'FAIL';
