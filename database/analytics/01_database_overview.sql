
-- ==========================================
-- QDIS - QUALITY & DATA INTELLIGENCE SYSTEM
-- MODULE: SQL ANALYTICS
-- ANALYSIS 01: DATABASE OVERVIEW
-- ==========================================

SELECT 'Companies' AS category, COUNT(*) AS total
FROM companies

UNION ALL

SELECT 'Departments', COUNT(*)
FROM departments

UNION ALL

SELECT 'Processes', COUNT(*)
FROM processes

UNION ALL

SELECT 'KPIs', COUNT(*)
FROM kpis

UNION ALL

SELECT 'Measurements', COUNT(*)
FROM measurements

UNION ALL

SELECT 'Non-conformities', COUNT(*)
FROM non_conformities

UNION ALL

SELECT 'CAPA', COUNT(*)
FROM capa

UNION ALL

SELECT 'Risks', COUNT(*)
FROM risks;
