
# ==========================================
# QDIS - Advanced Quality Management Report
# ==========================================

from pathlib import Path
from datetime import datetime
import hashlib
import json
import html
import webbrowser

import pandas as pd
import numpy as np


# ==========================================
# Project Configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

REPORT_DIR = BASE_DIR / "reports" / "advanced_quality"

EXPORT_DIR = REPORT_DIR / "data"

CHARTS_DIR = REPORT_DIR / "charts"

EXPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# Advanced Quality Data Export
# ==========================================

def export_advanced_quality_data(tables, reference_date):

    if not tables:
        raise ValueError("No tables provided for export.")

    manifest_records = []

    for table_name, dataframe in tables.items():

        if not isinstance(dataframe, pd.DataFrame):
            raise TypeError(
                f"{table_name} is not a pandas DataFrame."
            )

        if not table_name.replace("_", "").isalnum():
            raise ValueError(
                f"Invalid table name: {table_name}"
            )

        file_path = EXPORT_DIR / f"{table_name}.csv"

        dataframe.to_csv(
            file_path,
            index=False,
            encoding="utf-8-sig"
        )

        file_hash = hashlib.sha256(
            file_path.read_bytes()
        ).hexdigest()

        manifest_records.append({
            "Table": table_name,
            "Filename": file_path.name,
            "Rows": len(dataframe),
            "Columns": len(dataframe.columns),
            "File_Size_Bytes": file_path.stat().st_size,
            "SHA256": file_hash
        })

    manifest_df = pd.DataFrame(manifest_records)

    manifest_path = EXPORT_DIR / "export_manifest.csv"

    manifest_df.to_csv(
        manifest_path,
        index=False,
        encoding="utf-8-sig"
    )

    metadata = {
        "project": "QDIS",
        "module": "Advanced Quality Management",
        "reference_date": str(
            pd.Timestamp(reference_date).date()
        ),
        "generated_at": datetime.now().astimezone().isoformat(),
        "total_tables": len(manifest_df),
        "total_exported_rows": int(
            manifest_df["Rows"].sum()
        )
    }

    metadata_path = EXPORT_DIR / "export_metadata.json"

    metadata_path.write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    print("\n" + "=" * 75)
    print("QDIS - ADVANCED QUALITY DATA EXPORT")
    print("=" * 75)

    print(
        manifest_df.drop(columns=["SHA256"])
        .to_string(index=False)
    )

    print("\nTotal exported tables:", len(manifest_df))

    print(
        "Total exported rows:",
        manifest_df["Rows"].sum()
    )

    print("\nOutput directory:")
    print(EXPORT_DIR)

    return manifest_df


# ==========================================
# Export Integrity Validation
# ==========================================

def validate_advanced_quality_exports(manifest_df):

    results = []

    for _, row in manifest_df.iterrows():

        file_path = EXPORT_DIR / row["Filename"]

        exists = file_path.exists()

        if exists:

            actual_hash = hashlib.sha256(
                file_path.read_bytes()
            ).hexdigest()

            hash_valid = actual_hash == row["SHA256"]

            try:

                exported_df = pd.read_csv(
                    file_path,
                    encoding="utf-8-sig"
                )

                rows_valid = (
                    len(exported_df) == row["Rows"]
                )

                columns_valid = (
                    len(exported_df.columns) == row["Columns"]
                )

            except pd.errors.EmptyDataError:

                rows_valid = row["Rows"] == 0
                columns_valid = row["Columns"] == 0

        else:

            hash_valid = False
            rows_valid = False
            columns_valid = False

        passed = all([
            exists,
            hash_valid,
            rows_valid,
            columns_valid
        ])

        results.append({
            "Table": row["Table"],
            "File_Exists": exists,
            "SHA256_Valid": hash_valid,
            "Row_Count_Valid": rows_valid,
            "Column_Count_Valid": columns_valid,
            "Result": "PASS" if passed else "FAIL"
        })

    validation_df = pd.DataFrame(results)

    print("\n" + "=" * 75)
    print("QDIS - ADVANCED QUALITY EXPORT VALIDATION")
    print("=" * 75)

    print(validation_df.to_string(index=False))

    passed_count = validation_df["Result"].eq("PASS").sum()

    print(
        f"\nValidation checks passed: "
        f"{passed_count}/{len(validation_df)}"
    )

    if validation_df["Result"].eq("FAIL").any():
        raise ValueError(
            "Advanced quality export validation failed."
        )

    print("Validation status: SUCCESS")

    validation_df.to_csv(
        EXPORT_DIR / "export_validation.csv",
        index=False,
        encoding="utf-8-sig"
    )

    return validation_df

# ==========================================
# Load Advanced Quality Results
# ==========================================

