-- ====================================================================
-- BRANCH 1 (feature/pdf-fpo-extraction): FPO CONTACT & DIRECTORY QUERIES
-- Database: data/processed/fpo_directory.db
-- ====================================================================

-- Query 1: Regional & State Coverage + Contact Completeness Audit
SELECT 
    region_zone,
    state,
    COUNT(*) AS total_fpos,
    SUM(CASE WHEN is_contact_complete = 1 THEN 1 ELSE 0 END) AS direct_contact_count,
    SUM(CASE WHEN is_crop_complete = 1 THEN 1 ELSE 0 END) AS crop_tagged_count,
    ROUND(100.0 * SUM(CASE WHEN is_contact_complete = 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS contact_completeness_pct
FROM fpo_directory
GROUP BY region_zone, state
ORDER BY region_zone, total_fpos DESC;

-- Query 2: East & Northeast (EAST_NE) Ready-to-Call FPO Contact List
SELECT 
    "sl no",
    state,
    district,
    fpo_name,
    resource_institution,
    phone_clean,
    email_clean,
    major_crops,
    fpo_address
FROM fpo_directory
WHERE region_zone = 'EAST_NE'
  AND is_contact_complete = 1
ORDER BY state, district, fpo_name;

-- Query 3: High-Leverage CBBO / Resource Institution Enrichment Queue
-- Ranks Resource Institutions by how many FPOs lack direct contact details
SELECT 
    resource_institution,
    state,
    COUNT(*) AS total_fpos_mentored,
    SUM(CASE WHEN is_contact_complete = 0 THEN 1 ELSE 0 END) AS missing_direct_contact,
    MAX(cbbo_contact_person) AS cbbo_nodal_officer,
    MAX(cbbo_phone) AS cbbo_phone,
    MAX(cbbo_email) AS cbbo_email
FROM fpo_directory
GROUP BY resource_institution, state
HAVING missing_direct_contact > 0
ORDER BY missing_direct_contact DESC
LIMIT 25;
