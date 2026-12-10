
# ==========================================
# QDIS - Automatic Data Quality Report
# ==========================================

from pathlib import Path
from datetime import datetime
import webbrowser
import pandas as pd

from data_quality import (
    load_data,
    data_profiling,
    missing_values_analysis,
    duplicate_detection,
    referential_integrity,
    domain_validation,
    date_validation,
    business_consistency,
    data_quality_score
)


# ==========================================
# Project paths
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

REPORT_DIR = (
    BASE_DIR / "reports" / "data_quality"
)

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# Export CSV files
# ==========================================

def export_csv(results):

    for name, df in results.items():

        output_path = REPORT_DIR / f"{name}.csv"

        df.to_csv(
            output_path,
            index=False,
            encoding="utf-8-sig"
        )

        print("CSV exported:", output_path.name)


# ==========================================
# Recommendations
# ==========================================

def generate_recommendations(results):

    recommendations = []

    missing = results["missing_values"]

    duplicates = results["duplicates"]

    integrity = results["referential_integrity"]

    domain = results["domain_validation"]

    dates = results["date_validation"]

    consistency = results["business_consistency"]

    if missing["Unexpected Missing"].sum() > 0:

        recommendations.append(
            "Investigate unexpected missing values "
            "in mandatory and conditional fields."
        )

    if duplicates["PK Duplicates"].sum() > 0:

        recommendations.append(
            "Investigate duplicate primary keys."
        )

    if duplicates["BK Duplicates"].sum() > 0:

        recommendations.append(
            "Review potential business duplicates."
        )

    if (
        integrity["Missing FK"].sum() > 0
        or integrity["Orphan Records"].sum() > 0
    ):

        recommendations.append(
            "Investigate invalid relationships "
            "between database tables."
        )

    if domain["Invalid"].sum() > 0:

        recommendations.append(
            "Review invalid values and "
            "domain validation violations."
        )

    if dates["Invalid"].sum() > 0:

        recommendations.append(
            "Investigate invalid dates and "
            "chronological inconsistencies."
        )

    business_issues = consistency[
        consistency["Violations"] > 0
    ]

    for _, row in business_issues.iterrows():

        recommendations.append(

            f"Investigate: {row['Rule']} "
            f"({row['Violations']} violations, "
            f"status: {row['Result']})."

        )

    if not recommendations:

        recommendations.append(
            "No violations detected by the "
            "implemented validation rules. "
            "Continue periodic monitoring."
        )

    return recommendations


# ==========================================
# Generate HTML report
# ==========================================

