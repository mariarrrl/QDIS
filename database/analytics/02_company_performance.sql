
-- QDIS - Company Performance Analysis

WITH measurement_stats AS (

    SELECT
        d.company_id,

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

    INNER JOIN departments d
        ON p.department_id = d.department_id

    
    GROUP BY d.company_id
),

nc_stats AS (

    SELECT
        d.company_id,

        COUNT(*) AS total_nc,

        SUM(
            CASE
                WHEN n.severity = 'Critical'
                THEN 1
                ELSE 0
            END
        ) AS critical_nc,

        SUM(
            CASE
                WHEN n.severity = 'High'
                THEN 1
                ELSE 0
            END
        ) AS high_nc,

        ROUND(SUM(n.cost), 2) AS copq,

        ROUND(AVG(n.cost), 2) AS average_nc_cost

    FROM non_conformities n

    INNER JOIN processes p
        ON n.process_id = p.process_id

    INNER JOIN departments d
        ON p.department_id = d.department_id

   
    GROUP BY d.company_id
),

-- CAPA PERFORMANCE ANALYSIS

capa_stats AS (

    SELECT
        d.company_id,

        COUNT(*) AS total_capa,

        SUM(
            CASE
                WHEN ca.status = 'Closed'
                THEN 1
                ELSE 0
            END
        ) AS closed_capa,

        SUM(
            CASE
                WHEN ca.status != 'Closed'
                THEN 1
                ELSE 0
            END
        ) AS pending_capa,

        SUM(
            CASE
                WHEN ca.status != 'Closed'
                AND ca.due_date < '2026-11-25'
                THEN 1
                ELSE 0
            END
        ) AS overdue_capa,

        ROUND(
            AVG(
                CASE
                    WHEN ca.status = 'Closed'
                    THEN JULIANDAY(ca.closed_date)
                         - JULIANDAY(ca.opened_date)
                END
            ),
            2
        ) AS avg_closure_days,

        SUM(
            CASE
                WHEN ca.status = 'Closed'
                AND ca.closed_date <= ca.due_date
                THEN 1
                ELSE 0
            END
        ) AS on_time_closed

    FROM capa ca

    INNER JOIN non_conformities n
        ON ca.nc_id = n.nc_id

    INNER JOIN processes p
        ON n.process_id = p.process_id

    INNER JOIN departments d
        ON p.department_id = d.department_id

    
    GROUP BY d.company_id
),

-- FMEA RISK ANALYSIS

risk_stats AS (

    SELECT
        d.company_id,

        COUNT(*) AS total_risks,

        SUM(
            CASE WHEN r.rpn < 50
            THEN 1 ELSE 0 END
        ) AS low_risks,

        SUM(
            CASE WHEN r.rpn >= 50
                AND r.rpn < 100
            THEN 1 ELSE 0 END
        ) AS medium_risks,

        SUM(
            CASE WHEN r.rpn >= 100
                AND r.rpn < 200
            THEN 1 ELSE 0 END
        ) AS high_risks,

        SUM(
            CASE WHEN r.rpn >= 200
            THEN 1 ELSE 0 END
        ) AS critical_risks,

        ROUND(AVG(r.rpn), 2) AS average_rpn,

        MAX(r.rpn) AS max_rpn

    FROM risks r

    INNER JOIN processes p
        ON r.process_id = p.process_id

    INNER JOIN departments d
        ON p.department_id = d.department_id

    GROUP BY d.company_id
)

SELECT
    c.company_id,


    c.company_name,
    c.industry,

    COALESCE(m.total_measurements, 0)
        AS total_measurements,

    COALESCE(m.out_of_spec, 0)
        AS out_of_spec,

    COALESCE(m.total_measurements, 0)
        - COALESCE(m.out_of_spec, 0)
        AS conforming_measurements,

    ROUND(
        100.0 * (
            m.total_measurements - m.out_of_spec
        ) / NULLIF(m.total_measurements, 0),
        2
    ) AS conformity_rate,

    ROUND(
        100.0 * m.out_of_spec
        / NULLIF(m.total_measurements, 0),
        2
    ) AS out_of_spec_rate,

    COALESCE(n.total_nc, 0)
        AS total_nc,

    COALESCE(n.critical_nc, 0)
        AS critical_nc,

    COALESCE(n.high_nc, 0)
        AS high_nc,

    COALESCE(n.copq, 0)
        AS copq_eur,

    
    n.average_nc_cost
        AS average_nc_cost_eur,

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

    ca.avg_closure_days,

    ROUND(
        100.0 * ca.on_time_closed
        / NULLIF(ca.closed_capa, 0),
        2
    
    ) AS on_time_closure_rate,

    COALESCE(r.total_risks, 0)
        AS total_risks,

    COALESCE(r.low_risks, 0)
        AS low_risks,

    COALESCE(r.medium_risks, 0)
        AS medium_risks,

    COALESCE(r.high_risks, 0)
        AS high_risks,

    COALESCE(r.critical_risks, 0)
        AS critical_risks,

    r.average_rpn,

    r.max_rpn,

    ROUND(
        100.0 * r.critical_risks
        / NULLIF(r.total_risks, 0),
        2
    ) AS critical_risk_rate

FROM companies c




LEFT JOIN measurement_stats m
    ON c.company_id = m.company_id

LEFT JOIN nc_stats n
    ON c.company_id = n.company_id

LEFT JOIN capa_stats ca
    ON c.company_id = ca.company_id

LEFT JOIN risk_stats r
    ON c.company_id = r.company_id

ORDER BY conformity_rate DESC;


