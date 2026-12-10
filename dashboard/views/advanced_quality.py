
# ==========================================
# QDIS - Advanced Quality Dashboard
# ==========================================

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px

from core.metrics import calculate_executive_metrics


COLORS = {
    "Critical": "#B91C1C",
    "Critical Review": "#B91C1C",
    "High": "#EA580C",
    "Medium": "#D4A72C",
    "Low": "#33966B",
    "Closed": "#33966B",
    "Open": "#B91C1C",
    "In Progress": "#D97706",
    "Not Evaluable": "#94A3B8"
}


# ==========================================
# Shared Utilities
# ==========================================

def show_table(df, filename, key):

    st.dataframe(
        df,
        hide_index=True,
        width="stretch"
    )

    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{filename}.csv",
        mime="text/csv",
        key=key
    )


def fmt(value, decimals=2, suffix=""):

    if pd.isna(value):
        return "N/A"

    return f"{value:,.{decimals}f}{suffix}"


def show_distribution(df, column, title, key):

    counts = (
        df[column]
        .fillna("Unknown")
        .value_counts()
        .rename_axis(column)
        .reset_index(name="Count")
    )

    fig = px.bar(
        counts,
        x=column,
        y="Count",
        color=column,
        text_auto=True,
        title=title,
        color_discrete_map=COLORS
    )

    fig.update_layout(
        height=380,
        showlegend=False
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key=key
    )


def show_global_tables(advanced, names, prefix):

    st.info(
        "These tables represent the original global "
        "analytical results and are not filtered."
    )

    for name in names:

        if name in advanced:

            with st.expander(
                name.replace("_", " ").title()
            ):

                show_table(
                    advanced[name],
                    name,
                    f"{prefix}_{name}"
                )


def prepare_organization(database):

    return (
        database["processes"][[
            "process_id",
            "process_name",
            "department_id"
        ]]
        .merge(
            database["departments"][[
                "department_id",
                "department_name",
                "company_id"
            ]],
            on="department_id",
            validate="many_to_one"
        )
        .merge(
            database["companies"][[
                "company_id",
                "company_name"
            ]],
            on="company_id",
            validate="many_to_one"
        )
    )


# ==========================================
# 1. Non-Conformity Management
# ==========================================

def render_nc_dashboard(dashboard_data, filter_context):

    db = filter_context["database"]

    advanced = dashboard_data["advanced_quality"]

    metrics = calculate_executive_metrics(
        dashboard_data,
        filter_context
    )

    nc = db["non_conformities"].merge(
        prepare_organization(db),
        on="process_id",
        validate="many_to_one"
    )

    reference_date = pd.Timestamp(
        metrics["reference_date"]
    )

    nc["detected_date"] = pd.to_datetime(
        nc["detected_date"]
    )

    nc["closed_date"] = pd.to_datetime(
        nc["closed_date"]
    )

    nc["Pending_Age_Days"] = (
        reference_date - nc["detected_date"]
    ).dt.days.where(
        nc["status"].isin(["Open", "In Progress"])
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total NCs", len(nc))
    c2.metric("Pending NCs", metrics["nc_pending"])
    c3.metric(
        "Closure Rate",
        fmt(metrics["nc_closure_rate"], suffix="%")
    )
    c4.metric(
        "Critical Pending",
        metrics["nc_critical_pending"]
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Overview",
        "Root Causes",
        "NC Explorer",
        "Global Results"
    ])

    with tab1:

        left, right = st.columns(2)

        with left:
            show_distribution(
                nc, "severity",
                "NC Severity", "nc_severity"
            )

        with right:
            show_distribution(
                nc, "status",
                "NC Status", "nc_status"
            )

        pending = nc.loc[
            nc["status"].isin(["Open", "In Progress"])
        ]

        st.subheader("Pending Non-Conformities")

        severity_order = {
            "Critical": 4,
            "High": 3,
            "Medium": 2,
            "Low": 1
        }

        pending = pending.assign(
            Severity_Order=pending["severity"].map(
                severity_order
            )
        ).sort_values(
            ["Severity_Order", "Pending_Age_Days"],
            ascending=False
        )

        show_table(
            pending.drop(columns="Severity_Order"),
            "pending_non_conformities",
            "nc_pending_download"
        )

    with tab2:

        st.subheader("Root Cause Analysis")

        root = (
            nc.groupby("root_cause", dropna=False)
            .agg(
                Total_NCs=("nc_id", "count"),
                Total_COPQ=("cost", "sum")
            )
            .reset_index()
        )

        metric = st.radio(
            "Pareto metric",
            ["Total_NCs", "Total_COPQ"],
            horizontal=True,
            key="nc_pareto_metric"
        )

        root = root.sort_values(
            metric, ascending=False
        )

        total = root[metric].sum()

        root["Cumulative_Pct"] = (
            100 * root[metric].cumsum() / total
            if total > 0 else np.nan
        )

        fig = px.bar(
            root,
            x="root_cause",
            y=metric,
            text_auto=".2f",
            color_discrete_sequence=["#31567B"],
            title="Recorded Root Cause Ranking"
        )

        st.plotly_chart(fig, width="stretch")

        show_table(
            root,
            "selected_root_causes",
            "nc_root_download"
        )

        st.caption(
            "Recorded root causes require independent "
            "investigation and verification."
        )

    with tab3:

        status = st.multiselect(
            "NC status",
            sorted(nc["status"].dropna().unique()),
            default=sorted(
                nc["status"].dropna().unique()
            ),
            key="nc_status_filter"
        )

        severity = st.multiselect(
            "Severity",
            sorted(nc["severity"].dropna().unique()),
            default=sorted(
                nc["severity"].dropna().unique()
            ),
            key="nc_severity_filter"
        )

        selected = nc.loc[
            nc["status"].isin(status)
            & nc["severity"].isin(severity)
        ]

        show_table(
            selected,
            "selected_non_conformities",
            "nc_explorer_download"
        )

    with tab4:

        show_global_tables(
            advanced,
            [
                "nc_overview",
                "nc_severity",
                "nc_company",
                "nc_aging",
                "nc_priorities",
                "root_cause_analysis",
                "root_cause_frequency_pareto",
                "root_cause_cost_pareto"
            ],
            "nc_global"
        )


