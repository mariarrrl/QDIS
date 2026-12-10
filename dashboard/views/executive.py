
# ==========================================
# QDIS - Executive Dashboard
# ==========================================

import pandas as pd
import streamlit as st
import plotly.express as px

from core.metrics import calculate_executive_metrics


# ==========================================
# Display Utilities
# ==========================================

def format_number(value, decimals=2):

    if pd.isna(value):
        return "N/A"

    return f"{value:,.{decimals}f}"


def format_percentage(value):

    if pd.isna(value):
        return "N/A"

    return f"{value:.2f}%"


def format_euro(value):

    if pd.isna(value):
        return "N/A"

    return f"€{value:,.2f}"


# ==========================================
# Executive Dashboard
# ==========================================

def render_executive_dashboard(
    dashboard_data,
    filter_context
):

    metrics = calculate_executive_metrics(
        dashboard_data,
        filter_context
    )

    advanced = dashboard_data["advanced_quality"]

    scope = filter_context["scope"]

    st.caption(
        f"Analytical reference date: "
        f"{metrics['reference_date']} | "
        "Synthetic demonstration dataset"
    )

    # ======================================
    # Selected Analytical Scope
    # ======================================

    st.subheader("Analytical Scope")

    cols = st.columns(5)

    for col, label, key in zip(
        cols,
        [
            "Companies",
            "Departments",
            "Processes",
            "KPIs",
            "Measurements"
        ],
        [
            "companies",
            "departments",
            "processes",
            "kpis",
            "measurements"
        ]
    ):

        col.metric(
            label,
            format_number(metrics[key], 0)
        )

    st.divider()

    # ======================================
    # Executive Performance Indicators
    # ======================================

    st.subheader("Quality Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Integrated Quality Score",
        format_number(metrics["iqs"])
    )

    col2.metric(
        "Conformity Rate",
        format_percentage(metrics["conformity"])
    )

    col3.metric(
        "Statistical Stability",
        format_percentage(metrics["stability"])
    )

    col4.metric(
        "Recorded COPQ",
        format_euro(metrics["copq"])
    )

    st.caption(
        f"IQS scope: {metrics['iqs_scope']} | "
        f"Classification: "
        f"{metrics['iqs_classification']}"
    )

    if pd.isna(metrics["iqs"]):

        st.info(
            "IQS is currently available only at "
            "global and company levels."
        )

    if (
        metrics["evaluated_measurements"]
        != metrics["measurements"]
    ):

        st.warning(
            "Statistical evaluation coverage is incomplete "
            "or differs from the selected database records."
        )

    # ======================================
    # Operational Performance
    # ======================================

    st.subheader("Operational Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "NC Closure Rate",
        format_percentage(metrics["nc_closure_rate"])
    )

    col2.metric(
        "Pending NCs",
        int(metrics["nc_pending"])
    )

    col3.metric(
        "CAPA On-Time Rate",
        format_percentage(metrics["capa_on_time_rate"])
    )

    col4.metric(
        "Overdue CAPA",
        int(metrics["capa_overdue"])
    )

    # ======================================
    # Risk and Decision Support
    # ======================================

    st.subheader("Risk & Decision Support")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Critical Review Processes",
        int(metrics["critical_review"])
    )

    col2.metric(
        "FMEA Risks to Investigate",
        int(metrics["risks_investigation"])
    )

    col3.metric(
        "Recommendations",
        metrics["recommendations"]
    )

    col4.metric(
        "Action Packages",
        metrics["action_packages"]
    )

    st.divider()

    # ======================================
    # Interactive Performance Charts
    # ======================================

    st.subheader("Interactive Quality Analysis")

    chart_left, chart_right = st.columns(2)

    # Company IQS Ranking

    company_ranking = advanced[
        "iqs_company_ranking"
    ].copy()

    company_ranking = company_ranking.loc[
        company_ranking["company_id"].isin(
            scope["company_ids"]
        )
    ].sort_values("IQS")

    with chart_left:

        st.markdown("**Company Quality Ranking**")

        st.caption(
            "Whole-company IQS values for companies "
            "represented in the selection."
        )

        fig = px.bar(
            company_ranking,
            x="IQS",
            y="company_name",
            orientation="h",
            text_auto=".2f",
            color_discrete_sequence=["#31567B"],
            labels={
                "company_name": "Company",
                "IQS": "Quality Score"
            }
        )

        fig.update_xaxes(range=[0, 100])

        fig.update_layout(
            showlegend=False,
            height=350,
            margin=dict(l=10, r=10, t=10, b=10)
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    # Process Priority Distribution

    with chart_right:

        st.markdown("**Process Investigation Priority**")

        ranking = metrics["process_ranking"]

        priority_counts = (
            ranking["Final_Priority"]
            .value_counts()
            .rename_axis("Priority")
            .reset_index(name="Processes")
        )

        fig = px.pie(
            priority_counts,
            names="Priority",
            values="Processes",
            hole=0.55,
            color="Priority",
            color_discrete_map={
                "Critical Review": "#B91C1C",
                "Critical": "#DC2626",
                "High": "#EA580C",
                "Medium": "#D4A72C",
                "Low": "#33966B",
                "Not Evaluable": "#94A3B8"
            }
        )

        fig.update_traces(
            textinfo="value+percent"
        )

        fig.update_layout(
            height=350,
            margin=dict(l=10, r=10, t=10, b=10)
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    # ======================================
    # Operational and Economic Charts
    # ======================================

    chart_left, chart_right = st.columns(2)

    with chart_left:

        st.markdown("**Operational Performance Rates**")

        performance = pd.DataFrame({

            "Indicator": [
                "Conformity",
                "Statistical Stability",
                "NC Closure",
                "CAPA Closure",
                "CAPA On-Time"
            ],

            "Rate": [
                metrics["conformity"],
                metrics["stability"],
                metrics["nc_closure_rate"],
                metrics["capa_closure_rate"],
                metrics["capa_on_time_rate"]
            ]
        })

        fig = px.bar(
            performance.dropna(subset=["Rate"]),
            x="Rate",
            y="Indicator",
            orientation="h",
            text_auto=".2f",
            color_discrete_sequence=["#648BBB"]
        )

        fig.update_xaxes(
            range=[0, 110],
            ticksuffix="%"
        )

        fig.update_layout(
            height=350,
            showlegend=False,
            margin=dict(l=10, r=10, t=10, b=10)
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    with chart_right:

        st.markdown("**Recorded COPQ by Company**")

        processes = metrics["process_ranking"]

        economic = (
            processes.groupby(
                "company_name",
                as_index=False
            )["Total_COPQ"]
            .sum(min_count=1)
            .sort_values("Total_COPQ")
        )

        fig = px.bar(
            economic,
            x="Total_COPQ",
            y="company_name",
            orientation="h",
            text_auto=",.0f",
            color_discrete_sequence=["#D97706"],
            labels={
                "Total_COPQ": "Recorded COPQ (€)",
                "company_name": "Company"
            }
        )

        fig.update_layout(
            height=350,
            showlegend=False,
            margin=dict(l=10, r=10, t=10, b=10)
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    st.divider()

    # ======================================
    # Process Investigation Priorities
    # ======================================

    st.subheader("Top Process Investigation Priorities")

    top_processes = (
        metrics["process_ranking"]
        .dropna(subset=["Investigation_Rank"])
        .sort_values("Investigation_Rank")
        .head(10)
    )

    st.dataframe(
        top_processes[[
            "Investigation_Rank",
            "company_name",
            "process_name",
            "PPS",
            "Final_Priority",
            "Main_Priority_Driver"
        ]].round(2),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "Investigation ranks preserve their original "
        "global analytical positions."
    )

    # ======================================
    # Dynamic Management Findings
    # ======================================

    st.subheader("Management Insights")

    if metrics["critical_review"] > 0:

        st.error(
            f"{metrics['critical_review']} selected processes "
            "require critical review under QDIS rules."
        )

    if (
        pd.notna(metrics["stability"])
        and metrics["stability"] < 90
    ):

        st.warning(
            f"Only {metrics['stability']:.2f}% of evaluable KPIs "
            "have no implemented SPC instability signals."
        )

    if metrics["capa_overdue"] > 0:

        st.warning(
            f"{metrics['capa_overdue']} CAPA actions "
            "are overdue."
        )

    if metrics["nc_critical_pending"] > 0:

        st.error(
            f"{metrics['nc_critical_pending']} critical "
            "non-conformities remain pending."
        )

    if metrics["action_packages"] > 0:

        st.info(
            f"{metrics['action_packages']} proposed action packages, "
            f"including {metrics['critical_action_packages']} "
            "critical packages, are available for human review."
        )

    # ======================================
    # System Information
    # ======================================

    with st.expander("System & Data Source Information"):

        database = dashboard_data["database"]

        source_summary = pd.DataFrame({

            "Source": [
                "SQLite Database",
                "Advanced Quality Results",
                "Statistical Quality Results",
                "Data Quality Results"
            ],

            "Tables": [
                len(database),
                len(advanced),
                1,
                len(dashboard_data["data_quality"])
            ],

            "Status": [
                "Loaded",
                "Integrity verified at load",
                "Loaded",
                "Loaded"
            ]
        })

        st.dataframe(
            source_summary,
            hide_index=True,
            width="stretch"
        )

    st.caption(
        "QDIS indicators and recommendations support "
        "human decisions. They do not establish verified "
        "root causes or corrective action effectiveness."
    )