def load_advanced_quality_results():

    manifest_path = EXPORT_DIR / "export_manifest.csv"
    metadata_path = EXPORT_DIR / "export_metadata.json"

    for path in [manifest_path, metadata_path]:
        if not path.exists():
            raise FileNotFoundError(
                f"Required export file not found: {path}"
            )

    manifest_df = pd.read_csv(
        manifest_path,
        encoding="utf-8-sig"
    )

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    if manifest_df["Table"].duplicated().any():
        raise ValueError("Duplicate tables in manifest.")

    if len(manifest_df) != metadata["total_tables"]:
        raise ValueError("Manifest table count mismatch.")

    if manifest_df["Rows"].sum() != metadata["total_exported_rows"]:
        raise ValueError("Manifest row count mismatch.")

    # Verify exports before using them

    validation_df = validate_advanced_quality_exports(
        manifest_df
    )

    tables = {}

    for _, row in manifest_df.iterrows():

        expected_filename = f"{row['Table']}.csv"

        if row["Filename"] != expected_filename:
            raise ValueError("Unexpected export filename.")

        tables[row["Table"]] = pd.read_csv(
            EXPORT_DIR / row["Filename"],
            encoding="utf-8-sig"
        )

    print("\n" + "=" * 75)
    print("QDIS - ADVANCED QUALITY RESULTS LOADER")
    print("=" * 75)

    print("Loaded analytical tables:", len(tables))

    print(
        "Loaded analytical rows:",
        sum(len(df) for df in tables.values())
    )

    print("Reference date:", metadata["reference_date"])
    print("Export generated at:", metadata["generated_at"])

    print("\nLoading status: SUCCESS")

    return tables, metadata, validation_df

# ==========================================
# Executive Summary Generator
# ==========================================

def generate_executive_summary(tables):

    required_tables = [
        "integrated_quality_data",
        "iqs_global_scores",
        "process_priority_ranking",
        "dss_recommendations",
        "integrated_action_plan"
    ]

    missing = [
        name for name in required_tables
        if name not in tables
    ]

    if missing:
        raise ValueError(
            f"Missing executive summary tables: {missing}"
        )

    quality = tables["integrated_quality_data"]
    global_iqs = tables["iqs_global_scores"].iloc[0]
    processes = tables["process_priority_ranking"]
    recommendations = tables["dss_recommendations"]
    actions = tables["integrated_action_plan"]

    def rate(numerator, denominator):
        return (
            100 * numerator / denominator
            if denominator > 0 else np.nan
        )

    total_measurements = quality["Total_Measurements"].sum()
    evaluated = quality["Evaluated_Measurements"].sum()
    total_oos = quality["OOS_Count"].sum(skipna=False)

    total_kpis = quality["Total_KPIs"].sum()
    stable_kpis = quality["Stable_KPIs"].sum()
    stability_evaluable = quality["Stability_Evaluable"].sum()

    total_nc = quality["Total_NCs"].sum()
    closed_nc = quality["Closed_NCs"].sum()
    pending_nc = quality["Pending_NCs"].sum()

    total_capa = quality["Total_CAPA"].sum()
    closed_capa = quality["Closed_CAPA"].sum()
    overdue_capa = quality["Overdue_CAPA"].sum()

    closed_on_time = quality["Closed_On_Time"].sum()
    deadline_evaluable = quality["Deadline_Evaluable"].sum()

    total_risks = quality["Total_Risks"].sum()
    investigation_required = quality["Investigation_Required"].sum()

    total_copq = quality["Total_COPQ"].sum(skipna=False)

    summary = pd.DataFrame([

        ("Companies", quality["company_id"].nunique(), "count"),
        ("Processes", len(processes), "count"),
        ("KPIs", total_kpis, "count"),
        ("Measurements", total_measurements, "count"),
        ("Evaluated measurements", evaluated, "count"),
        ("Out-of-specification measurements", total_oos, "count"),

        ("Conformity rate",
         100 - rate(total_oos, evaluated), "%"),

        ("Statistical stability rate",
         rate(stable_kpis, stability_evaluable), "%"),

        ("Total non-conformities", total_nc, "count"),
        ("Closed non-conformities", closed_nc, "count"),
        ("Pending non-conformities", pending_nc, "count"),

        ("NC closure rate",
         rate(closed_nc, total_nc), "%"),

        ("Total CAPA", total_capa, "count"),
        ("Overdue CAPA", overdue_capa, "count"),

        ("CAPA closure rate",
         rate(closed_capa, total_capa), "%"),

        ("CAPA on-time rate",
         rate(closed_on_time, deadline_evaluable), "%"),

        ("Total FMEA risks", total_risks, "count"),

        ("Risks requiring investigation",
         investigation_required, "count"),

        ("Total recorded COPQ", total_copq, "EUR"),

        ("COPQ per 1000 measurements",
         10 * rate(total_copq, total_measurements), "EUR"),

        ("Global IQS", global_iqs["IQS"], "score"),

        ("Average PPS", processes["PPS"].mean(), "score"),

        ("Processes requiring critical review",
         processes["Final_Priority"]
         .eq("Critical Review").sum(), "count"),

        ("Total recommendations",
         len(recommendations), "count"),

        ("Critical recommendations",
         recommendations["Recommendation_Priority"]
         .eq("Critical").sum(), "count"),

        ("Integrated action packages",
         len(actions), "count"),

        ("Critical action packages",
         actions["Action_Priority"]
         .eq("Critical").sum(), "count"),

        ("Action consolidation rate",
         100 - rate(len(actions), len(recommendations)), "%")

    ], columns=["Metric", "Value", "Unit"])

    print("\n" + "=" * 75)
    print("QDIS - EXECUTIVE SUMMARY")
    print("=" * 75)

    print(
        summary.round(2)
        .to_string(index=False)
    )

    print("\nIQS classification:",
          global_iqs["IQS_Classification"])

    print("Weakest dimension:",
          global_iqs["Weakest_Dimension"])

    return summary

