
# ==========================================
# QDIS - Generic Data Import Dashboard
# ==========================================

import io
import sys
import hashlib

import pandas as pd
import streamlit as st
import plotly.express as px

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

sys.path.insert(
    0,
    str(BASE_DIR / "data_import")
)

from import_engine import (
    REQUIRED_COLUMNS,
    OPTIONAL_COLUMNS,
    read_input_file,
    get_excel_sheets,
    suggest_column_mapping,
    apply_column_mapping,
    validate_measurements,
    import_valid_records,
    load_external_database,
    create_sample_template
)


def download_csv(df, filename, key):

    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{filename}.csv",
        mime="text/csv",
        key=key
    )


# ==========================================
# Import Workflow
# ==========================================

def render_import_workflow():

    uploaded = st.file_uploader(

        "Upload measurement dataset",

        type=["csv", "xlsx"],

        key="external_upload"

    )

    if uploaded is None:

        st.info("Upload a CSV or Excel file to begin.")

        return

    content = uploaded.getvalue()

    file_key = hashlib.sha256(
        content
    ).hexdigest()[:16]

    sheet_name = 0
    separator = ","
    encoding = "utf-8-sig"

    try:

        if uploaded.name.lower().endswith(".xlsx"):

            sheets = get_excel_sheets(content)

            sheet_name = st.selectbox(
                "Excel worksheet",
                sheets,
                key=f"sheet_{file_key}"
            )

        else:

            separator = st.selectbox(
                "CSV separator",
                [",", ";", "\t", "|"],
                key=f"separator_{file_key}"
            )

            encoding = st.selectbox(
                "File encoding",
                ["utf-8-sig", "cp1252", "latin-1"],
                key=f"encoding_{file_key}"
            )

        df = read_input_file(
            content,
            uploaded.name,
            sheet_name=sheet_name,
            separator=separator,
            encoding=encoding
        )

    except Exception as error:

        st.error(str(error))

        return

    st.subheader("1. Source Data Preview")

    c1, c2 = st.columns(2)

    c1.metric("Source Records", len(df))

    c2.metric("Source Columns", len(df.columns))

    st.dataframe(
        df.head(100),
        hide_index=True,
        width="stretch"
    )

    # ======================================
    # Column Mapping
    # ======================================

    st.subheader("2. Column Mapping")

    suggested = suggest_column_mapping(df)

    options = [None] + list(df.columns)

    mapping = {}

    mapping_key = hashlib.sha256(
        repr((
            file_key,
            sheet_name,
            separator,
            encoding,
            list(df.columns)
        )).encode()
    ).hexdigest()[:16]

    for heading, columns in [

        ("Required Fields", REQUIRED_COLUMNS),

        ("Optional Fields", OPTIONAL_COLUMNS)

    ]:

        st.markdown(f"**{heading}**")

        left, right = st.columns(2)

        for index, field in enumerate(columns):

            container = (
                left if index % 2 == 0 else right
            )

            mapping[field] = container.selectbox(

                field.replace("_", " ").title(),

                options,

                index=options.index(
                    suggested.get(field)
                ),

                format_func=lambda value: (
                    "Not mapped"
                    if value is None
                    else value
                ),

                key=f"map_{mapping_key}_{field}"

            )

    missing_required = [

        field for field in REQUIRED_COLUMNS

        if mapping[field] is None

    ]

    if missing_required:

        st.warning(
            "Map all required fields before continuing."
        )

        st.write(missing_required)

        return

    # ======================================
    # Validation Settings
    # ======================================

    st.subheader("3. Data Validation")

    date_format = st.radio(

        "Date interpretation",

        ["Day first (DD/MM/YYYY)",
         "Month first (MM/DD/YYYY)"],

        horizontal=True,

        key="import_date_format"

    )

    decimal_separator = st.radio(

        "Decimal separator",

        [".", ","],

        horizontal=True,

        key="import_decimal"

    )

    try:

        mapped = apply_column_mapping(
            df,
            mapping
        )

        valid, rejected, errors, summary = (
            validate_measurements(
                mapped,
                dayfirst=date_format.startswith("Day"),
                decimal_separator=decimal_separator
            )
        )

    except Exception as error:

        st.error(str(error))

        return

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Valid Records",
        summary["Valid_Records"]
    )

    c2.metric(
        "Rejected Records",
        summary["Rejected_Records"]
    )

    c3.metric(
        "Validation Errors",
        summary["Validation_Errors"]
    )

    c4.metric(
        "Acceptance Rate",
        f"{summary['Acceptance_Rate']:.2f}%"
    )

    validation_chart = pd.DataFrame({

        "Status": ["Valid", "Rejected"],

        "Records": [len(valid), len(rejected)]

    })

    fig = px.pie(

        validation_chart,

        names="Status",

        values="Records",

        hole=0.55,

        color="Status",

        color_discrete_map={
            "Valid": "#33966B",
            "Rejected": "#B91C1C"
        }

    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    valid_tab, error_tab, rejected_tab = st.tabs([

        "Valid Records",

        "Validation Errors",

        "Rejected Records"

    ])

    with valid_tab:

        st.dataframe(
            valid,
            hide_index=True,
            width="stretch"
        )

        download_csv(
            valid,
            "validated_records",
            "import_valid_csv"
        )

    with error_tab:

        if errors.empty:

            st.success("No validation errors detected.")

        else:

            st.dataframe(
                errors,
                hide_index=True,
                width="stretch"
            )

            download_csv(
                errors,
                "validation_errors",
                "import_errors_csv"
            )

    with rejected_tab:

        st.dataframe(
            rejected,
            hide_index=True,
            width="stretch"
        )

        download_csv(
            rejected,
            "rejected_records",
            "import_rejected_csv"
        )

    # ======================================
    # Confirm Import
    # ======================================

    st.subheader("4. Confirm Database Import")

    st.info(

        "Valid measurements will be imported into "
        "qdis_external.db. The original QDIS database "
        "will not be modified. Existing business keys "
        "will be skipped, not overwritten."

    )

    if valid.empty:

        st.warning("No valid records to import.")

        return

    if not rejected.empty:

        st.warning(
            f"{len(rejected)} rejected records "
            "will not be imported."
        )

    confirmation_key = hashlib.sha256(
        valid.to_csv(index=False).encode()
    ).hexdigest()[:16]

    confirmed = st.checkbox(

        "I have reviewed the validation results "
        "and confirm the import of valid records.",

        key=f"confirm_{confirmation_key}"

    )

    if st.button(

        "Import into External Database",

        disabled=not confirmed,

        type="primary",

        key=f"execute_{confirmation_key}"

    ):

        try:

            result = import_valid_records(
                valid,
                uploaded.name
            )

            st.success(result["Status"])

            c1, c2 = st.columns(2)

            c1.metric(
                "Inserted Records",
                result["Inserted"]
            )

            c2.metric(
                "Skipped Records",
                result["Skipped"]
            )

            st.caption(
                f"Import ID: {result['Import_ID']}"
            )

        except Exception as error:

            st.error(str(error))


# ==========================================
# External Data Explorer
# ==========================================

def render_external_explorer():

    measurements, history = load_external_database()

    if measurements.empty:

        st.info("No external records imported yet.")

        return

    companies = sorted(
        measurements["company_name"].unique()
    )

    selected_company = st.selectbox(
        "External company",
        ["All companies"] + companies,
        key="external_company"
    )

    selected = measurements.copy()

    if selected_company != "All companies":

        selected = selected.loc[
            selected["company_name"]
            .eq(selected_company)
        ]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Measurements", len(selected))

    c2.metric(
        "Companies",
        selected["company_name"].nunique()
    )

    c3.metric(
        "Out of Specification",
        int(
            selected["conformity_status"]
            .eq("Out of Specification").sum()
        )
    )

    c4.metric(
        "Not Evaluable",
        int(
            selected["conformity_status"]
            .eq("Not Evaluable").sum()
        )
    )

    counts = (
        selected["conformity_status"]
        .value_counts()
        .rename_axis("Status")
        .reset_index(name="Records")
    )

    fig = px.bar(

        counts,

        x="Status",

        y="Records",

        color="Status",

        text_auto=True,

        color_discrete_map={

            "Conforming": "#33966B",

            "Out of Specification": "#B91C1C",

            "Not Evaluable": "#94A3B8"

        }

    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    kpi_fields = [
        "company_name",
        "department_name",
        "process_name",
        "kpi_name",
        "unit"
    ]

    groups = selected[
        kpi_fields
    ].fillna("").drop_duplicates()

    labels = groups.apply(
        lambda row: " | ".join(
            str(value) for value in row
        ),
        axis=1
    )

    selected_index = st.selectbox(

        "Select measurement series",

        groups.index.tolist(),

        format_func=lambda index: labels.loc[index],

        key="external_kpi"

    )

    row = groups.loc[selected_index]

    series = selected.copy()

    for field in kpi_fields:

        series = series.loc[
            series[field].fillna("").eq(row[field])
        ]

    fig = px.line(

        series.sort_values("measurement_date"),

        x="measurement_date",

        y="measured_value",

        markers=True,

        title="External Measurement Time Series"

    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.dataframe(
        selected,
        hide_index=True,
        width="stretch"
    )

    download_csv(
        selected,
        "external_measurements",
        "external_measurements_csv"
    )


# ==========================================
# Import History
# ==========================================

def render_import_history():

    measurements, history = load_external_database()

    c1, c2 = st.columns(2)

    c1.metric("Import Batches", len(history))

    c2.metric("Stored Measurements", len(measurements))

    st.dataframe(
        history,
        hide_index=True,
        width="stretch"
    )

    download_csv(
        history,
        "import_history",
        "external_history_csv"
    )


# ==========================================
# Main Dashboard
# ==========================================

def render_data_import_dashboard(
    dashboard_data,
    filter_context
):

    st.caption(
        "Generic Data Import & External Data Management"
    )

    st.info(
        "External data are stored separately. "
        "The original global filters and analytical "
        "reports do not apply to this database."
    )

    tab1, tab2, tab3, tab4 = st.tabs([

        "Import Data",

        "External Data Explorer",

        "Import History",

        "Templates"

    ])

    with tab1:

        render_import_workflow()

    with tab2:

        render_external_explorer()

    with tab3:

        render_import_history()

    with tab4:

        st.subheader("Standard Measurement Template")

        template = create_sample_template()

        st.dataframe(
            template,
            hide_index=True,
            width="stretch"
        )

        st.download_button(

            "Download CSV Template",

            template.to_csv(index=False)
            .encode("utf-8-sig"),

            file_name="import_template.csv",

            mime="text/csv",

            key="external_template_csv"

        )

        buffer = io.BytesIO()

        template.to_excel(
            buffer,
            index=False,
            engine="openpyxl"
        )

        st.download_button(

            "Download Excel Template",

            buffer.getvalue(),

            file_name="import_template.xlsx",

            mime=(
                "application/vnd.openxmlformats-"
                "officedocument.spreadsheetml.sheet"
            ),

            key="external_template_excel"

        )

        st.write("**Required columns:**")

        st.write(REQUIRED_COLUMNS)

        st.write("**Optional columns:**")

        st.write(OPTIONAL_COLUMNS)
