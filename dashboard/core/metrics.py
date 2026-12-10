
# ==========================================
# QDIS - Executive Metrics Engine
# ==========================================

import pandas as pd
import numpy as np


def safe_rate(numerator, denominator):

    return (
        100 * numerator / denominator
        if denominator > 0 else np.nan
    )


# ==========================================
# Calculate Executive Metrics
# ==========================================

def calculate_executive_metrics(
    dashboard_data,
    filter_context
):

    db = filter_context["database"]

    stats = filter_context["statistical"]

    advanced = dashboard_data["advanced_quality"]

    scope = filter_context["scope"]

    filters = filter_context["filters"]

    reference_date = pd.Timestamp(
        dashboard_data["metadata"]["reference_date"]
    )

    nc = db["non_conformities"].copy()
    capa = db["capa"].copy()
    risks = db["risks"].copy()

    # ======================================
    # Organizational Indicators
    # ======================================

    total_measurements = len(db["measurements"])

    total_kpis = len(db["kpis"])

    # ======================================
    # Statistical Quality
    # ======================================

    evaluated_measurements = stats.loc[
        stats["OOS_Count"].notna(),
        "Measurements"
    ].sum()

    total_oos = stats["OOS_Count"].sum(
        min_count=1
    )

    conformity = np.nan

    if evaluated_measurements > 0:

        conformity = (
            100 - safe_rate(
                total_oos,
                evaluated_measurements
            )
        )

    stable_kpis = stats["Stability"].eq(
        "No implemented SPC signals"
    ).sum()

    unstable_kpis = stats["Stability"].eq(
        "Signals of instability"
    ).sum()

    stability = safe_rate(
        stable_kpis,
        stable_kpis + unstable_kpis
    )

    # ======================================
    # Non-Conformity Management
    # ======================================

    total_nc = len(nc)

    closed_nc = nc["status"].eq("Closed").sum()

    pending_nc = nc["status"].isin([
        "Open", "In Progress"
    ]).sum()

    critical_pending_nc = (
        nc["status"].isin(["Open", "In Progress"])
        & nc["severity"].eq("Critical")
    ).sum()

    # ======================================
    # CAPA Management
    # ======================================

    capa["due_date"] = pd.to_datetime(
        capa["due_date"], errors="coerce"
    )

    capa["closed_date"] = pd.to_datetime(
        capa["closed_date"], errors="coerce"
    )

    capa_closed = capa["status"].eq("Closed")

    capa_pending = capa["status"].isin([
        "Open", "In Progress"
    ])

    capa_overdue = (
        capa_pending &
        capa["due_date"].lt(reference_date)
    )

    deadline_evaluable = (
        capa_closed &
        capa["due_date"].notna() &
        capa["closed_date"].notna()
    )

    closed_on_time = (
        deadline_evaluable &
        capa["closed_date"].le(capa["due_date"])
    )

    # ======================================
    # FMEA Risk Management
    # ======================================

    total_risks = len(risks)

    rpn = (
        risks["severity"] *
        risks["occurrence"] *
        risks["detection"]
    )

    investigation_required = (
        rpn.ge(100) |
        risks["severity"].ge(9)
    ).sum()

    # ======================================
    # Economic Performance
    # ======================================

    total_copq = (
        nc["cost"].sum(skipna=False)
        if total_nc > 0 else 0.0
    )

    copq_per_1000 = (
        1000 * total_copq / total_measurements
        if total_measurements > 0 else np.nan
    )

    # ======================================
    # Process Priority & Decision Support
    # ======================================

    process_ranking = advanced[
        "process_priority_ranking"
    ]

    selected_processes = process_ranking.loc[
        process_ranking["process_id"].isin(
            scope["process_ids"]
        )
    ].copy()

    recommendations = advanced["dss_recommendations"]

    selected_recommendations = recommendations.loc[
        recommendations["Process_ID"].isin(
            scope["process_ids"]
        )
    ].copy()

    actions = advanced["integrated_action_plan"]

    selected_actions = actions.loc[
        actions["Process_ID"].isin(
            scope["process_ids"]
        )
    ].copy()

    critical_review = selected_processes[
        "Final_Priority"
    ].eq("Critical Review").sum()

    # ======================================
    # Integrated Quality Score
    # ======================================

    iqs = np.nan

    iqs_classification = "Not Available"

    iqs_scope = "Unavailable for this scope"

    # IQS was originally calculated at
    # global and company levels only.

    if (
        filters["department_id"] is None
        and filters["process_id"] is None
    ):

        if filters["company_id"] is None:

            global_iqs = advanced[
                "iqs_global_scores"
            ].iloc[0]

            iqs = global_iqs["IQS"]

            iqs_classification = global_iqs[
                "IQS_Classification"
            ]

            iqs_scope = "Global IQS"

        else:

            company_iqs = advanced[
                "iqs_company_ranking"
            ]

            selected_iqs = company_iqs.loc[
                company_iqs["company_id"].eq(
                    filters["company_id"]
                )
            ]

            if len(selected_iqs) == 1:

                row = selected_iqs.iloc[0]

                iqs = row["IQS"]

                iqs_classification = row[
                    "IQS_Classification"
                ]

                iqs_scope = "Company IQS"

    # ======================================
    # Return Integrated Executive Metrics
    # ======================================

    return {

        "companies": len(db["companies"]),
        "departments": len(db["departments"]),
        "processes": len(db["processes"]),
        "kpis": total_kpis,
        "measurements": total_measurements,

        "evaluated_measurements": evaluated_measurements,
        "oos_count": total_oos,
        "conformity": conformity,
        "stability": stability,
        "stable_kpis": stable_kpis,
        "unstable_kpis": unstable_kpis,

        "nc_total": total_nc,
        "nc_closed": closed_nc,
        "nc_pending": pending_nc,
        "nc_critical_pending": critical_pending_nc,

        "nc_closure_rate": safe_rate(
            closed_nc, total_nc
        ),

        "capa_total": len(capa),
        "capa_closed": capa_closed.sum(),
        "capa_overdue": capa_overdue.sum(),

        "capa_closure_rate": safe_rate(
            capa_closed.sum(), len(capa)
        ),

        "capa_on_time_rate": safe_rate(
            closed_on_time.sum(),
            deadline_evaluable.sum()
        ),

        "risks_total": total_risks,
        "risks_investigation": investigation_required,

        "copq": total_copq,
        "copq_per_1000": copq_per_1000,

        "iqs": iqs,
        "iqs_classification": iqs_classification,
        "iqs_scope": iqs_scope,

        "average_pps": selected_processes["PPS"].mean(),

        "critical_review": critical_review,

        "recommendations": len(selected_recommendations),

        "critical_recommendations":
            selected_recommendations[
                "Recommendation_Priority"
            ].eq("Critical").sum(),

        "action_packages": len(selected_actions),

        "critical_action_packages":
            selected_actions[
                "Action_Priority"
            ].eq("Critical").sum(),

        "reference_date": reference_date.date(),

        "process_ranking": selected_processes,

        "recommendation_data": selected_recommendations,

        "action_plan": selected_actions
    }
