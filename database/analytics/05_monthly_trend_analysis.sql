
-- ==========================================
-- QDIS - Monthly Trend Analysis
-- ==========================================

WITH monthly_measurements AS (

    SELECT
        STRFTIME('%Y-%m', m.measurement_date)
            AS month,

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

    GROUP BY
        STRFTIME('%Y-%m', m.measurement_date)
),

monthly_nc AS (

    SELECT
        STRFTIME('%Y-%m', detected_date)
            AS month,

        COUNT(*) AS total_nc,

        SUM(
            CASE
                WHEN severity = 'Critical'
                THEN 1
                ELSE 0
            END
        ) AS critical_nc,

        ROUND(SUM(cost), 2) AS copq

    FROM non_conformities

    GROUP BY
        STRFTIME('%Y-%m', detected_date)
),

report_months AS (

    SELECT month FROM monthly_measurements

    UNION

    SELECT month FROM monthly_nc
),

monthly_performance AS (

    SELECT
        rm.month,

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

        COALESCE(n.copq, 0)
            AS copq_eur

    FROM report_months rm

    LEFT JOIN monthly_measurements m
        ON rm.month = m.month

    LEFT JOIN monthly_nc n
        ON rm.month = n.month
)

SELECT
    month,
    total_measurements,
    out_of_spec,
    conformity_rate,
    total_nc,
    critical_nc,
    copq_eur,

    LAG(conformity_rate) OVER (
        ORDER BY month
    ) AS previous_conformity_rate,

    ROUND(
        conformity_rate -
        LAG(conformity_rate) OVER (
            ORDER BY month
        ),
        2
    ) AS conformity_change_pp,

    LAG(copq_eur) OVER (
        ORDER BY month
    ) AS previous_copq,

    ROUND(
        100.0 * (
            copq_eur -
            LAG(copq_eur) OVER (
                ORDER BY month
            )
        ) /
        NULLIF(
            LAG(copq_eur) OVER (
                ORDER BY month
            ), 0
        ),
        2
    ) AS copq_change_percentage

FROM monthly_performance

ORDER BY month;
