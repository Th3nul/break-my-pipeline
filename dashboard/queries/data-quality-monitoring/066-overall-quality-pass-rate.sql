SELECT ROUND(
    100.0 * COUNT(*) FILTER (WHERE status = 'pass')
    / NULLIF(COUNT(*), 0),
    2
) AS quality_pass_rate
FROM ops.quality_results;