def generate_html_report(results, overall_score):

    generated_at = datetime.now().strftime(
        "%d/%m/%Y %H:%M:%S"
    )

    overview = results["database_overview"]

    total_records = overview["Rows"].sum()

    total_tables = len(overview)

    missing = results["missing_values"]

    unexpected_missing = int(
        missing["Unexpected Missing"].sum()
    )

    consistency = results["business_consistency"]

    review_rules = int(
        consistency["Result"].eq("REVIEW").sum()
    )

    business_violations = int(
        consistency["Violations"].sum()
    )

    # Overall classification

    if pd.isna(overall_score):

        classification = "Not evaluable"

    elif overall_score >= 95:

        classification = "Excellent"

    elif overall_score >= 85:

        classification = "Good"

    elif overall_score >= 70:

        classification = "Needs improvement"

    else:

        classification = "Poor"

    # Generate recommendations

    from html import escape

    recommendations = generate_recommendations(
        results
    )

    recommendations_html = "".join(

        f"<li>{escape(text)}</li>"

        for text in recommendations

    )

    # Report section names

    section_names = {

        "database_overview":
            "Database Overview",

        "data_profiling":
            "Data Profiling",

        "missing_values":
            "Missing Values Analysis",

        "duplicates":
            "Duplicate Detection",

        "referential_integrity":
            "Referential Integrity",

        "domain_validation":
            "Domain Validation",

        "date_validation":
            "Date Validation",

        "business_consistency":
            "Business Consistency",

        "data_quality_score":
            "Data Quality Score"

    }

    sections_html = ""

    for name, df in results.items():

        table_html = df.round(4).to_html(

            index=False,

            classes="data-table",

            border=0,

            na_rep="N/A"

        )

        sections_html += f"""

        <section>

            <h2>{section_names[name]}</h2>

            <div class="table-container">

                {table_html}

            </div>

        </section>

        """

    # ======================================
    # HTML document and CSS design
    # ======================================

    html_content = f"""

<!DOCTYPE html>

<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>QDIS - Data Quality Report</title>

<style>

    * {{
        box-sizing: border-box;
    }}

    body {{
        font-family: Arial, sans-serif;
        background: #f1f5f9;
        color: #1e293b;
        margin: 0;
    }}

    header {{
        background: #10243a;
        color: white;
        padding: 35px;
    }}

    header h1 {{
        margin: 0;
        font-size: 32px;
    }}

    header p {{
        color: #cbd5e1;
    }}

    main {{
        max-width: 1500px;
        margin: auto;
        padding: 30px;
    }}

    section {{
        background: white;
        padding: 25px;
        margin-bottom: 25px;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
    }}

    h2 {{
        color: #10243a;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 12px;
    }}

    .metrics {{
        display: grid;
        grid-template-columns:
            repeat(auto-fit, minmax(180px, 1fr));
        gap: 15px;
    }}

    .metric {{
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 20px;
    }}

    .metric-value {{
        font-size: 34px;
        font-weight: bold;
        margin-top: 10px;
    }}

    .score {{
        color: #176b49;
    }}

    .warning {{
        color: #b45309;
    }}

    .table-container {{
        overflow-x: auto;
    }}

    .data-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }}

    .data-table th {{
        background: #183b56;
        color: white;
        padding: 12px;
        text-align: left;
    }}

    .data-table td {{
        padding: 10px;
        border-bottom: 1px solid #e2e8f0;
    }}

    .data-table tr:nth-child(even) {{
        background: #f8fafc;
    }}

    li {{
        margin-bottom: 12px;
        line-height: 1.6;
    }}

    .notice {{
        padding: 15px;
        background: #fff7ed;
        border-left: 4px solid #d97706;
        margin-top: 20px;
        line-height: 1.6;
    }}

    footer {{
        text-align: center;
        color: #64748b;
        padding: 25px;
    }}

</style>

</head>

<body>

<header>

    <h1>QDIS</h1>

    <h2 style="color:white;border:0">
        Quality & Data Intelligence System
    </h2>

    <p>Automatic Data Quality Report</p>

    <p>Generated: {generated_at}</p>

</header>

<main>

<section>

    <h2>Executive Summary</h2>

    <div class="metrics">

        <div class="metric">

            Overall Data Quality Score

            <div class="metric-value score">
                {overall_score:.2f}/100
            </div>

            {classification}

        </div>

        <div class="metric">

            Total Tables

            <div class="metric-value">
                {total_tables}
            </div>

        </div>

        <div class="metric">

            Total Records

            <div class="metric-value">
                {total_records:,}
            </div>

        </div>

        <div class="metric">

            Unexpected Missing Values

            <div class="metric-value">
                {unexpected_missing}
            </div>

        </div>

        <div class="metric">

            Business Rules Requiring Review

            <div class="metric-value warning">
                {review_rules}
            </div>

        </div>

        <div class="metric">

            Business Rule Violations

            <div class="metric-value warning">
                {business_violations}
            </div>

        </div>

    </div>

    <div class="notice">

        The Data Quality Score reflects compliance
        with the implemented validation rules.

        A high score does not eliminate the need
        to investigate individual violations.

    </div>

</section>

<section>

    <h2>Recommendations</h2>

    <ul>

        {recommendations_html}

    </ul>

</section>

{sections_html}

<section>

    <h2>Methodological Limitations</h2>

    <p>
        This report evaluates the implemented
        data quality rules on the available dataset.
    </p>

    <p>
        The current QDIS dataset is synthetic.
        Results do not represent the performance
        of real companies.
    </p>

    <p>
        The temporal validation reference date
        is 25 November 2026.
    </p>

    <p>
        Business rule violations may refer to
        overlapping records and are not necessarily
        unique defective records.
    </p>

    <p>
        Accuracy against external sources and
        independent data freshness assessments
        are not included in the current score.
    </p>

    <p>
        Score weights and classification thresholds
        are internal QDIS methodological choices.
    </p>

</section>

</main>

<footer>

    QDIS - Quality & Data Intelligence System |
    Data Quality Report | Version 1.0

</footer>

</body>

</html>

"""

    output_path = (
        REPORT_DIR / "data_quality_report.html"
    )

    output_path.write_text(

        html_content,

        encoding="utf-8"

    )

    print("\nHTML report generated successfully.")

    print("Report location:", output_path)

    return output_path


# ==========================================
# Main program
# ==========================================

def main():

    data = load_data()

    overview_df = pd.DataFrame([

        {
            "Table": name,
            "Rows": len(df),
            "Columns": len(df.columns)
        }

        for name, df in data.items()

    ])

    profiling_df = data_profiling(data)

    missing_df = missing_values_analysis(data)

    duplicates_df = duplicate_detection(data)

    integrity_df = referential_integrity(data)

    domain_df = domain_validation(data)

    dates_df = date_validation(data)

    consistency_df = business_consistency(data)

    score_df, overall_score = data_quality_score(

        profiling_df,
        missing_df,
        duplicates_df,
        integrity_df,
        domain_df,
        dates_df,
        consistency_df

    )

    results = {

        "database_overview": overview_df,

        "data_profiling": profiling_df,

        "missing_values": missing_df,

        "duplicates": duplicates_df,

        "referential_integrity": integrity_df,

        "domain_validation": domain_df,

        "date_validation": dates_df,

        "business_consistency": consistency_df,

        "data_quality_score": score_df

    }

    print("\n" + "=" * 75)

    print("QDIS - AUTOMATIC REPORT GENERATION")

    print("=" * 75)

    export_csv(results)

    report_path = generate_html_report(
        results,
        overall_score
    )

    webbrowser.open(
        report_path.as_uri()
    )


if __name__ == "__main__":
    main()