# ==========================================
# Automated Management Insights
# ==========================================

def generate_management_insights(tables, executive_summary):

    metrics = executive_summary.set_index("Metric")["Value"]

    companies = tables["iqs_company_ranking"]
    processes = tables["process_priority_ranking"]
    dimensions = tables["iqs_dimensions"]
    economic = tables["copq_company"]

    insights = []

    def add_insight(category, priority, finding, recommendation):

        insights.append({
            "Category": category,
            "Priority": priority,
            "Finding": finding,
            "Management_Recommendation": recommendation
        })

    # ======================================
    # Integrated Quality Performance
    # ======================================

    iqs = metrics["Global IQS"]

    if pd.notna(iqs) and iqs < 70:

        add_insight(
            "Integrated Quality",
            "High",
            f"The global IQS is {iqs:.2f} out of 100.",
            "Review the weakest quality dimensions and "
            "establish a coordinated improvement programme."
        )

    # ======================================
    # Statistical Stability
    # ======================================

    stability = metrics["Statistical stability rate"]

    if pd.notna(stability) and stability < 90:

        add_insight(
            "Statistical Quality",
            "High",
            f"Only {stability:.2f}% of evaluable KPIs "
            "have no implemented SPC instability signals.",
            "Investigate special causes and review the "
            "measurement systems and process controls."
        )

    # ======================================
    # Non-Conformity Management
    # ======================================

    pending = int(metrics["Pending non-conformities"])

    if pending > 0:

        add_insight(
            "Non-Conformity Management",
            "High",
            f"{pending} non-conformities remain pending.",
            "Prioritize unresolved cases according to "
            "severity, age and operational consequences."
        )

    # ======================================
    # CAPA Management
    # ======================================

    overdue = int(metrics["Overdue CAPA"])

    if overdue > 0:

        add_insight(
            "CAPA Management",
            "High",
            f"{overdue} CAPA actions are overdue.",
            "Review ownership, resources, implementation "
            "barriers and recovery plans."
        )

    on_time = metrics["CAPA on-time rate"]

    if pd.notna(on_time) and on_time < 90:

        add_insight(
            "CAPA Performance",
            "High",
            f"The CAPA on-time completion rate "
            f"is {on_time:.2f}%.",
            "Investigate deadline performance and "
            "establish realistic action schedules."
        )

    # ======================================
    # FMEA Risk Management
    # ======================================

    risks = int(metrics["Risks requiring investigation"])

    if risks > 0:

        add_insight(
            "Risk Management",
            "High",
            f"{risks} FMEA risks meet the investigation criteria.",
            "Review high-severity risks, existing controls "
            "and mitigation effectiveness."
        )

    # ======================================
    # Economic Performance
    # ======================================

    valid_costs = economic.dropna(subset=["Total_COPQ"])

    if not valid_costs.empty:

        highest_cost = valid_costs.loc[
            valid_costs["Total_COPQ"].idxmax()
        ]

        add_insight(
            "Economic Performance",
            "High",
            f"{highest_cost['company_name']} has the highest "
            f"recorded COPQ: EUR {highest_cost['Total_COPQ']:,.2f}.",
            "Use process and root-cause cost Pareto analyses "
            "to identify feasible improvement opportunities."
        )

    # ======================================
    # Company Quality Ranking
    # ======================================

    evaluable = companies.dropna(subset=["IQS"])

    if not evaluable.empty:

        best = evaluable.loc[evaluable["IQS"].idxmax()]
        worst = evaluable.loc[evaluable["IQS"].idxmin()]

        add_insight(
            "Company Benchmarking",
            "Medium",
            f"{best['company_name']} leads the base IQS ranking "
            f"with {best['IQS']:.2f}, while "
            f"{worst['company_name']} scores {worst['IQS']:.2f}.",
            "Compare individual quality dimensions and "
            "review weighting sensitivity before benchmarking."
        )

    # ======================================
    # Improvement Opportunities
    # ======================================

    valid_dimensions = dimensions.dropna(
        subset=["Improvement_Opportunity"]
    )

    if not valid_dimensions.empty:

        opportunity = valid_dimensions.loc[
            valid_dimensions["Improvement_Opportunity"].idxmax()
        ]

        name = opportunity["Dimension"].replace("_Score", "")

        add_insight(
            "Improvement Opportunity",
            "High",
            f"{name} provides the largest theoretical "
            f"IQS improvement opportunity: "
            f"{opportunity['Improvement_Opportunity']:.2f} points.",
            "Assess the feasibility and expected benefits "
            "of targeted improvements in this dimension."
        )

    # ======================================
    # Critical Process Review
    # ======================================

    critical = processes.loc[
        processes["Final_Priority"].eq("Critical Review")
    ]

    if not critical.empty:

        add_insight(
            "Process Prioritization",
            "Critical",
            f"{len(critical)} processes require critical review "
            "under the QDIS escalation rules.",
            "Review the supporting evidence and escalation "
            "reasons before approving interventions."
        )

    # ======================================
    # Decision Support and Action Planning
    # ======================================

    packages = int(metrics["Integrated action packages"])
    critical_packages = int(metrics["Critical action packages"])

    if packages > 0:

        add_insight(
            "Decision Support",
            "Critical" if critical_packages > 0 else "Medium",
            f"QDIS has generated {packages} proposed action "
            f"packages, including {critical_packages} critical packages.",
            "Validate the proposed actions, assign ownership "
            "and approve review targets before implementation."
        )

    insights_df = pd.DataFrame(
        insights,
        columns=[
            "Category",
            "Priority",
            "Finding",
            "Management_Recommendation"
        ]
    )

    priority_order = {
        "Critical": 1,
        "High": 2,
        "Medium": 3,
        "Low": 4
    }

    insights_df["Priority_Order"] = (
        insights_df["Priority"].map(priority_order)
    )

    insights_df = insights_df.sort_values(
        "Priority_Order",
        kind="stable"
    ).reset_index(drop=True)

    insights_df.insert(
        0,
        "Insight_ID",
        [
            f"INS-{i:03d}"
            for i in range(1, len(insights_df) + 1)
        ]
    )

    print("\n" + "=" * 75)
    print("QDIS - AUTOMATED MANAGEMENT INSIGHTS")
    print("=" * 75)

    print(
        insights_df[[
            "Insight_ID",
            "Priority",
            "Category",
            "Finding"
        ]].to_string(index=False)
    )

    print("\nTotal management insights:", len(insights_df))

    return insights_df

