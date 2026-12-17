-- ====================================================================
-- BRANCH 2: COMMERCIAL MARKETPLACE ANALYTICAL QUERIES
-- Database: data/agri_master_datastack.db
-- ====================================================================

-- Query 1: Regional Commercial Margin & Procurement Summary
SELECT 
    regional_zone,
    COUNT(fpo_id) AS total_fpos,
    SUM(member_count) AS total_farmers,
    ROUND(SUM(cultivated_area_ha), 2) AS total_area_ha,
    ROUND(SUM(annual_turnover_inr) / 10000000.0, 2) AS turnover_cr_inr,
    ROUND(SUM(input_cost_savings_inr) / 100000.0, 2) AS input_savings_lakhs_inr,
    ROUND(SUM(fpo_trade_commission_inr) / 100000.0, 2) AS trade_commission_lakhs_inr,
    ROUND(SUM(net_fpo_margin_inr) / 10000000.0, 2) AS net_fpo_margin_cr_inr
FROM marketplace_financials
GROUP BY regional_zone
ORDER BY net_fpo_margin_cr_inr DESC;

-- Query 2: Top 3 High-Margin Commercial FPOs per Regional Zone
WITH RankedCommercials AS (
    SELECT 
        fpo_id,
        regional_zone,
        annual_turnover_inr,
        input_cost_savings_inr,
        net_fpo_margin_inr,
        RANK() OVER (PARTITION BY regional_zone ORDER BY net_fpo_margin_inr DESC) AS zone_rank
    FROM marketplace_financials
)
SELECT 
    regional_zone,
    zone_rank,
    fpo_id,
    ROUND(annual_turnover_inr / 100000.0, 2) AS turnover_lakhs_inr,
    ROUND(input_cost_savings_inr / 100000.0, 2) AS input_savings_lakhs_inr,
    ROUND(net_fpo_margin_inr / 100000.0, 2) AS net_fpo_margin_lakhs_inr
FROM RankedCommercials
WHERE zone_rank <= 3
ORDER BY regional_zone, zone_rank;

-- Query 3: Operational Audit Exception Summary
SELECT 
    severity,
    flag_code,
    COUNT(fpo_id) AS flagged_fpos,
    reason
FROM human_review_flags
GROUP BY severity, flag_code, reason
ORDER BY flagged_fpos DESC;
