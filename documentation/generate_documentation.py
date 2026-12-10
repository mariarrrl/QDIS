
from pathlib import Path
from datetime import datetime

import sqlite3
import platform
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

DOC_DIR = BASE_DIR / "documentation"

DB_PATH = BASE_DIR / "database/qdis.db"

ML_DIR = BASE_DIR / "reports/machine_learning"

DOC_DIR.mkdir(parents=True, exist_ok=True)


def write_document(filename, content):

    path = DOC_DIR / filename

    path.write_text(
        content.strip() + "\n",
        encoding="utf-8"
    )

    print("Created:", path.name)


def markdown_table(df):

    headers = [str(column) for column in df.columns]

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |"
    ]

    for row in df.itertuples(index=False, name=None):

        values = [
            str(value).replace("|", "\\|")
            .replace("\n", " ")
            for value in row
        ]

        lines.append(
            "| " + " | ".join(values) + " |"
        )

    return "\n".join(lines)


# ==========================================
# Technical Architecture
# ==========================================

def generate_architecture():

    write_document(
        "TECHNICAL_ARCHITECTURE.md",
        """
# QDIS — Technical Architecture

## Project Overview

Quality & Data Intelligence System (QDIS) is a
cross-industry quality engineering and data analytics
platform developed as a personal portfolio project.

It combines relational databases, statistical quality
engineering, interactive dashboards, machine learning
and decision-support methodologies.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Data processing and quality analytics |
| SQL / SQLite | Relational storage and analytical queries |
| R | Statistical process control and capability analysis |
| Pandas / NumPy | Data transformation |
| Matplotlib / Seaborn | Static visualization |
| ggplot2 | Statistical visualization |
| Plotly | Interactive visualization |
| Streamlit | Web dashboard |
| Scikit-learn | Machine learning |
| Joblib | Model serialization |
| Openpyxl | Excel import and export |
| Unittest | Automated testing |

## System Architecture

```mermaid
flowchart TD
    A[Synthetic Data] --> B[SQLite Database]
    B --> C[SQL Analytics]
    B --> D[Python Data Quality and EDA]
    B --> E[R Statistical Analysis]
    D --> F[Advanced Quality Management]
    E --> F
    B --> G[Machine Learning]
    C --> H[Streamlit Dashboard]
    D --> H
    E --> H
    F --> H
    G --> H
    I[External Excel and CSV] --> J[Data Validation]
    J --> K[External SQLite Database]
    K --> L[External Data Explorer]
```

## Project Structure

- database/: SQLite databases and SQL queries
- python/: data generation and quality analytics
- R/: statistical quality engineering
- dashboard/: interactive application
- machine_learning/: feature engineering and models
- data_import/: external measurement import
- reports/: analytical outputs
- tests/: automated validation
- documentation/: technical documentation

## Design Principles

- Modular architecture
- Read-only analytical database access
- Separation between calculations and presentation
- Reproducible analytical outputs
- Explicit analytical reference dates
- Temporal machine learning evaluation
- Human oversight of decision-support recommendations
- Isolation of external imported data

## Data Sources

The main analytical database contains synthetic data.

External measurements are stored separately and do not
automatically update the original analytical reports.

## Security and Deployment

QDIS is designed for local demonstration.

Authentication, authorization, enterprise audit trails,
production infrastructure and privacy controls are not
implemented as production-grade services.
"""
    )


# ==========================================
# Database Documentation
# ==========================================

