
# ==========================================
# QDIS - Data Quality Dashboard
# ==========================================

import pandas as pd
import streamlit as st
import plotly.express as px

from core.config import DATA_QUALITY_DIR


# ==========================================
# Display Utilities
# ==========================================

def normalize_name(value):

    return "".join(
        character.lower()
        for character in str(value)
        if character.isalnum()
    )


def find_column(dataframe, candidates):

    normalized = {
        normalize_name(column): column
        for column in dataframe.columns
    }

    for candidate in candidates:

        key = normalize_name(candidate)

        if key in normalized:
            return normalized[key]

    return None


def readable_title(name):

    return name.replace("_", " ").title()


# ==========================================
# Data Quality Score Detection
# ==========================================

def find_dimension_scores(results):

    for name, dataframe in results.items():

        dimension_column = find_column(
            dataframe,
            [
                "Dimension",
                "Quality Dimension",
                "Data Quality Dimension"
            ]
        )

        score_column = find_column(
            dataframe,
            [
                "Score",
                "Score %",
                "Dimension Score",
                "Dimension Score %",
                "Quality Score"
            ]
        )

        weight_column = find_column(
            dataframe,
            [
                "Weight",
                "Weight %",
                "Dimension Weight"
            ]
        )

        if not all([
            dimension_column,
            score_column,
            weight_column
        ]):
            continue

        dimensions = dataframe[[
            dimension_column,
            score_column,
            weight_column
        ]].copy()

        dimensions.columns = [
            "Dimension",
            "Score",
            "Weight"
        ]

        dimensions = dimensions.loc[
            ~dimensions["Dimension"].map(
                normalize_name
            ).isin([
                "total",
                "overall",
                "global",
                "dataqualityscore",
                "overallscore",
                "globaldataqualityscore"
            ])
        ].copy()

        for column in ["Score", "Weight"]:

            dimensions[column] = pd.to_numeric(
                dimensions[column]
                .astype(str)
                .str.replace("%", "", regex=False),
                errors="coerce"
            )

        if len(dimensions) != 6:
            continue

        if dimensions[["Score", "Weight"]].isna().any().any():
            continue

        if not dimensions["Score"].between(0, 100).all():
            continue

        if not dimensions["Weight"].gt(0).all():
            continue

        weight_sum = dimensions["Weight"].sum()

        if abs(weight_sum - 1) < 0.001:

            dimensions["Weight"] *= 100

        elif abs(weight_sum - 100) >= 0.001:

            continue

        dimensions["Weighted_Contribution"] = (
            dimensions["Score"] *
            dimensions["Weight"] / 100
        )

        return dimensions, name

    return None, None


# ==========================================
# Data Profiling for Selected Records
# ==========================================

def calculate_selected_profiling(database):

    records = []

    for table_name, dataframe in database.items():

        for column in dataframe.columns:

            total = len(dataframe)

            missing = int(
                dataframe[column].isna().sum()
            )

            non_null = total - missing

            records.append({

                "Table": table_name,
                "Column": column,
                "Data_Type": str(
                    dataframe[column].dtype
                ),
                "Total_Values": total,
                "Non_Null_Values": non_null,
                "Missing_Values": missing,

                "Missing_Pct": (
                    100 * missing / total
                    if total > 0 else None
                ),

                "Unique_Values": dataframe[column]
                .nunique(dropna=True),

                "Completeness_Pct": (
                    100 * non_null / total
                    if total > 0 else None
                )

            })

    return pd.DataFrame(records)


# ==========================================
# Main Data Quality Dashboard
# ==========================================