# ==========================================
# 2. CAPA Management
# ==========================================

def render_capa_dashboard(dashboard_data, filter_context):

    db = filter_context["database"]

    advanced = dashboard_data["advanced_quality"]

    metrics = calculate_executive_metrics(
        dashboard_data,
        filter_context
    )

    capa = db["capa"].merge(
        db["non_conformities"][[
            "nc_id",
            "process_id",
            "severity"
        ]],
        on="nc_id",
        validate="many_to_one"
    ).merge(
        prepare_organization(db),
        on="process_id",
        validate="many_to_one"
    )

    reference_date = pd.Timestamp(
        metrics["reference_date"]
    )

    for column in [
        "opened_date", "due_date", "closed_date"
    ]:

        capa[column] = pd.to_datetime(
            capa[column], errors="coerce"
        )

    capa["Is_Overdue"] = (
        capa["status"].isin(["Open", "In Progress"])
        & capa["due_date"].lt(reference_date)
    )

    capa["Overdue_Days"] = (
        reference_date - capa["due_date"]
    ).dt.days.where(capa["Is_Overdue"])

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total CAPA", len(capa))
    c2.metric("Overdue CAPA", metrics["capa_overdue"])
    c3.metric(
        "Closure Rate",
        fmt(metrics["capa_closure_rate"], suffix="%")
    )
    c4.metric(
        "On-Time Rate",
        fmt(metrics["capa_on_time_rate"], suffix="%")
    )

    tab1, tab2, tab3 = st.tabs([
        "Performance",
        "CAPA Explorer",
        "Global Results"
    ])

    with tab1:

        left, right = st.columns(2)

        with left:
            show_distribution(
                capa, "status",
                "CAPA Status", "capa_status"
            )

        with right:
            show_distribution(
                capa, "action_type",
                "CAPA Action Types", "capa_types"
            )

        st.subheader("Overdue Actions")

        overdue = capa.loc[
            capa["Is_Overdue"]
        ].sort_values(
            "Overdue_Days",
            ascending=False
        )

        show_table(
            overdue,
            "overdue_capa",
            "capa_overdue_download"
        )

        st.warning(
            "CAPA closure does not demonstrate "
            "corrective action effectiveness."
        )

    with tab2:

        only_overdue = st.checkbox(
            "Show overdue actions only",
            key="capa_only_overdue"
        )

        selected = capa.copy()

        if only_overdue:
            selected = selected.loc[
                selected["Is_Overdue"]
            ]

        responsible = st.multiselect(
            "Responsible",
            sorted(
                capa["responsible"].dropna().unique()
            ),
            default=sorted(
                capa["responsible"].dropna().unique()
            ),
            key="capa_responsible_filter"
        )

        selected = selected.loc[
            selected["responsible"].isin(responsible)
        ]

        show_table(
            selected,
            "selected_capa",
            "capa_explorer_download"
        )

    with tab3:

        show_global_tables(
            advanced,
            [
                "capa_overview",
                "capa_company",
                "capa_action_type",
                "capa_responsible",
                "capa_priorities",
                "nc_capa_consistency",
                "capa_effectiveness"
            ],
            "capa_global"
        )