# ==========================================
# Advanced Quality Report Sections
# ==========================================

REPORT_SECTIONS = {

    "non_conformities": {
        "title": "Non-Conformity Management",
        "charts": 5,
        "tables": [
            "nc_overview",
            "nc_severity",
            "nc_company",
            "nc_aging",
            "nc_priorities"
        ]
    },

    "root_causes": {
        "title": "Root Cause Analysis",
        "charts": 4,
        "tables": [
            "root_cause_analysis",
            "root_cause_frequency_pareto",
            "root_cause_cost_pareto"
        ]
    },

    "capa": {
        "title": "CAPA Management",
        "charts": 6,
        "tables": [
            "capa_overview",
            "capa_company",
            "capa_action_type",
            "capa_responsible",
            "capa_priorities",
            "nc_capa_consistency",
            "capa_effectiveness"
        ]
    },

    "fmea": {
        "title": "FMEA & Risk Management",
        "charts": 5,
        "tables": [
            "fmea_overview",
            "fmea_company",
            "fmea_priorities"
        ]
    },

    "copq": {
        "title": "Cost of Poor Quality",
        "charts": 6,
        "tables": [
            "copq_overview",
            "copq_company",
            "copq_department",
            "copq_process",
            "copq_monthly",
            "copq_simulation"
        ]
    },

    "iqs": {
        "title": "Integrated Quality Score",
        "charts": 6,
        "tables": [
            "integrated_statistical_performance",
            "integrated_quality_data",
            "iqs_company_ranking",
            "iqs_global_scores",
            "iqs_dimensions",
            "iqs_sensitivity",
            "iqs_robustness"
        ]
    },

    "pps": {
        "title": "Risk-Based Prioritization",
        "charts": 6,
        "tables": [
            "process_priority_data",
            "process_data_validation",
            "process_priority_ranking",
            "pps_overview"
        ]
    },

    "dss": {
        "title": "Automated Decision Support",
        "charts": 6,
        "tables": [
            "dss_recommendations",
            "dss_overview",
            "dss_rule_analysis",
            "dss_company_analysis",
            "integrated_action_plan",
            "action_plan_validation",
            "action_plan_overview"
        ]
    }
}

# ==========================================
# HTML Report Utilities
# ==========================================

def format_metric(value, unit):

    if pd.isna(value):
        return "N/A"

    if unit == "count":
        return f"{value:,.0f}"

    if unit == "%":
        return f"{value:.2f}%"

    if unit == "EUR":
        return f"EUR {value:,.2f}"

    if unit == "score":
        return f"{value:.2f} / 100"

    return str(value)


def readable_title(name):

    return name.replace("_", " ").title()


def dataframe_to_report_html(
    dataframe,
    table_id,
    title,
    csv_filename=None,
    expanded=False
):

    safe_title = html.escape(title)

    csv_link = ""

    if csv_filename is not None:

        safe_filename = html.escape(
            csv_filename,
            quote=True
        )

        csv_link = (
            f'<p><a href="data/{safe_filename}" download>'
            f'Download complete CSV</a></p>'
        )

    table_html = dataframe.to_html(
        index=False,
        escape=True,
        classes="report-table",
        table_id=table_id,
        float_format=lambda x: f"{x:,.2f}",
        na_rep="N/A",
        border=0
    )

    open_attribute = " open" if expanded else ""

    return f"""
    <details class="table-panel"{open_attribute}>
        <summary>
            {safe_title}
            <span class="table-count">
                {len(dataframe)} rows |
                {len(dataframe.columns)} columns
            </span>
        </summary>

        {csv_link}

        <div class="table-wrapper">
            {table_html}
        </div>
    </details>
    """