def generate_database_dictionary():

    sections = [
        "# QDIS — Database Dictionary",
        "",
        "This dictionary is generated from SQLite metadata."
    ]

    uri = DB_PATH.resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(uri, uri=True)

    try:

        tables = pd.read_sql_query(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """,
            connection
        )

        for table in tables["name"]:

            identifier = table.replace('"', '""')

            schema = pd.read_sql_query(
                f'PRAGMA table_xinfo("{identifier}")',
                connection
            )

            foreign_keys = pd.read_sql_query(
                f'PRAGMA foreign_key_list("{identifier}")',
                connection
            )

            count = connection.execute(
                f'SELECT COUNT(*) FROM "{identifier}"'
            ).fetchone()[0]

            sections.extend([

                "",
                f"## {table}",
                "",
                f"Records: {count:,}",
                "",
                markdown_table(schema),
                "",
                "### Foreign Keys",
                "",
                (
                    markdown_table(foreign_keys)
                    if not foreign_keys.empty
                    else "No foreign keys."
                )

            ])

    finally:

        connection.close()

    write_document(
        "DATABASE_DICTIONARY.md",
        "\n".join(sections)
    )


# ==========================================
# User Manual
# ==========================================

def generate_user_manual():

    write_document(
        "USER_MANUAL.md",
        """
# QDIS — User Manual

## Launching the Application

From the project root, run:

```powershell
.\\.venv\\Scripts\\python.exe -m streamlit run dashboard/app.py --server.port 8503
```

Open http://127.0.0.1:8503 in a web browser.

## Global Filters

The main analytical pages support organizational
filtering by company, department and process.

Some precomputed indicators remain global or company-level.
Their scope is identified in the application.

## Dashboard Modules

| Module | Purpose |
| --- | --- |
| Executive Overview | Integrated management indicators |
| Data Quality | Data profiling and audit results |
| Statistical Quality | SPC, normality and capability |
| Non-Conformities | NC monitoring and root cause analysis |
| CAPA Management | Corrective and preventive actions |
| FMEA & Risks | Risk evaluation and investigation |
| Economic Performance | Recorded COPQ and savings scenarios |
| Integrated Quality Score | Multi-dimensional quality score |
| Process Prioritization | Process investigation ranking |
| Decision Support | Recommendations and action packages |
| Reports & Export | Reports, charts and data exports |
| Machine Learning | Historical model evaluation |
| Data Import | External measurement management |

## Importing External Measurements

1. Open Data Import.
2. Download a CSV or Excel template if needed.
3. Upload the measurement dataset.
4. Select the worksheet or CSV settings.
5. Review the column mapping.
6. Review validation results.
7. Confirm the valid records.
8. Execute the database import.
9. Open External Data Explorer.
10. Review the import history.

## Exporting Results

Analytical tables can be downloaded as CSV files.

The Reports & Export page provides HTML reports,
complete ZIP archives and analytical charts.

## Decision Support

Recommendations are proposed investigation actions.
They require qualified human review.

Review drafts can be exported but do not modify the
original action plan.

## Machine Learning

Model comparisons represent historical holdout evaluation.

Interactive thresholds are exploratory and do not
retrain the models.

## Troubleshooting

If the configured port is occupied, stop the previous
Streamlit server using Ctrl+C or select another port.

Run commands from the QDIS project root and use its
dedicated Python environment.
"""
    )


# ==========================================
# Analytical Methodology
# ==========================================

def generate_methodology():

    write_document(
        "ANALYTICAL_METHODOLOGY.md",
        """
# QDIS — Analytical Methodology

## Data Quality

Six weighted quality dimensions:

| Dimension | Weight |
| --- | ---: |
| Completeness | 20% |
| Uniqueness | 15% |
| Referential Integrity | 20% |
| Domain Validity | 20% |
| Temporal Validity | 10% |
| Business Consistency | 15% |

Expected missing values are distinguished from
unexpected missing values.

## Statistical Quality Engineering

Implemented methodologies include:

- Individuals and Moving Range control charts
- Eight Nelson rules
- Shapiro-Wilk normality assessment
- Skewness and kurtosis
- Cp, Cpk, Pp and Ppk
- Specification conformity
- Distribution analysis

Capability indices require appropriate statistical
assumptions and process stability.

## Non-Conformity Management

Analysis includes:

- Severity and status distributions
- Closure performance
- Pending case aging
- Recorded root cause analysis
- Frequency and economic Pareto analysis

Recorded root causes are not independently verified.

## CAPA Management

Analysis includes closure rates, overdue actions,
deadline compliance and consistency with NC records.

Closure does not establish corrective action effectiveness.

## FMEA

Risk Priority Number:

RPN = Severity × Occurrence × Detection

Additional investigation criteria consider high severity
even when the calculated RPN is relatively low.

QDIS risk thresholds are demonstration criteria.

## Cost of Poor Quality

Economic analysis uses recorded non-conformity costs.

Normalized COPQ:

COPQ per 1000 measurements =
Total recorded COPQ / Measurements × 1000

Savings scenarios are hypothetical and not financial forecasts.

## Integrated Quality Score

| Dimension | Weight |
| --- | ---: |
| Conformity | 25% |
| Statistical Stability | 20% |
| NC Management | 15% |
| CAPA Performance | 15% |
| Risk Management | 15% |
| Economic Performance | 10% |

IQS is a project-specific composite indicator.

## Process Priority Score

| Dimension | Weight |
| --- | ---: |
| Non-Conformity Priority | 20% |
| Instability Priority | 20% |
| Pending Severity Priority | 15% |
| CAPA Priority | 15% |
| FMEA Priority | 20% |
| Economic Priority | 10% |

Critical escalation criteria supplement numerical scores.

## Decision Support

Rule-based recommendations are consolidated into
process-level action packages.

All actions require human review, approval,
implementation and effectiveness verification.

## Limitations

The methodologies are implemented for demonstration.

They do not establish regulatory compliance, formal
certification or validated industrial performance.
"""
    )


# ==========================================
# Machine Learning Model Card
# ==========================================

def generate_model_card():

    metrics = pd.read_csv(
        ML_DIR / "model_metrics.csv"
    )

    anomaly = pd.read_csv(
        ML_DIR / "anomaly_summary.csv"
    )

    performance = metrics[[
        "Task",
        "Model",
        "Accuracy",
        "Precision",
        "Recall",
        "F1",
        "ROC_AUC",
        "PR_AUC"
    ]].round(4)

    content = """
# QDIS — Machine Learning Model Card

## Intended Use

Educational and portfolio demonstration of
predictive quality analytics.

## Model Types

- Dummy classification baselines
- Logistic Regression
- Random Forest classification
- Isolation Forest anomaly detection

## Prediction Targets

1. Next-measurement out-of-specification outcome.
2. CAPA deadline failure.
3. Unusual measurement behavior.

## Evaluation Design

Chronological holdout evaluation.

Training labels must be available before the
temporal split date.

Preprocessing is fitted on training records.

## Classification Results

"""

    content += markdown_table(performance)

    content += "\n\n## Anomaly Detection Results\n\n"

    content += markdown_table(anomaly.round(4))

    content += """

## Explainability

Permutation feature importance is used to evaluate
changes in average precision after feature shuffling.

Feature importance does not establish causal relationships.

## Observed Limitations

The NC prediction task demonstrates limited
discrimination and low positive-class F1 scores.

The CAPA classification models do not demonstrate
sufficient predictive performance relative to the
baseline.

Anomaly detection identifies unusual observations,
but anomalies are not necessarily confirmed defects.

Model scores are not calibrated risk probabilities.

## Deployment Status

Research and demonstration only.

No model is approved for industrial deployment.

External validation, calibration, prospective testing,
drift monitoring and qualified oversight are required
before operational use.
"""

    write_document(
        "MODEL_CARD.md",
        content
    )


# ==========================================
# Installation Guide
# ==========================================

def generate_installation_guide():

    content = f"""
# QDIS — Installation Guide

## Development Environment

- Python: {platform.python_version()}
- Operating system: {platform.system()}
- Database: SQLite
- R environment: renv

## Python Setup

From the project root:

```powershell
python -m venv .venv

.\\.venv\\Scripts\\python.exe -m pip install --upgrade pip

.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
```

## R Environment

Open RStudio from the project directory and run:

```r
renv::restore()
```

## Analytical Pipeline

Run the database initialization and data generation
only when intentionally creating a new synthetic database.

Generate the Python data quality reports and R statistical
results before generating advanced quality outputs.

Machine learning pipeline:

```powershell
.\\.venv\\Scripts\\python.exe machine_learning/feature_engineering.py

.\\.venv\\Scripts\\python.exe machine_learning/train_models.py
```

External import initialization:

```powershell
.\\.venv\\Scripts\\python.exe data_import/import_engine.py
```

## Application

```powershell
.\\.venv\\Scripts\\python.exe -m streamlit run dashboard/app.py --server.port 8503
```

## Automated Testing

```powershell
.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Tests require the generated demonstration database,
analytical results and trained models.

A clean installation must regenerate or provide
these artifacts before running the complete suite.

## Environment Compatibility

The project was developed on the recorded environment.
Compatibility with other environments requires testing.
"""

    write_document(
        "INSTALLATION_GUIDE.md",
        content
    )


# ==========================================
# Main
# ==========================================

def main():

    print("=" * 50)
    print("QDIS DOCUMENTATION GENERATOR")
    print("=" * 50)

    generate_architecture()

    generate_database_dictionary()

    generate_user_manual()

    generate_methodology()

    generate_model_card()

    generate_installation_guide()

    print("\nDocumentation generated successfully.")

    print(
        "Generated at:",
        datetime.now().isoformat()
    )


if __name__ == "__main__":

    main()
