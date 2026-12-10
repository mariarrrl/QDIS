
# QDIS — Quality & Data Intelligence System

![Python](https://img.shields.io/badge/Python-3.14-blue)
![R](https://img.shields.io/badge/R-Statistical_Analysis-blue)
![SQL](https://img.shields.io/badge/Database-SQLite-lightgrey)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red)
![Tests](https://img.shields.io/badge/Tests-59_Passed-brightgreen)
![Status](https://img.shields.io/badge/Status-Demonstration-brightgreen)

## Project Overview

QDIS is an end-to-end Quality Engineering and Data Intelligence
platform designed to integrate data analytics, statistical process
control, advanced quality management, machine learning and
interactive decision support.

The project demonstrates the application of analytical technologies
to quality engineering challenges across multiple industries.

## Key Features

- Relational database architecture and SQL analytics
- Automated data quality assessment
- Exploratory data analysis
- Statistical Process Control (SPC)
- Individuals and Moving Range control charts
- Eight Nelson rules
- Process capability analysis (Cp, Cpk, Pp, Ppk)
- Non-Conformity Management
- Root Cause and Pareto Analysis
- CAPA Management
- FMEA and Risk Assessment
- Cost of Poor Quality (COPQ)
- Integrated Quality Score (IQS)
- Process Priority Score (PPS)
- Rule-based Decision Support System
- Machine Learning and Anomaly Detection
- Interactive Streamlit dashboard
- Generic CSV and Excel data import
- Automated testing and technical documentation

## Technology Stack

| Technology | Application |
|---|---|
| Python | Data processing and analytics |
| SQL / SQLite | Database architecture and queries |
| R | Statistical quality engineering |
| Pandas / NumPy | Data transformation |
| Matplotlib / Seaborn | Data visualization |
| ggplot2 | Statistical visualization |
| Plotly | Interactive charts |
| Streamlit | Web dashboard |
| Scikit-learn | Machine learning |
| Joblib | Model serialization |
| Openpyxl | Excel integration |
| Unittest | Automated testing |

## Project Architecture

```mermaid
flowchart TD
    A[Synthetic Dataset] --> B[SQLite Database]
    B --> C[SQL Analytics]
    B --> D[Python Analytics]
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

## Project Scope

| Indicator | Result |
|---|---:|
| Simulated Companies | 5 |
| Industries | 5 |
| Departments | 25 |
| Processes | 50 |
| KPIs | 100 |
| Measurements | 10,000 |
| Database Records | 10,636 |
| Dashboard Modules | 13 |
| Advanced Analytical Tables | 42 |
| Advanced Quality Charts | 44 |
| Machine Learning Models | 7 |
| Automated Tests Passed | 59 |

## Analytical Findings

The synthetic demonstration dataset produced the following results:

| Indicator | Result |
|---|---:|
| Data Quality Score | 98.21 / 100 |
| Integrated Quality Score | 53.79 / 100 |
| Specification Conformity | 98.13% |
| Statistical Stability | 3.00% |
| Non-Conformities | 187 |
| CAPA Actions | 169 |
| Overdue CAPA | 63 |
| FMEA Risks | 100 |
| Recorded COPQ | EUR 150,681 |
| Processes Requiring Critical Review | 28 |
| Decision Support Recommendations | 190 |
| Consolidated Action Packages | 160 |

These findings illustrate the distinction between data quality,
process conformity and statistical stability.

## Machine Learning

Three analytical tasks are implemented:

- Next-measurement out-of-specification prediction
- CAPA deadline failure prediction
- Unsupervised anomaly detection

Models include Logistic Regression, Random Forest,
Isolation Forest and baseline classifiers.

Chronological holdout evaluation is used to reduce
temporal information leakage.

The classification models demonstrate limited predictive
performance and are not suitable for operational deployment.

Isolation Forest identified 50 of 55 out-of-specification
measurements in the historical holdout dataset.

## Interactive Dashboard

The application provides 13 analytical modules:

1. Executive Overview
2. Data Quality
3. Statistical Quality
4. Non-Conformities
5. CAPA Management
6. FMEA & Risks
7. Economic Performance
8. Integrated Quality Score
9. Process Prioritization
10. Decision Support
11. Reports & Export
12. Machine Learning
13. Data Import
## Dashboard Preview

### Executive Overview

![Executive Dashboard](documentation/screenshots/executive_dashboard.png)

### Statistical Quality

![Statistical Quality](documentation/screenshots/statistical_quality.png)

### Machine Learning

![Machine Learning](documentation/screenshots/machine_learning.png)

### Decision Support

![Decision Support](documentation/screenshots/decision_support.png)
## Project Structure

```text
QDIS/
├── database/
├── data/
├── python/
├── R/
├── dashboard/
├── machine_learning/
├── data_import/
├── reports/
├── tests/
├── documentation/
├── requirements.txt
├── renv.lock
└── README.md
```

## Installation

Create a dedicated Python environment.

```powershell
python -m venv .venv

.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Restore the R environment when regenerating
statistical analysis results:

```r
renv::restore()
```

The application requires the generated synthetic
database and analytical report artifacts.

See the installation guide for additional details.

## Run the Application

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.port 8503
```

Open:

http://127.0.0.1:8503

## Automated Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Validation result recorded on December 10, 2026:

```text
Ran 59 tests in 6.088s

OK
```

## Documentation

- [Technical Architecture](documentation/TECHNICAL_ARCHITECTURE.md)
- [Database Dictionary](documentation/DATABASE_DICTIONARY.md)
- [User Manual](documentation/USER_MANUAL.md)
- [Analytical Methodology](documentation/ANALYTICAL_METHODOLOGY.md)
- [Machine Learning Model Card](documentation/MODEL_CARD.md)
- [Installation Guide](documentation/INSTALLATION_GUIDE.md)

## Limitations

QDIS is a personal demonstration and portfolio project
developed using synthetic data.

It is not a validated industrial quality management system.

Machine learning results require external validation.
Decision support recommendations require qualified human review.

External imported measurements are stored separately and do
not automatically update the original analytical pipeline.

## License

See the LICENSE file.
