
-- ==========================================
-- QDIS - Pareto Analysis
-- Cost of Poor Quality by Department
-- ==========================================

WITH department_costs AS (

    SELECT
        c.company_name,
        d.department_id,
        d.department_name,

        COUNT(n.nc_id) AS total_nc,

        ROUND(
            COALESCE(SUM(n.cost), 0), 2
        ) AS copq

    FROM departments d

    INNER JOIN companies c
        ON d.company_id = c.company_id

    LEFT JOIN processes p
        ON d.department_id = p.department_id

    LEFT JOIN non_conformities n
        ON p.process_id = n.process_id

    GROUP BY
        c.company_name,
        d.department_id,
        d.department_name
),

pareto_stats AS (

    SELECT
        company_name,
        department_id,
        department_name,
        total_nc,
        copq,

        ROW_NUMBER() OVER (
            ORDER BY copq DESC, department_id
        ) AS department_rank,

        SUM(copq) OVER ()
            AS total_copq,

        SUM(copq) OVER (
            ORDER BY copq DESC, department_id
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS cumulative_copq

    FROM department_costs
)

SELECT
    department_rank,
    company_name,
    department_name,
    total_nc,

    copq AS copq_eur,

    ROUND(
        100.0 * copq
        / NULLIF(total_copq, 0),
        2
    ) AS individual_percentage,

    ROUND(cumulative_copq, 2)
        AS cumulative_copq_eur,

    ROUND(
        100.0 * cumulative_copq
        / NULLIF(total_copq, 0),
        2
    ) AS cumulative_percentage,

    CASE
        WHEN total_copq = 0
            THEN 'Not applicable'

        WHEN (cumulative_copq - copq)
            / total_copq < 0.80
            THEN 'Priority'

        ELSE 'Other'
    END AS improvement_priority

FROM pareto_stats

ORDER BY department_rank;
