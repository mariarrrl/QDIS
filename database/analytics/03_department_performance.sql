
-- ==========================================
-- QDIS - Department Performance Analysis
-- ==========================================

WITH measurement_stats AS (

    SELECT
        p.department_id,

        COUNT(*) AS total_measurements,

        SUM(
            CASE
                WHEN
                    (
                        k.lower_spec_limit IS NOT NULL
                        AND m.measured_value < k.lower_spec_limit
                    )
                    OR
                    (
                        k.upper_spec_limit IS NOT NULL
                        AND m.measured_value > k.upper_spec_limit
                    )
                THEN 1
                ELSE 0
            END
        ) AS out_of_spec

    FROM measurements m

    INNER JOIN kpis k
        ON m.kpi_id = k.kpi_id

    INNER JOIN processes p
        ON k.process_id = p.process_id

    GROUP BY p.department_id
),

nc_stats AS (

    SELECT
        p.department_id,

        COUNT(*) AS total_nc,

        SUM(
            CASE WHEN n.severity = 'Critical'
            THEN 1 ELSE 0 END
        ) AS critical_nc,

        SUM(
            CASE WHEN n.severity = 'High'
            THEN 1 ELSE 0 END
        ) AS high_nc,

        ROUND(SUM(n.cost), 2) AS copq

    FROM non_conformities n

    INNER JOIN processes p
        ON n.process_id = p.process_id

    GROUP BY p.department_id
),

capa_stats AS (

    SELECT
        p.department_id,

        COUNT(*) AS total_capa,

        SUM(
            CASE WHEN ca.status = 'Closed'
            THEN 1 ELSE 0 END
        ) AS closed_capa,

        SUM(
            CASE WHEN ca.status != 'Closed'
            THEN 1 ELSE 0 END
        ) AS pending_capa,

        SUM(
            CASE
                WHEN ca.status != 'Closed'
                AND ca.due_date < '2026-11-25'
                THEN 1 ELSE 0
            END
        ) AS overdue_capa

    FROM capa ca

    INNER JOIN non_conformities n
        ON ca.nc_id = n.nc_id

    INNER JOIN processes p
        ON n.process_id = p.process_id

    GROUP BY p.department_id
),

risk_stats AS (

    SELECT
        p.department_id,

        COUNT(*) AS total_risks,

        SUM(
            CASE WHEN r.rpn >= 200
            THEN 1 ELSE 0 END
        ) AS critical_risks,

        ROUND(AVG(r.rpn), 2) AS average_rpn,

        MAX(r.rpn) AS max_rpn

    FROM risks r

    INNER JOIN processes p
        ON r.process_id = p.process_id

    GROUP BY p.department_id
)

SELECT

    c.company_name,
    d.department_id,
    d.department_name,

    COALESCE(m.total_measurements, 0)
        AS total_measurements,

    COALESCE(m.out_of_spec, 0)
        AS out_of_spec,

    ROUND(
        100.0 * (
            m.total_measurements - m.out_of_spec
        ) / NULLIF(m.total_measurements, 0),
        2
    ) AS conformity_rate,

    COALESCE(n.total_nc, 0)
        AS total_nc,

    COALESCE(n.critical_nc, 0)
        AS critical_nc,

    COALESCE(n.high_nc, 0)
        AS high_nc,

    COALESCE(n.copq, 0)
        AS copq_eur,

    COALESCE(ca.total_capa, 0)
        AS total_capa,

    COALESCE(ca.closed_capa, 0)
        AS closed_capa,

    COALESCE(ca.pending_capa, 0)
        AS pending_capa,

    COALESCE(ca.overdue_capa, 0)
        AS overdue_capa,

    ROUND(
        100.0 * ca.closed_capa
        / NULLIF(ca.total_capa, 0),
        2
    ) AS capa_closure_rate,

    COALESCE(r.total_risks, 0)
        AS total_risks,

    COALESCE(r.critical_risks, 0)
        AS critical_risks,

    r.average_rpn,

    r.max_rpn

FROM departments d

INNER JOIN companies c
    ON d.company_id = c.company_id

LEFT JOIN measurement_stats m
    ON d.department_id = m.department_id

LEFT JOIN nc_stats n
    ON d.department_id = n.department_id

LEFT JOIN capa_stats ca
    ON d.department_id = ca.department_id

LEFT JOIN risk_stats r
    ON d.department_id = r.department_id

ORDER BY copq_eur DESC, d.department_id;
