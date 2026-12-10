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