# ==========================================
# 3. FMEA & Risk Management
# ==========================================

def render_fmea_dashboard(dashboard_data, filter_context):

    db = filter_context["database"]

    advanced = dashboard_data["advanced_quality"]

    risks = db["risks"].merge(
        prepare_organization(db),
        on="process_id",
        validate="many_to_one"
    )

    risks["Calculated_RPN"] = (
        risks["severity"]
        * risks["occurrence"]
        * risks["detection"]
    )

    risks["Risk_Level"] = pd.cut(
        risks["Calculated_RPN"],
        bins=[0, 49, 99, 199, 1000],
        labels=["Low", "Medium", "High", "Critical"]
    )

    risks["Requires_Investigation"] = (
        risks["Calculated_RPN"].ge(100)
        | risks["severity"].ge(9)
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Risks", len(risks))

    c2.metric(
        "Investigation Required",
        int(risks["Requires_Investigation"].sum())
    )

    c3.metric(
        "Critical Risks",
        int(risks["Risk_Level"].eq("Critical").sum())
    )

    c4.metric(
        "Maximum RPN",
        fmt(risks["Calculated_RPN"].max(), 0)
    )

    tab1, tab2, tab3 = st.tabs([
        "Risk Overview",
        "FMEA Explorer",
        "Global Results"
    ])

    with tab1:

        left, right = st.columns(2)

        with left:

            show_distribution(
                risks,
                "Risk_Level",
                "FMEA Risk Distribution",
                "fmea_distribution"
            )

        with right:

            matrix = pd.crosstab(
                risks["severity"],
                risks["occurrence"]
            ).reindex(
                index=range(1, 11),
                columns=range(1, 11),
                fill_value=0
            )

            fig = px.imshow(
                matrix,
                text_auto=True,
                aspect="auto",
                origin="lower",
                color_continuous_scale="Blues",
                labels={
                    "x": "Occurrence",
                    "y": "Severity",
                    "color": "Risk Count"
                },
                title="Severity-Occurrence Matrix"
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        st.subheader("Investigation Priorities")

        priorities = risks.loc[
            risks["Requires_Investigation"]
        ].sort_values(
            ["severity", "Calculated_RPN"],
            ascending=False
        )

        show_table(
            priorities,
            "fmea_priorities",
            "fmea_priorities_download"
        )

    with tab2:

        min_severity = st.slider(
            "Minimum severity",
            1, 10, 1,
            key="fmea_severity"
        )

        min_rpn = st.slider(
            "Minimum RPN",
            1, 1000, 1,
            key="fmea_rpn"
        )

        selected = risks.loc[
            risks["severity"].ge(min_severity)
            & risks["Calculated_RPN"].ge(min_rpn)
        ]

        show_table(
            selected,
            "selected_fmea_risks",
            "fmea_explorer_download"
        )

    with tab3:

        show_global_tables(
            advanced,
            [
                "fmea_overview",
                "fmea_company",
                "fmea_priorities"
            ],
            "fmea_global"
        )

    st.caption(
        "FMEA thresholds are internal QDIS criteria. "
        "Residual risk and mitigation effectiveness "
        "require independent verification."
    )


# ==========================================
# 4. Economic Performance
# ==========================================

def render_copq_dashboard(dashboard_data, filter_context):

    db = filter_context["database"]

    advanced = dashboard_data["advanced_quality"]

    metrics = calculate_executive_metrics(
        dashboard_data,
        filter_context
    )

    scope = filter_context["scope"]

    processes = advanced["copq_process"].loc[
        advanced["copq_process"]["process_id"].isin(
            scope["process_ids"]
        )
    ].copy()

    nc = db["non_conformities"].copy()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Recorded COPQ",
        fmt(metrics["copq"], suffix=" EUR")
    )

    c2.metric(
        "COPQ / 1000 Measurements",
        fmt(metrics["copq_per_1000"], suffix=" EUR")
    )

    c3.metric(
        "Average NC Cost",
        fmt(nc["cost"].mean(), suffix=" EUR")
    )

    c4.metric(
        "Maximum NC Cost",
        fmt(nc["cost"].max(), suffix=" EUR")
    )

    tab1, tab2, tab3 = st.tabs([
        "Economic Overview",
        "Savings Simulator",
        "Global Results"
    ])

    with tab1:

        processes["Process_Label"] = (
            processes["company_name"] + " | "
            + processes["process_name"]
        )

        top = (
            processes
            .sort_values("Total_COPQ", ascending=False)
            .head(15)
            .sort_values("Total_COPQ")
        )

        fig = px.bar(
            top,
            x="Total_COPQ",
            y="Process_Label",
            orientation="h",
            text_auto=",.0f",
            color_discrete_sequence=["#D97706"],
            title="Highest Recorded Process Costs"
        )

        fig.update_layout(height=550)

        st.plotly_chart(fig, width="stretch")

        nc["Month"] = pd.to_datetime(
            nc["detected_date"]
        ).dt.to_period("M").astype(str)

        monthly = (
            nc.groupby("Month", as_index=False)
            ["cost"].sum()
        )

        fig = px.line(
            monthly,
            x="Month",
            y="cost",
            markers=True,
            title="Recorded COPQ by Detection Month"
        )

        st.plotly_chart(fig, width="stretch")

        st.caption(
            "April 2026 contains partial-month data "
            "in the current synthetic dataset."
        )

        show_table(
            processes,
            "selected_process_copq",
            "copq_process_download"
        )

    with tab2:

        st.subheader("Hypothetical Savings Scenario")

        reduction = st.slider(
            "Assumed COPQ reduction (%)",
            0, 100, 20,
            key="copq_reduction"
        )

        investment = st.number_input(
            "Improvement investment (EUR)",
            min_value=0.0,
            value=5000.0,
            step=500.0,
            key="copq_investment"
        )

        baseline = metrics["copq"]

        gross = baseline * reduction / 100

        net = gross - investment

        roi = (
            100 * net / investment
            if investment > 0 else np.nan
        )

        projected = baseline - gross

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Gross Potential Savings",
            fmt(gross, suffix=" EUR")
        )

        c2.metric(
            "Net Potential Savings",
            fmt(net, suffix=" EUR")
        )

        c3.metric(
            "Hypothetical ROI",
            fmt(roi, suffix="%")
        )

        c4.metric(
            "Projected COPQ",
            fmt(projected, suffix=" EUR")
        )

        comparison = pd.DataFrame({
            "Scenario": [
                "Baseline COPQ",
                "Projected COPQ",
                "Investment"
            ],
            "EUR": [
                baseline,
                projected,
                investment
            ]
        })

        fig = px.bar(
            comparison,
            x="Scenario",
            y="EUR",
            color="Scenario",
            text_auto=",.0f"
        )

        st.plotly_chart(fig, width="stretch")

        st.warning(
            "This is a hypothetical future scenario, "
            "not a financial forecast or recovery "
            "of historical costs."
        )

    with tab3:

        show_global_tables(
            advanced,
            [
                "copq_overview",
                "copq_company",
                "copq_department",
                "copq_process",
                "copq_monthly",
                "copq_simulation"
            ],
            "copq_global"
        )


