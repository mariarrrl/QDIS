
# ==========================================
# QDIS - Statistical Quality Dashboard
# ==========================================

import pandas as pd
import streamlit as st
import plotly.express as px

from core.config import STATISTICAL_DIR

from core.statistical_charts import (
    prepare_kpi_measurements,
    create_imr_chart,
    create_distribution_chart,
    create_qq_chart,
    create_capability_chart
)


# ==========================================
# Formatting Utilities
# ==========================================

def format_value(value, decimals=2):

    if pd.isna(value):
        return "N/A"

    return f"{value:,.{decimals}f}"


def format_rate(numerator, denominator):

    if denominator == 0:
        return "N/A"

    return f"{100 * numerator / denominator:.2f}%"


# ==========================================
# Main Statistical Dashboard
# ==========================================

def render_statistical_dashboard(
    dashboard_data,
    filter_context
):

    results = filter_context["statistical"].copy()

    database = filter_context["database"]

    st.caption(
        "Interactive statistical quality engineering "
        "using analytical results generated in R."
    )

    if results.empty:

        st.warning(
            "No statistical results for the selected scope."
        )

        return

    # ======================================
    # Select KPI
    # ======================================

    kpi_options = results["KPI_ID"].tolist()

    kpi_labels = {

        row["KPI_ID"]: (
            f"ID {row['KPI_ID']} | "
            f"{row['Company']} | "
            f"{row['Process']} | "
            f"{row['KPI']}"
        )

        for _, row in results.iterrows()

    }

    if st.session_state.get(
        "statistical_selected_kpi"
    ) not in kpi_options:

        st.session_state[
            "statistical_selected_kpi"
        ] = kpi_options[0]

    selected_kpi = st.selectbox(
        "Select KPI for detailed analysis",
        options=kpi_options,
        format_func=lambda value: kpi_labels[value],
        key="statistical_selected_kpi"
    )

    result = results.loc[
        results["KPI_ID"].eq(selected_kpi)
    ].iloc[0]

    try:

        measurements = prepare_kpi_measurements(
            database,
            selected_kpi
        )

        if len(measurements) != int(
            result["Measurements"]
        ):
            raise ValueError(
                "Measurement count differs from R results."
            )

    except ValueError as error:

        st.error(str(error))
        return

    # ======================================
    # Dashboard Tabs
    # ======================================

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([

        "Statistical Overview",
        "KPI Explorer",
        "SPC Control Charts",
        "Normality Analysis",
        "Capability & Performance",
        "Results & Export"

    ])

    # ======================================
    # Tab 1 - Statistical Overview
    # ======================================

    with tab1:

        st.subheader("Statistical Quality Overview")

        total_kpis = len(results)

        total_measurements = results[
            "Measurements"
        ].sum()

        evaluated_measurements = results.loc[
            results["OOS_Count"].notna(),
            "Measurements"
        ].sum()

        total_oos = results[
            "OOS_Count"
        ].sum(min_count=1)

        stable = results["Stability"].eq(
            "No implemented SPC signals"
        ).sum()

        unstable = results["Stability"].eq(
            "Signals of instability"
        ).sum()

        non_normal = results["Normality"].eq(
            "Normality rejected"
        ).sum()

        conformity = (

            100 * (
                1 - total_oos / evaluated_measurements
            )

            if evaluated_measurements > 0
            else float("nan")

        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("KPIs", total_kpis)

        col2.metric(
            "Measurements",
            format_value(total_measurements, 0)
        )

        col3.metric(
            "Conformity",
            f"{conformity:.2f}%"
            if pd.notna(conformity)
            else "N/A"
        )

        col4.metric(
            "OOS Measurements",
            format_value(total_oos, 0)
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Statistical Stability",
            format_rate(stable, stable + unstable)
        )

        col2.metric(
            "KPIs with Instability",
            int(unstable)
        )

        col3.metric(
            "Normality Rejected",
            int(non_normal)
        )

        col4.metric(
            "Nelson-Flagged Points",
            int(results["Nelson_Flagged"].sum())
        )

        chart_left, chart_right = st.columns(2)

        for column, field, title in [

            (
                chart_left,
                "Stability",
                "Statistical Stability"
            ),

            (
                chart_right,
                "Normality",
                "Normality Assessment"
            )

        ]:

            with column:

                counts = (
                    results[field]
                    .fillna("Not Evaluable")
                    .value_counts()
                    .rename_axis("Classification")
                    .reset_index(name="KPIs")
                )

                fig = px.pie(
                    counts,
                    names="Classification",
                    values="KPIs",
                    hole=0.50,
                    title=title,
                    color="Classification",
                    color_discrete_map={
                        "Signals of instability": "#B91C1C",
                        "No implemented SPC signals": "#33966B",
                        "Normality rejected": "#D97706",
                        "Normality not rejected": "#648BBB",
                        "Not Evaluable": "#94A3B8"
                    }
                )

                fig.update_layout(height=380)

                st.plotly_chart(
                    fig,
                    width="stretch"
                )

        # Nelson Rule Analysis

        st.subheader("Nelson Rule Activations")

        nelson = pd.DataFrame({

            "Rule": [
                f"Rule {i}"
                for i in range(1, 9)
            ],

            "Flagged_Points": [

                results[f"Nelson_R{i}"].sum()

                for i in range(1, 9)

            ],

            "Affected_KPIs": [

                results[f"Nelson_R{i}"].gt(0).sum()

                for i in range(1, 9)

            ]

        })

        fig = px.bar(
            nelson,
            x="Rule",
            y="Flagged_Points",
            text_auto=True,
            hover_data=["Affected_KPIs"],
            color_discrete_sequence=["#648BBB"]
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "Rule counts can overlap. Their sum does not "
            "represent unique flagged measurements."
        )

        # Top statistical priorities

        st.subheader("Highest OOS KPI Rates")

        priorities = results.sort_values(
            ["OOS_Rate", "Nelson_Flagged"],
            ascending=False
        ).head(10)

        st.dataframe(
            priorities[[
                "KPI_ID",
                "Company",
                "Process",
                "KPI",
                "OOS_Rate",
                "Nelson_Flagged",
                "Cpk",
                "Ppk",
                "Stability"
            ]].round(3),
            hide_index=True,
            width="stretch"
        )

    # ======================================
    # Tab 2 - KPI Explorer
    # ======================================

    with tab2:

        st.subheader(str(result["KPI"]))

        st.caption(
            f"{result['Company']} | "
            f"{result['Department']} | "
            f"{result['Process']}"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Measurements",
            int(result["Measurements"])
        )

        col2.metric(
            "Mean",
            format_value(result["Mean"])
        )

        col3.metric(
            "Target",
            format_value(result["Target"])
        )

        col4.metric(
            "Conformity",
            f"{result['Conformity']:.2f}%"
            if pd.notna(result["Conformity"])
            else "N/A"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Lower Spec. Limit",
            format_value(result["LSL"])
        )

        col2.metric(
            "Upper Spec. Limit",
            format_value(result["USL"])
        )

        col3.metric(
            "Overall Sigma",
            format_value(
                result["Sigma_Overall"], 4
            )
        )

        col4.metric(
            "Within Sigma",
            format_value(
                result["Sigma_Within"], 4
            )
        )

        st.subheader("Measurement Time Series")

        fig = px.line(
            measurements,
            x="measurement_date",
            y="measured_value",
            markers=True,
            labels={
                "measurement_date": "Date",
                "measured_value": str(result["Unit"])
            }
        )

        fig.update_traces(
            line_color="#31567B"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.dataframe(
            measurements,
            hide_index=True,
            width="stretch"
        )

    # ======================================
    # Tab 3 - SPC Control Charts
    # ======================================

    with tab3:

        st.subheader("SPC Control Charts")

        st.caption(
            "Control limits retrieved from "
            "the statistical analysis performed in R."
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Individual OOC",
            int(result["Individual_OOC"])
        )

        col2.metric(
            "Moving Range OOC",
            int(result["MR_OOC"])
        )

        col3.metric(
            "Nelson-Flagged Points",
            int(result["Nelson_Flagged"])
        )

        fig = create_imr_chart(
            measurements,
            result
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.subheader("Nelson Rule Summary")

        rule_summary = pd.DataFrame({

            "Rule": [
                f"Nelson Rule {i}"
                for i in range(1, 9)
            ],

            "Flagged_Points": [

                result[f"Nelson_R{i}"]

                for i in range(1, 9)

            ]

        })

        st.dataframe(
            rule_summary,
            hide_index=True,
            width="stretch"
        )

        if result["Stability"] == "Signals of instability":

            st.warning(
                "Statistical instability signals detected. "
                "Investigate potential special causes."
            )

        else:

            st.info(
                str(result["Stability"]) +
                ". Absence of signals does not prove stability."
            )

        st.caption(
            "Red markers identify control-limit exceedances. "
            "Nelson rules are shown as summary counts, "
            "not individual measurement flags."
        )

    # ======================================
    # Tab 4 - Normality Analysis
    # ======================================

    with tab4:

        st.subheader("Normality Analysis")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Shapiro-Wilk W",
            format_value(
                result["Shapiro_W"], 4
            )
        )

        col2.metric(
            "P-value",
            f"{result['Shapiro_P_Value']:.3e}"
            if pd.notna(result["Shapiro_P_Value"])
            else "N/A"
        )

        col3.metric(
            "Skewness",
            format_value(
                result["Skewness"], 4
            )
        )

        col4.metric(
            "Kurtosis",
            format_value(
                result["Kurtosis"], 4
            )
        )

        chart_left, chart_right = st.columns(2)

        with chart_left:

            st.markdown("**Observed Distribution**")

            st.plotly_chart(
                create_distribution_chart(
                    measurements,
                    result
                ),
                width="stretch"
            )

        with chart_right:

            st.markdown("**Normal Q-Q Plot**")

            st.plotly_chart(
                create_qq_chart(measurements),
                width="stretch"
            )

        if result["Normality"] == "Normality rejected":

            st.warning(
                "The R normality analysis rejected "
                "the normal distribution hypothesis."
            )

        elif result["Normality"] == "Normality not rejected":

            st.info(
                "Insufficient evidence to reject normality. "
                "This does not prove normality."
            )

        else:

            st.info(str(result["Normality"]))

        st.caption(
            "Normality assessment should consider "
            "independence, measurement boundaries "
            "and process stability."
        )

    # ======================================
    # Tab 5 - Capability & Performance
    # ======================================

    with tab5:

        st.subheader("Process Capability & Performance")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Cp",
            format_value(result["Cp"], 4)
        )

        col2.metric(
            "Cpk",
            format_value(result["Cpk"], 4)
        )

        col3.metric(
            "Pp",
            format_value(result["Pp"], 4)
        )

        col4.metric(
            "Ppk",
            format_value(result["Ppk"], 4)
        )

        st.plotly_chart(
            create_capability_chart(result),
            width="stretch"
        )

        capability_summary = pd.DataFrame({

            "Indicator": [
                "Within Sigma",
                "Overall Sigma",
                "Sigma Ratio",
                "Cpu",
                "Cpl",
                "Ppu",
                "Ppl",
                "Below LSL",
                "Above USL"
            ],

            "Value": [

                result["Sigma_Within"],
                result["Sigma_Overall"],
                result["Sigma_Ratio"],
                result["Cpu"],
                result["Cpl"],
                result["Ppu"],
                result["Ppl"],
                result["Below_LSL"],
                result["Above_USL"]

            ]

        })

        st.dataframe(
            capability_summary.round(4),
            hide_index=True,
            width="stretch"
        )

        st.write(
            "**Capability classification:**",
            result["Capability_Classification"]
        )

        st.write(
            "**Performance classification:**",
            result["Performance_Classification"]
        )

        st.write(
            "**Interpretation:**",
            result["Interpretation"]
        )

        if result["Interpretation"] == "Exploratory results only":

            st.warning(
                "Capability and performance indices "
                "must be interpreted as exploratory results."
            )

        warnings = result.get("Warnings")

        if pd.notna(warnings) and str(warnings).strip():

            st.info(str(warnings))

    # ======================================
    # Tab 6 - Results & Export
    # ======================================

    with tab6:

        st.subheader("Selected Statistical Results")

        st.dataframe(
            results,
            hide_index=True,
            width="stretch"
        )

        st.download_button(
            "Download selected statistical results",
            results.to_csv(index=False).encode("utf-8-sig"),
            file_name="selected_statistical_results.csv",
            mime="text/csv",
            key="stat_download_results"
        )

        st.download_button(
            "Download selected KPI measurements",
            measurements.to_csv(index=False)
            .encode("utf-8-sig"),
            file_name=f"kpi_{selected_kpi}_measurements.csv",
            mime="text/csv",
            key="stat_download_measurements"
        )

        report_path = (
            STATISTICAL_DIR /
            "statistical_quality_report.html"
        )

        if report_path.is_file():

            st.download_button(
                "Download Statistical Quality HTML",
                report_path.read_bytes(),
                file_name=report_path.name,
                mime="text/html",
                key="stat_download_html"
            )

            st.caption(
                "The original HTML report may require its "
                "associated chart files to display correctly."
            )

    st.divider()

    st.caption(
        "Statistical results support process investigation "
        "and require appropriate methodological interpretation."
    )