def render_data_quality_dashboard(
    dashboard_data,
    filter_context
):

    results = dashboard_data["data_quality"]

    database = filter_context["database"]

    global_database = dashboard_data["database"]

    profiling = calculate_selected_profiling(
        database
    )

    st.caption(
        "Global data quality audit and "
        "interactive database exploration"
    )

    # ======================================
    # Dashboard Tabs
    # ======================================

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Overview",
        "Data Profiling",
        "Validation Results",
        "Database Explorer",
        "Reports & Export"
    ])

    # ======================================
    # Tab 1 - Global Audit Overview
    # ======================================

    with tab1:

        st.subheader("Global Data Quality Audit")

        st.info(
            "Audit results represent the complete "
            "previously evaluated dataset. "
            "Global filters do not recalculate "
            "the audit score."
        )

        dimensions, source = find_dimension_scores(
            results
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Database Tables",
            len(global_database)
        )

        col2.metric(
            "Database Records",
            f"{sum(len(df) for df in global_database.values()):,}"
        )

        col3.metric(
            "Audit Result Tables",
            len(results)
        )

        if dimensions is not None:

            score = dimensions[
                "Weighted_Contribution"
            ].sum()

            col4.metric(
                "Data Quality Score",
                f"{score:.2f}"
            )

            if score >= 95:
                classification = "Excellent"

            elif score >= 85:
                classification = "Good"

            elif score >= 70:
                classification = "Needs Improvement"

            else:
                classification = "Poor"

            st.caption(
                f"Classification: {classification} | "
                f"Source: {source}"
            )

            st.subheader("Data Quality Dimensions")

            fig = px.bar(
                dimensions,
                x="Score",
                y="Dimension",
                orientation="h",
                text_auto=".2f",
                color="Score",
                color_continuous_scale="RdYlGn",
                range_color=[0, 100],
                hover_data=[
                    "Weight",
                    "Weighted_Contribution"
                ]
            )

            fig.update_xaxes(
                range=[0, 110],
                ticksuffix="%"
            )

            fig.update_layout(
                height=400,
                coloraxis_showscale=False,
                margin=dict(
                    l=10, r=10, t=10, b=10
                )
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

            st.dataframe(
                dimensions.round(2),
                hide_index=True,
                width="stretch"
            )

        else:

            col4.metric(
                "Data Quality Score",
                "N/A"
            )

            st.warning(
                "The dimension score table could not "
                "be identified automatically. "
                "Inspect the exported audit tables "
                "in Validation Results."
            )

        st.subheader("Audit Data Sources")

        catalog = pd.DataFrame([

            {
                "Table": name,
                "Rows": len(df),
                "Columns": len(df.columns)
            }

            for name, df in results.items()

        ])

        st.dataframe(
            catalog,
            hide_index=True,
            width="stretch"
        )

    # ======================================
    # Tab 2 - Selected Data Profiling
    # ======================================

    with tab2:

        st.subheader("Selected Scope Data Profiling")

        st.caption(
            "Calculated dynamically from the records "
            "included in the active global filters."
        )

        total_cells = int(
            profiling["Total_Values"].sum()
        )

        missing_cells = int(
            profiling["Missing_Values"].sum()
        )

        completeness = (
            100 * (total_cells - missing_cells)
            / total_cells
            if total_cells > 0 else None
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Selected Records",
            f"{sum(len(df) for df in database.values()):,}"
        )

        col2.metric(
            "Total Cells",
            f"{total_cells:,}"
        )

        col3.metric(
            "Missing Cells",
            f"{missing_cells:,}"
        )

        col4.metric(
            "Raw Completeness",
            f"{completeness:.2f}%"
            if completeness is not None
            else "N/A"
        )

        st.info(
            "Raw completeness includes expected "
            "missing values, such as closure dates "
            "for open records and optional notes. "
            "It is not the audited completeness score."
        )

        selected_table = st.selectbox(
            "Select table for profiling",
            ["All tables"] + list(database),
            key="dq_profile_table"
        )

        display_profile = profiling.copy()

        if selected_table != "All tables":

            display_profile = display_profile.loc[
                display_profile["Table"].eq(
                    selected_table
                )
            ]

        missing_profile = display_profile.loc[
            display_profile["Missing_Values"].gt(0)
        ].copy()

        if not missing_profile.empty:

            missing_profile["Field"] = (
                missing_profile["Table"] + "." +
                missing_profile["Column"]
            )

            missing_profile = (
                missing_profile
                .sort_values("Missing_Pct")
            )

            fig = px.bar(
                missing_profile,
                x="Missing_Pct",
                y="Field",
                orientation="h",
                text_auto=".1f",
                hover_data=["Missing_Values"],
                color_discrete_sequence=[
                    "#D97706"
                ]
            )

            fig.update_xaxes(
                range=[0, 110],
                ticksuffix="%"
            )

            fig.update_layout(
                height=max(
                    300,
                    len(missing_profile) * 35
                )
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        else:

            st.success(
                "No missing values in the "
                "selected profiling records."
            )

        st.dataframe(
            display_profile.round(2),
            hide_index=True,
            width="stretch"
        )

    # ======================================
    # Tab 3 - Audit Validation Results
    # ======================================

    with tab3:

        st.subheader("Global Audit Results")

        st.caption(
            "Previously exported validation results. "
            "These tables are not filtered by company."
        )

        selected_result = st.selectbox(
            "Select audit result",
            list(results.keys()),
            format_func=readable_title,
            key="dq_validation_table"
        )

        audit_table = results[selected_result]

        status_column = find_column(
            audit_table,
            ["Result", "Status", "Validation Result"]
        )

        if status_column is not None:

            statuses = (
                audit_table[status_column]
                .fillna("Unknown")
                .astype(str)
                .str.upper()
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Count")
            )

            fig = px.bar(
                statuses,
                x="Status",
                y="Count",
                color="Status",
                text_auto=True,
                color_discrete_map={
                    "PASS": "#33966B",
                    "FAIL": "#B91C1C",
                    "REVIEW": "#D97706",
                    "UNKNOWN": "#94A3B8"
                }
            )

            fig.update_layout(
                height=320,
                showlegend=False
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        st.dataframe(
            audit_table,
            hide_index=True,
            width="stretch"
        )

        st.download_button(
            "Download audit table",
            audit_table.to_csv(index=False)
            .encode("utf-8-sig"),
            file_name=f"{selected_result}.csv",
            mime="text/csv",
            key="dq_download_audit"
        )

    # ======================================
    # Tab 4 - Database Explorer
    # ======================================

    with tab4:

        st.subheader("Database Explorer")

        st.caption(
            "Read-only exploration of the "
            "selected organizational scope."
        )

        selected_database_table = st.selectbox(
            "Database table",
            list(database.keys()),
            key="dq_database_table"
        )

        table = database[
            selected_database_table
        ].copy()

        col1, col2 = st.columns(2)

        col1.metric("Rows", len(table))
        col2.metric("Columns", len(table.columns))

        selected_columns = st.multiselect(
            "Visible columns",
            list(table.columns),
            default=list(table.columns),
            key=f"dq_columns_{selected_database_table}"
        )

        search = st.text_input(
            "Search records",
            placeholder="Enter text or an identifier",
            key="dq_database_search"
        )

        if search.strip():

            search_mask = table.astype(str).apply(
                lambda column: column.str.contains(
                    search.strip(),
                    case=False,
                    regex=False,
                    na=False
                )
            ).any(axis=1)

            table = table.loc[search_mask]

        if selected_columns:

            visible_table = table[selected_columns]

            st.caption(
                f"Matching records: {len(visible_table):,}"
            )

            st.dataframe(
                visible_table,
                hide_index=True,
                width="stretch"
            )

            st.download_button(
                "Download selected records",
                visible_table.to_csv(index=False)
                .encode("utf-8-sig"),
                file_name=(
                    f"qdis_{selected_database_table}.csv"
                ),
                mime="text/csv",
                key="dq_download_database"
            )

        else:

            st.warning(
                "Select at least one visible column."
            )

    # ======================================
    # Tab 5 - Reports and Export
    # ======================================

    with tab5:

        st.subheader("Data Quality Reports")

        report_path = (
            DATA_QUALITY_DIR /
            "data_quality_report.html"
        )

        if report_path.is_file():

            st.success(
                "Data Quality Report available."
            )

            st.download_button(
                "Download Data Quality Report",
                report_path.read_bytes(),
                file_name="data_quality_report.html",
                mime="text/html",
                key="dq_download_html"
            )

        else:

            st.warning(
                "Data Quality HTML report not found."
            )

        st.subheader("Export Selected Data Profiling")

        st.download_button(
            "Download profiling results",
            profiling.to_csv(index=False)
            .encode("utf-8-sig"),
            file_name="selected_data_profiling.csv",
            mime="text/csv",
            key="dq_download_profiling"
        )

        st.subheader("Available Audit Tables")

        for name, dataframe in results.items():

            with st.expander(
                readable_title(name)
            ):

                st.caption(
                    f"{len(dataframe)} rows | "
                    f"{len(dataframe.columns)} columns"
                )

                st.download_button(
                    "Download CSV",
                    dataframe.to_csv(index=False)
                    .encode("utf-8-sig"),
                    file_name=f"{name}.csv",
                    mime="text/csv",
                    key=f"dq_export_{name}"
                )

    st.divider()

    st.caption(
        "Data quality results represent implemented "
        "validation rules and do not independently "
        "establish source accuracy."
    )