def collect_report_charts():

    charts = {}

    for section_id, config in REPORT_SECTIONS.items():

        folder = CHARTS_DIR / section_id

        files = sorted(folder.glob("*.png"))

        expected_count = config["charts"]

        if len(files) != expected_count:

            raise ValueError(
                f"Chart count mismatch in {section_id}: "
                f"expected {expected_count}, "
                f"found {len(files)}."
            )

        if any(f.stat().st_size == 0 for f in files):

            raise ValueError(
                f"Empty chart file in {section_id}."
            )

        charts[section_id] = files

    return charts

# ==========================================
# Advanced Quality Report Styles
# ==========================================

REPORT_CSS = """
* {
    box-sizing: border-box;
}

html {
    scroll-behavior: smooth;
}

body {
    margin: 0;
    background: #f3f5f8;
    color: #233247;
    font-family: Arial, Helvetica, sans-serif;
    line-height: 1.6;
}

header {
    background: #142b44;
    color: white;
    padding: 48px 6%;
}

header h1 {
    font-size: 34px;
    margin: 12px 0;
    line-height: 1.25;
}

header p {
    color: #d3dfeb;
    margin: 6px 0;
}

.brand {
    font-size: 13px;
    letter-spacing: 2px;
    color: #b7cce1;
}

.layout {
    display: grid;
    grid-template-columns: 260px minmax(0, 1fr);
    gap: 24px;
    max-width: 1800px;
    margin: auto;
    padding: 24px;
}

nav {
    position: sticky;
    top: 20px;
    align-self: start;
    max-height: 90vh;
    overflow-y: auto;
    background: white;
    border: 1px solid #dfe5ec;
    padding: 18px;
    border-radius: 10px;
}

nav a {
    display: block;
    padding: 8px 4px;
    color: #31567b;
    text-decoration: none;
    font-size: 13px;
}

nav a:hover {
    color: #142b44;
    text-decoration: underline;
}

main {
    min-width: 0;
}

section {
    background: white;
    border: 1px solid #dfe5ec;
    border-radius: 10px;
    padding: 26px;
    margin-bottom: 24px;
    scroll-margin-top: 20px;
}

h2 {
    color: #142b44;
    border-bottom: 2px solid #e4e9ef;
    padding-bottom: 12px;
    margin-top: 0;
}

h3 {
    color: #31567b;
}

.metric-grid {
    display: grid;
    grid-template-columns: repeat(
        auto-fit, minmax(180px, 1fr)
    );
    gap: 14px;
    margin: 20px 0;
}

.metric-card {
    border: 1px solid #dfe5ec;
    border-radius: 8px;
    border-top: 4px solid #31567b;
    padding: 18px;
}

.metric-label {
    color: #617185;
    font-size: 13px;
}

.metric-value {
    font-size: 25px;
    font-weight: bold;
    color: #142b44;
    margin-top: 8px;
}

.insight {
    margin: 14px 0;
    padding: 18px;
    border: 1px solid #dfe5ec;
    border-left: 5px solid #648bbb;
    border-radius: 7px;
}

.insight-critical {
    border-left-color: #b91c1c;
}

.insight-high {
    border-left-color: #ea580c;
}

.insight-medium {
    border-left-color: #d4a72c;
}

.insight-meta {
    font-size: 12px;
    color: #617185;
}

.chart-grid {
    display: grid;
    grid-template-columns: repeat(
        auto-fit, minmax(min(100%, 440px), 1fr)
    );
    gap: 18px;
}

figure {
    margin: 0;
    padding: 12px;
    border: 1px solid #dfe5ec;
    border-radius: 8px;
}

figure img {
    width: 100%;
    height: auto;
    display: block;
}

figcaption {
    text-align: center;
    font-size: 13px;
    padding-top: 10px;
    color: #617185;
}

.table-panel {
    border: 1px solid #dfe5ec;
    border-radius: 7px;
    padding: 14px;
    margin: 14px 0;
}

summary {
    cursor: pointer;
    font-weight: bold;
    color: #31567b;
}

.table-count {
    color: #617185;
    font-size: 12px;
    font-weight: normal;
    margin-left: 10px;
}

.table-wrapper {
    overflow-x: auto;
    max-height: 650px;
    overflow-y: auto;
    margin-top: 12px;
}

.report-table {
    border-collapse: collapse;
    width: 100%;
    font-size: 12px;
}

.report-table th {
    background: #31567b;
    color: white;
    padding: 10px;
    position: sticky;
    top: 0;
    text-align: left;
}

.report-table td {
    border-bottom: 1px solid #e4e9ef;
    padding: 9px;
    text-align: left;
    vertical-align: top;
    min-width: 90px;
    max-width: 420px;
    overflow-wrap: anywhere;
}

.report-table tr:nth-child(even) {
    background: #f4f6f9;
}

.report-table tr:hover {
    background: #eaf0f6;
}

a {
    color: #31567b;
}

footer {
    padding: 30px;
    text-align: center;
    background: #142b44;
    color: white;
    font-size: 13px;
}

@media (max-width: 900px) {

    .layout {
        grid-template-columns: 1fr;
        padding: 12px;
    }

    nav {
        position: static;
        max-height: none;
    }

    section {
        padding: 16px;
    }
}

@media print {

    nav {
        display: none;
    }

    .layout {
        display: block;
        padding: 0;
    }

    section {
        break-before: page;
    }

    figure {
        break-inside: avoid;
    }
}
"""

