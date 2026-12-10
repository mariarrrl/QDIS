# QDIS — Installation Guide

## Development Environment

- Python: 3.14.6
- Operating system: Windows
- Database: SQLite
- R environment: renv

## Python Setup

From the project root:

```powershell
python -m venv .venv

.\.venv\Scripts\python.exe -m pip install --upgrade pip

.\.venv\Scripts\python.exe -m pip install -r requirements.txt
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
.\.venv\Scripts\python.exe machine_learning/feature_engineering.py

.\.venv\Scripts\python.exe machine_learning/train_models.py
```

External import initialization:

```powershell
.\.venv\Scripts\python.exe data_import/import_engine.py
```

## Application

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.port 8503
```

## Automated Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Tests require the generated demonstration database,
analytical results and trained models.

A clean installation must regenerate or provide
these artifacts before running the complete suite.

## Environment Compatibility

The project was developed on the recorded environment.
Compatibility with other environments requires testing.
