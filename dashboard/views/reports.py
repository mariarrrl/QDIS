
# ==========================================
# QDIS - Reports & Export Dashboard
# ==========================================

import io
import zipfile

import pandas as pd
import streamlit as st

from core.config import (
    DATA_QUALITY_DIR,
    STATISTICAL_DIR,
    ADVANCED_QUALITY_DIR
)


REPORT_CATALOG = {

    "Data Quality Report": {
        "folder": DATA_QUALITY_DIR,
        "filename": "data_quality_report.html"
    },

    "Statistical Quality Report": {
        "folder": STATISTICAL_DIR,
        "filename": "statistical_quality_report.html"
    },

    "Advanced Quality Management Report": {
        "folder": ADVANCED_QUALITY_DIR,
        "filename": "advanced_quality_management_report.html"
    }
}


def create_report_zip(folder):

    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer,
        mode="w",
        compression=zipfile.ZIP_DEFLATED
    ) as archive:

        for path in sorted(folder.rglob("*")):

            if path.is_file() and not path.is_symlink():

                archive.write(
                    path,
                    arcname=path.relative_to(folder)
                )

    return buffer.getvalue()


def render_reports_dashboard(
    dashboard_data,
    filter_context
):

    advanced = dashboard_data["advanced_quality"]

    metadata = dashboard_data["metadata"]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Analytical Tables",
        len(advanced)
    )

    c2.metric(
        "Analytical Rows",
        sum(len(df) for df in advanced.values())
    )

    c3.metric(
        "Advanced Charts",
        len(list(
            (ADVANCED_QUALITY_DIR / "charts")
            .rglob("*.png")
        ))
    )

    st.caption(
        f"Reference date: {metadata['reference_date']} | "
        f"Export generated: {metadata['generated_at']}"
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Reports",
        "Analytical Data",
        "Chart Gallery",
        "Selected Data Export"
    ])

    # ======================================
    # Reports
    # ======================================

    with tab1:

        st.subheader("Available Quality Reports")

        for index, (name, config) in enumerate(
            REPORT_CATALOG.items()
        ):

            folder = config["folder"]

            report_path = folder / config["filename"]

            with st.container(border=True):

                st.subheader(name)

                if report_path.is_file():

                    st.success("Report available")

                    st.caption(
                        f"HTML file size: "
                        f"{report_path.stat().st_size / 1024:,.1f} KB"
                    )

                    st.download_button(
                        "Download HTML",
                        report_path.read_bytes(),
                        file_name=report_path.name,
                        mime="text/html",
                        key=f"report_html_{index}"
                    )

                    if st.button(
                        "Prepare complete ZIP",
                        key=f"prepare_zip_{index}"
                    ):

                        archive = create_report_zip(folder)

                        st.download_button(
                            "Download complete report package",
                            archive,
                            file_name=f"{folder.name}.zip",
                            mime="application/zip",
                            key=f"report_zip_{index}"
                        )

                else:

                    st.warning("Report not found.")

        st.info(
            "Use the complete ZIP package when the HTML "
            "report references external charts or CSV files."
        )

    # ======================================
    # Analytical Data
    # ======================================

    with tab2:

        st.subheader("Advanced Quality Data Catalog")

        catalog = pd.DataFrame([
            {
                "Table": name,
                "Rows": len(df),
                "Columns": len(df.columns)
            }
            for name, df in advanced.items()
        ])

        st.dataframe(
            catalog,
            hide_index=True,
            width="stretch"
        )

        selected = st.selectbox(
            "Select analytical table",
            list(advanced),
            key="reports_analytical_table"
        )

        table = advanced[selected]

        st.caption(
            "Original global analytical result."
        )

        st.dataframe(
            table,
            hide_index=True,
            width="stretch"
        )

        st.download_button(
            "Download analytical CSV",
            table.to_csv(index=False)
            .encode("utf-8-sig"),
            file_name=f"{selected}.csv",
            mime="text/csv",
            key="reports_analytical_download"
        )

    # ======================================
    # Chart Gallery
    # ======================================

    with tab3:

        charts_dir = ADVANCED_QUALITY_DIR / "charts"

        folders = sorted([
            folder for folder in charts_dir.iterdir()
            if folder.is_dir()
        ]) if charts_dir.is_dir() else []

        if not folders:

            st.warning("No chart directories available.")

        else:

            selected_folder = st.selectbox(
                "Chart category",
                folders,
                format_func=lambda path: (
                    path.name.replace("_", " ").title()
                ),
                key="reports_chart_category"
            )

            chart_files = sorted(
                selected_folder.glob("*.png")
            )

            st.caption(
                "Charts represent the original "
                "global analytical results."
            )

            st.metric("Available Charts", len(chart_files))

            for index in range(0, len(chart_files), 2):

                cols = st.columns(2)

                for column, chart in zip(
                    cols,
                    chart_files[index:index + 2]
                ):

                    with column:

                        st.image(
                            str(chart),
                            caption=chart.stem.replace(
                                "_", " "
                            ).title(),
                            width="stretch"
                        )

                        st.download_button(
                            "Download PNG",
                            chart.read_bytes(),
                            file_name=chart.name,
                            mime="image/png",
                            key=f"chart_{chart.stem}"
                        )

    # ======================================
    # Selected Data Export
    # ======================================

    with tab4:

        st.subheader("Export Active Analytical Scope")

        database = filter_context["database"]

        statistical = filter_context["statistical"]

        scope = filter_context["scope"]

        export_tables = {
            f"database_{name}": df
            for name, df in database.items()
        }

        export_tables["statistical_results"] = statistical

        export_tables["process_ranking"] = (
            advanced["process_priority_ranking"].loc[
                advanced["process_priority_ranking"]
                ["process_id"].isin(scope["process_ids"])
            ]
        )

        export_tables["recommendations"] = (
            advanced["dss_recommendations"].loc[
                advanced["dss_recommendations"]
                ["Process_ID"].isin(scope["process_ids"])
            ]
        )

        export_tables["action_plan"] = (
            advanced["integrated_action_plan"].loc[
                advanced["integrated_action_plan"]
                ["Process_ID"].isin(scope["process_ids"])
            ]
        )

        catalog = pd.DataFrame([
            {
                "Table": name,
                "Rows": len(df)
            }
            for name, df in export_tables.items()
        ])

        st.dataframe(
            catalog,
            hide_index=True,
            width="stretch"
        )

        buffer = io.BytesIO()

        with zipfile.ZipFile(
            buffer,
            mode="w",
            compression=zipfile.ZIP_DEFLATED
        ) as archive:

            for name, df in export_tables.items():

                archive.writestr(
                    f"{name}.csv",
                    df.to_csv(index=False)
                    .encode("utf-8-sig")
                )

        st.download_button(
            "Download selected dataset ZIP",
            buffer.getvalue(),
            file_name="qdis_selected_scope.zip",
            mime="application/zip",
            key="reports_scope_zip"
        )