# ==========================================
# Advanced Quality HTML Report Generator
# ==========================================

def generate_advanced_quality_report(
    tables,
    metadata,
    validation_df,
    executive_summary,
    management_insights
):

    charts = collect_report_charts()

    expected_tables = [
        name
        for config in REPORT_SECTIONS.values()
        for name in config["tables"]
    ]

    if len(expected_tables) != len(set(expected_tables)):
        raise ValueError("Duplicate report table configuration.")

    if set(expected_tables) != set(tables):

        raise ValueError(
            "Report table configuration does not "
            "match exported analytical tables."
        )

    metrics = executive_summary.set_index("Metric")

    # ======================================
    # Executive Summary Cards
    # ======================================

    selected_metrics = [
        "Global IQS",
        "Conformity rate",
        "Statistical stability rate",
        "Total recorded COPQ",
        "NC closure rate",
        "CAPA on-time rate",
        "Processes requiring critical review",
        "Average PPS",
        "Total recommendations",
        "Integrated action packages",
        "Critical action packages",
        "Action consolidation rate"
    ]

    metric_cards = []

    for metric in selected_metrics:

        row = metrics.loc[metric]

        value = format_metric(
            row["Value"],
            row["Unit"]
        )

        metric_cards.append(f"""
        <div class="metric-card">
            <div class="metric-label">
                {html.escape(metric)}
            </div>
            <div class="metric-value">
                {html.escape(value)}
            </div>
        </div>
        """)

    # ======================================
    # Management Insight Cards
    # ======================================

    insight_cards = []

    for _, row in management_insights.iterrows():

        priority = str(row["Priority"]).lower()

        insight_cards.append(f"""
        <article class="insight insight-{html.escape(priority)}">

            <div class="insight-meta">
                {html.escape(str(row["Insight_ID"]))}
                |
                {html.escape(str(row["Priority"]))}
            </div>

            <h3>{html.escape(str(row["Category"]))}</h3>

            <p>{html.escape(str(row["Finding"]))}</p>

            <p>
                <strong>Management recommendation:</strong>
                {html.escape(str(row["Management_Recommendation"]))}
            </p>

        </article>
        """)

    # ======================================
    # Initial Report Sections
    # ======================================

    global_iqs = tables["iqs_global_scores"].iloc[0]

    summary_table = dataframe_to_report_html(
        executive_summary,
        "executive_summary_table",
        "Complete Executive Summary",
        expanded=True
    )

    insight_table = dataframe_to_report_html(
        management_insights,
        "management_insights_table",
        "Complete Management Insights"
    )

    sections = [
        f"""
        <section id="executive-summary">

            <h2>01. Executive Summary</h2>

            <p>
                This report integrates statistical quality,
                non-conformity management, CAPA, FMEA,
                economic performance and decision support.
            </p>

            <div class="metric-grid">
                {''.join(metric_cards)}
            </div>

            <p>
                <strong>IQS classification:</strong>
                {html.escape(str(global_iqs["IQS_Classification"]))}
            </p>

            <p>
                <strong>Weakest dimension:</strong>
                {html.escape(str(global_iqs["Weakest_Dimension"]))}
            </p>

            {summary_table}

        </section>
        """,

        f"""
        <section id="management-insights">

            <h2>02. Management Insights</h2>

            {''.join(insight_cards)}

            {insight_table}

        </section>
        """
    ]

    navigation = [
        ("executive-summary", "01. Executive Summary"),
        ("management-insights", "02. Management Insights")
    ]

    # ======================================
    # Analytical Report Sections
    # ======================================

    for number, (section_id, config) in enumerate(
        REPORT_SECTIONS.items(),
        start=3
    ):

        section_title = (
            f"{number:02d}. {config['title']}"
        )

        navigation.append(
            (section_id, section_title)
        )

        table_blocks = []

        for table_name in config["tables"]:

            table_blocks.append(
                dataframe_to_report_html(
                    tables[table_name],
                    f"table_{table_name}",
                    readable_title(table_name),
                    csv_filename=f"{table_name}.csv"
                )
            )

        chart_blocks = []

        for chart_path in charts[section_id]:

            relative_path = (
                chart_path.relative_to(REPORT_DIR)
                .as_posix()
            )

            safe_path = html.escape(
                relative_path,
                quote=True
            )

            chart_title = readable_title(
                chart_path.stem
            )

            safe_title = html.escape(chart_title)

            chart_blocks.append(f"""
            <figure>
                <a href="{safe_path}" target="_blank">
                    <img
                        src="{safe_path}"
                        alt="{safe_title}"
                        loading="lazy"
                    >
                </a>
                <figcaption>{safe_title}</figcaption>
            </figure>
            """)

        sections.append(f"""
        <section id="{section_id}">

            <h2>{html.escape(section_title)}</h2>

            <h3>Analytical Visualizations</h3>

            <div class="chart-grid">
                {''.join(chart_blocks)}
            </div>

            <h3>Analytical Data Tables</h3>

            {''.join(table_blocks)}

        </section>
        """)

    # ======================================
    # Data Integrity Section
    # ======================================

    passed = int(
        validation_df["Result"].eq("PASS").sum()
    )

    validation_table = dataframe_to_report_html(
        validation_df,
        "export_validation_table",
        "Export Integrity Validation",
        csv_filename="export_validation.csv"
    )

    navigation.append(
        ("data-integrity", "11. Data Integrity & Validation")
    )

    sections.append(f"""
    <section id="data-integrity">

        <h2>11. Data Integrity &amp; Validation</h2>

        <p>
            <strong>Validated analytical tables:</strong>
            {passed}/{len(validation_df)}
        </p>

        <p>
            Validation includes file existence,
            SHA-256 integrity, row counts and column counts.
        </p>

        <p>
            <a href="data/export_manifest.csv" download>
                Download export manifest
            </a>
        </p>

        <p>
            <a href="data/export_metadata.json" download>
                Download export metadata
            </a>
        </p>

        {validation_table}

    </section>
    """)

    # ======================================
    # Methodological Limitations
    # ======================================

    navigation.append(
        ("limitations", "12. Methodological Limitations")
    )

    sections.append("""
    <section id="limitations">

        <h2>12. Methodological Limitations</h2>

        <ol>
            <li>
                The dataset is synthetic and intended
                for demonstration and learning purposes.
            </li>

            <li>
                The reference date represents an analytical
                snapshot, not a live operational assessment.
            </li>

            <li>
                Statistical signals do not establish verified
                root causes or prove process instability
                independently of model assumptions.
            </li>

            <li>
                The absence of implemented SPC signals
                does not prove process stability.
            </li>

            <li>
                Recorded root causes require independent
                investigation and verification.
            </li>

            <li>
                CAPA closure does not demonstrate
                corrective action effectiveness.
            </li>

            <li>
                FMEA scores and risk thresholds are
                simplified decision criteria.
                Residual risk is not independently verified.
            </li>

            <li>
                COPQ represents recorded non-conformity
                costs, not the complete cost of quality.
            </li>

            <li>
                Economic savings and ROI scenarios
                are hypothetical, not financial forecasts.
            </li>

            <li>
                IQS and PPS weights, thresholds and
                normalization references are internal,
                configurable QDIS assumptions.
            </li>

            <li>
                Automated recommendations and action
                packages require human review and approval.
            </li>

            <li>
                Export integrity validation does not establish
                source accuracy, authenticity or completeness.
            </li>

            <li>
                Cross-industry benchmarking requires
                appropriate exposure measures and
                organization-specific quality objectives.
            </li>
        </ol>

    </section>
    """)

    # ======================================
    # Navigation and Document Assembly
    # ======================================

    navigation_html = "".join(
        f'<a href="#{section_id}">'
        f'{html.escape(title)}</a>'
        for section_id, title in navigation
    )

    reference_date = html.escape(
        str(metadata["reference_date"])
    )

    export_date = html.escape(
        str(metadata["generated_at"])
    )

    generated_at = datetime.now().astimezone().isoformat()

    report_html = f"""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1">

        <title>QDIS - Advanced Quality Management Report</title>

        <style>
            {REPORT_CSS}
        </style>
    </head>

    <body>

        <header>

            <div class="brand">
                QDIS | QUALITY &amp; DATA INTELLIGENCE SYSTEM
            </div>

            <h1>Advanced Quality Management Report</h1>

            <p>
                Integrated Quality Engineering
                &amp; Decision Support
            </p>

            <p>Reference date: {reference_date}</p>

            <p>Data export: {export_date}</p>

            <p>Report generated: {html.escape(generated_at)}</p>

            <p>Synthetic demonstration dataset</p>

        </header>

        <div class="layout">

            <nav aria-label="Report navigation">
                <strong>REPORT CONTENTS</strong>
                {navigation_html}
            </nav>

            <main>
                {''.join(sections)}
            </main>

        </div>

        <footer>
            QDIS - Quality &amp; Data Intelligence System
            <br>
            Advanced Quality Management |
            Python, SQL and R
        </footer>

    </body>

    </html>
    """

    report_path = (
        REPORT_DIR /
        "advanced_quality_management_report.html"
    )

    report_path.write_text(
        report_html,
        encoding="utf-8"
    )

    print("\n" + "=" * 75)
    print("QDIS - ADVANCED QUALITY REPORT GENERATION")
    print("=" * 75)

    print("Report sections:", len(sections))

    print("Analytical tables:", len(expected_tables))

    print(
        "Charts included:",
        sum(len(files) for files in charts.values())
    )

    print("Executive summary metrics:", len(executive_summary))

    print("Management insights:", len(management_insights))

    print("\nReport location:")
    print(report_path)

    print("\nGeneration status: SUCCESS")

    return report_path

