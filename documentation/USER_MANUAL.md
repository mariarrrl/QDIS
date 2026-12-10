# QDIS — User Manual

## Launching the Application

From the project root, run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.port 8503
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
