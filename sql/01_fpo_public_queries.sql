-- ====================================================================
-- BRANCH 1 (feature/pdf-fpo-extraction): PUBLIC SANITIZED FPO QUERIES
-- Works directly on: data/public/fpo_directory_sanitized.csv
-- (Contains zero PII: no phone numbers, emails, addresses, or CEO/Director names)
-- ====================================================================

-- Query 1: Regional & State Coverage + Contact Readiness Summary
SELECT
    region_zone,
    state,
    COUNT(*) AS total_fpos,
    SUM(CASE WHEN has_direct_phone IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS fpos_with_phone,
    SUM(CASE WHEN has_direct_email IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS fpos_with_email,
    SUM(CASE WHEN has_leadership_poc IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS fpos_with_leadership_poc,
    SUM(CASE WHEN is_crop_complete IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS crop_tagged_fpos,
    ROUND(
        100.0 * SUM(CASE WHEN has_direct_phone IN (1, 'True', 'true') OR has_direct_email IN (1, 'True', 'true') THEN 1 ELSE 0 END) / COUNT(*),
        1
    ) AS contact_readiness_pct
FROM fpo_directory_sanitized
GROUP BY region_zone, state
ORDER BY region_zone, total_fpos DESC;

-- Query 2: Top Resource Institutions (CBBOs) by FPO Volume & Missing Contact Gap
SELECT
    resource_institution,
    region_zone,
    COUNT(*) AS total_fpos_mentored,
    SUM(CASE WHEN has_direct_phone NOT IN (1, 'True', 'true') AND has_direct_email NOT IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS missing_direct_contact,
    SUM(CASE WHEN is_crop_complete NOT IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS missing_major_crops
FROM fpo_directory_sanitized
WHERE resource_institution IS NOT NULL AND TRIM(resource_institution) != ''
GROUP BY resource_institution, region_zone
ORDER BY total_fpos_mentored DESC
LIMIT 25;

-- Query 3: East & Northeast (EAST_NE) Priority Districts Ready for Outreach
SELECT
    state,
    district,
    COUNT(*) AS total_fpos,
    SUM(CASE WHEN has_direct_phone IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS phone_ready_fpos,
    SUM(CASE WHEN is_crop_complete IN (1, 'True', 'true') THEN 1 ELSE 0 END) AS crop_ready_fpos
FROM fpo_directory_sanitized
WHERE region_zone = 'EAST_NE'
GROUP BY state, district
ORDER BY phone_ready_fpos DESC, total_fpos DESC;