# ==========================================
# Advanced Quality Report Validation
# ==========================================

def validate_advanced_quality_report(report_path, tables):

    from html.parser import HTMLParser

    class ReportParser(HTMLParser):

        def __init__(self):

            super().__init__()

            self.sections = []
            self.tables = []
            self.images = []
            self.links = []
            self.ids = []

        def handle_starttag(self, tag, attrs):

            attrs = dict(attrs)

            element_id = attrs.get("id")

            if element_id:
                self.ids.append(element_id)

            if tag == "section":
                self.sections.append(element_id)

            elif tag == "table":
                self.tables.append(element_id)

            elif tag == "img":

                self.images.append(
                    attrs.get("src", "")
                )

            elif tag == "a":

                self.links.append(
                    attrs.get("href", "")
                )

    parser = ReportParser()

    parser.feed(
        report_path.read_text(encoding="utf-8")
    )

    parser.close()

    expected_sections = {
        "executive-summary",
        "management-insights",
        *REPORT_SECTIONS.keys(),
        "data-integrity",
        "limitations"
    }

    expected_tables = {
        f"table_{name}" for name in tables
    }

    expected_tables.update([
        "executive_summary_table",
        "management_insights_table",
        "export_validation_table"
    ])

    expected_chart_paths = {
        chart.relative_to(REPORT_DIR).as_posix()
        for files in collect_report_charts().values()
        for chart in files
    }

    expected_csv_links = {
        f"data/{name}.csv"
        for name in tables
    }

    actual_csv_links = {
        link for link in parser.links
        if link.startswith("data/")
        and link.endswith(".csv")
    }

    internal_links = [
        link[1:]
        for link in parser.links
        if link.startswith("#")
    ]

    local_references = (
        parser.images +
        [
            link for link in parser.links
            if link.startswith(("data/", "charts/"))
        ]
    )

    broken_references = [
        reference for reference in local_references

        if not (
            report_path.parent / reference
        ).is_file()
    ]

    checks = [

        (
            "HTML file exists",
            report_path.is_file()
        ),

        (
            "Expected report sections",
            set(parser.sections) == expected_sections
            and len(parser.sections) == len(expected_sections)
        ),

        (
            "Expected analytical and summary tables",
            set(parser.tables) == expected_tables
            and len(parser.tables) == len(expected_tables)
        ),

        (
            "Expected chart references",
            set(parser.images) == expected_chart_paths
            and len(parser.images) == len(expected_chart_paths)
        ),

        (
            "Complete analytical CSV links",
            expected_csv_links.issubset(actual_csv_links)
        ),

        (
            "Valid internal navigation",
            set(internal_links) == expected_sections
            and all(link in parser.ids for link in internal_links)
        ),

        (
            "No duplicate HTML IDs",
            len(parser.ids) == len(set(parser.ids))
        ),

        (
            "No broken local file references",
            len(broken_references) == 0
        )

    ]

    validation_df = pd.DataFrame([
        {
            "Validation": name,
            "Result": "PASS" if passed else "FAIL"
        }

        for name, passed in checks
    ])

    validation_df.to_csv(
        REPORT_DIR / "report_validation.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n" + "=" * 75)
    print("QDIS - ADVANCED QUALITY REPORT VALIDATION")
    print("=" * 75)

    print(validation_df.to_string(index=False))

    print("\nDetected report sections:", len(parser.sections))
    print("Detected HTML tables:", len(parser.tables))
    print("Detected chart references:", len(parser.images))

    print(
        "Broken local file references:",
        len(broken_references)
    )

    if broken_references:
        print(broken_references)

    passed_count = validation_df["Result"].eq("PASS").sum()

    print(
        f"\nValidation checks passed: "
        f"{passed_count}/{len(validation_df)}"
    )

    if validation_df["Result"].eq("FAIL").any():

        raise ValueError(
            "Advanced quality report validation failed."
        )

    print("Validation status: SUCCESS")

    return validation_df


# ==========================================
# Main Program
# ==========================================

def main():

    tables, metadata, validation_df = (
        load_advanced_quality_results()
    )

    executive_summary = generate_executive_summary(
        tables
    )

    management_insights = generate_management_insights(
        tables,
        executive_summary
    )

    # Export report-level summaries

    executive_summary.to_csv(
        REPORT_DIR / "executive_summary.csv",
        index=False,
        encoding="utf-8-sig"
    )

    management_insights.to_csv(
        REPORT_DIR / "management_insights.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # Generate HTML report

    report_path = generate_advanced_quality_report(
        tables,
        metadata,
        validation_df,
        executive_summary,
        management_insights
    )

    # Validate report structure

    report_validation_df = (
        validate_advanced_quality_report(
            report_path,
            tables
        )
    )

    # Open validated report

    webbrowser.open(
        report_path.resolve().as_uri()
    )


if __name__ == "__main__":
    main()