# ==========================================
# 5. Integrated Quality Score
# ==========================================

def render_iqs_dashboard(dashboard_data, filter_context):

    advanced = dashboard_data["advanced_quality"]

    scope = filter_context["scope"]

    metrics = calculate_executive_metrics(
        dashboard_data,
        filter_context
    )

    ranking = advanced["iqs_company_ranking"].loc[
        advanced["iqs_company_ranking"]
        ["company_id"].isin(scope["company_ids"])
    ].copy()

    dimensions = [
        "Conformity_Score",
        "Stability_Score",
        "NC_Management_Score",
        "CAPA_Performance_Score",
        "Risk_Management_Score",
        "Economic_Score"
    ]

    c1, c2, c3 = st.columns(3)

    c1.metric("IQS", fmt(metrics["iqs"]))
    c2.metric("Classification", metrics["iqs_classification"])
    c3.metric("Scope", metrics["iqs_scope"])

    st.info(
        "IQS values represent whole-company or global "
        "evaluations. Department and process selections "
        "do not recalculate IQS."
    )

    tab1, tab2, tab3 = st.tabs([
        "Company Ranking",
        "Sensitivity Analysis",
        "Global Results"
    ])

    with tab1:

        fig = px.bar(
            ranking.sort_values("IQS"),
            x="IQS",
            y="company_name",
            orientation="h",
            text_auto=".2f",
            color_discrete_sequence=["#31567B"]
        )

        fig.update_xaxes(range=[0, 100])

        st.plotly_chart(fig, width="stretch")

        if not ranking.empty:

            heatmap = ranking.set_index(
                "company_name"
            )[dimensions]

            heatmap.columns = [
                column.replace("_Score", "")
                .replace("_", " ")
                for column in dimensions
            ]

            fig = px.imshow(
                heatmap,
                text_auto=".1f",
                aspect="auto",
                color_continuous_scale="RdYlGn",
                zmin=0,
                zmax=100,
                title="Quality Dimension Heatmap"
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        show_table(
            ranking,
            "selected_iqs_ranking",
            "iqs_ranking_download"
        )

    with tab2:

        sensitivity = advanced["iqs_sensitivity"].loc[
            advanced["iqs_sensitivity"]["company_id"].isin(
                scope["company_ids"]
            )
        ].copy()

        scenarios = sensitivity["Scenario"].unique()

        fig = px.line(
            sensitivity,
            x="Scenario",
            y="IQS",
            color="company_name",
            markers=True,
            category_orders={
                "Scenario": list(scenarios)
            },
            title="IQS Weighting Sensitivity"
        )

        st.plotly_chart(fig, width="stretch")

        fig = px.line(
            sensitivity,
            x="Scenario",
            y="Rank",
            color="company_name",
            markers=True,
            category_orders={
                "Scenario": list(scenarios)
            },
            title="Original Ranking Sensitivity"
        )

        fig.update_yaxes(
            autorange="reversed",
            dtick=1
        )

        st.plotly_chart(fig, width="stretch")

        show_table(
            sensitivity,
            "iqs_sensitivity",
            "iqs_sensitivity_download"
        )

    with tab3:

        show_global_tables(
            advanced,
            [
                "integrated_statistical_performance",
                "integrated_quality_data",
                "iqs_global_scores",
                "iqs_dimensions",
                "iqs_robustness"
            ],
            "iqs_global"
        )


# ==========================================
# 6. Process Prioritization
# ==========================================

def render_pps_dashboard(dashboard_data, filter_context):

    advanced = dashboard_data["advanced_quality"]

    scope = filter_context["scope"]

    ranking = advanced["process_priority_ranking"].loc[
        advanced["process_priority_ranking"]
        ["process_id"].isin(scope["process_ids"])
    ].copy()

    ranking = ranking.sort_values(
        "Investigation_Rank",
        na_position="last"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Processes", len(ranking))

    c2.metric(
        "Average PPS",
        fmt(ranking["PPS"].mean())
    )

    c3.metric(
        "Maximum PPS",
        fmt(ranking["PPS"].max())
    )

    c4.metric(
        "Critical Review",
        int(
            ranking["Final_Priority"]
            .eq("Critical Review").sum()
        )
    )

    tab1, tab2, tab3 = st.tabs([
        "Process Ranking",
        "Process Explorer",
        "Global Results"
    ])

    with tab1:

        left, right = st.columns(2)

        with left:

            show_distribution(
                ranking,
                "PPS_Classification",
                "Numerical PPS",
                "pps_numerical"
            )

        with right:

            show_distribution(
                ranking,
                "Final_Priority",
                "Final Investigation Priority",
                "pps_final"
            )

        ranking["Process_Label"] = (
            ranking["company_name"]
            + " | "
            + ranking["process_name"]
        )

        top = ranking.dropna(
            subset=["Investigation_Rank"]
        ).head(15).iloc[::-1]

        fig = px.bar(
            top,
            x="PPS",
            y="Process_Label",
            orientation="h",
            color="Final_Priority",
            color_discrete_map=COLORS,
            text_auto=".2f",
            title="Top Investigation Priorities"
        )

        fig.update_xaxes(range=[0, 100])

        fig.update_layout(height=550)

        st.plotly_chart(fig, width="stretch")

        st.caption(
            "Investigation ranks preserve their "
            "original global positions."
        )

        show_table(
            ranking[[
                "Investigation_Rank",
                "PPS_Rank",
                "company_name",
                "process_name",
                "PPS",
                "PPS_Classification",
                "Final_Priority",
                "Escalation_Reasons",
                "Main_Priority_Driver"
            ]],
            "selected_process_ranking",
            "pps_ranking_download"
        )

    with tab2:

        if ranking.empty:

            st.warning("No processes available.")

        else:

            options = ranking["process_id"].tolist()

            labels = ranking.set_index(
                "process_id"
            )["process_name"].to_dict()

            selected = st.selectbox(
                "Select process",
                options,
                format_func=lambda value: (
                    f"ID {value} | {labels[value]}"
                ),
                key="pps_process_explorer"
            )

            row = ranking.loc[
                ranking["process_id"].eq(selected)
            ].iloc[0]

            c1, c2, c3 = st.columns(3)

            c1.metric("PPS", fmt(row["PPS"]))
            c2.metric("Final Priority", row["Final_Priority"])
            c3.metric(
                "Investigation Rank",
                fmt(row["Investigation_Rank"], 0)
            )

            dimension_names = [
                "Non_Conformity_Priority",
                "Instability_Priority",
                "Pending_Severity_Priority",
                "CAPA_Priority",
                "FMEA_Priority",
                "Economic_Priority"
            ]

            dimension_data = pd.DataFrame({

                "Dimension": [
                    name.replace("_Priority", "")
                    .replace("_", " ")
                    for name in dimension_names
                ],

                "Score": [
                    row[name]
                    for name in dimension_names
                ]
            })

            fig = px.bar(
                dimension_data,
                x="Score",
                y="Dimension",
                orientation="h",
                text_auto=".2f",
                color="Score",
                color_continuous_scale="RdYlGn_r",
                range_color=[0, 100]
            )

            fig.update_xaxes(range=[0, 100])

            st.plotly_chart(
                fig,
                width="stretch"
            )

            st.subheader("Escalation Reasons")

            if row["Final_Priority"] == "Critical Review":

                st.error(str(row["Escalation_Reasons"]))

            else:

                st.info(str(row["Escalation_Reasons"]))

            st.subheader("Process Evidence")

            st.dataframe(
                pd.DataFrame({
                    "Indicator": [
                        "OOS Rate (%)",
                        "Pending NCs",
                        "Critical Pending NCs",
                        "Overdue CAPA",
                        "Maximum RPN",
                        "Recorded COPQ (EUR)"
                    ],
                    "Value": [
                        row["OOS_Rate"],
                        row["Pending_NCs"],
                        row["Critical_Pending"],
                        row["Overdue_CAPA"],
                        row["Maximum_RPN"],
                        row["Total_COPQ"]
                    ]
                }),
                hide_index=True,
                width="stretch"
            )

    with tab3:

        show_global_tables(
            advanced,
            [
                "process_priority_data",
                "process_data_validation",
                "pps_overview"
            ],
            "pps_global"
        )


# ==========================================
# Advanced Quality Page Router
# ==========================================

ADVANCED_PAGES = {
    "Non-Conformities": render_nc_dashboard,
    "CAPA Management": render_capa_dashboard,
    "FMEA & Risks": render_fmea_dashboard,
    "Economic Performance": render_copq_dashboard,
    "Integrated Quality Score": render_iqs_dashboard,
    "Process Prioritization": render_pps_dashboard
}


def render_advanced_dashboard(
    selected_page,
    dashboard_data,
    filter_context
):

    reference_date = dashboard_data[
        "metadata"
    ]["reference_date"]

    st.caption(
        f"Analytical reference date: {reference_date} | "
        "Synthetic demonstration dataset"
    )

    renderer = ADVANCED_PAGES.get(selected_page)

    if renderer is None:
        st.error("Unknown advanced quality module.")
        return

    renderer(
        dashboard_data,
        filter_context
    )
