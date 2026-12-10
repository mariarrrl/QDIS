
# ==========================================
# QDIS - Dashboard Data Loader
# ==========================================

import sqlite3
import hashlib
import json

import pandas as pd
import streamlit as st

from core.config import (
    DATABASE_PATH,
    DATABASE_TABLES,
    ADVANCED_DATA_DIR,
    STATISTICAL_DIR,
    DATA_QUALITY_DIR,
    CACHE_TTL
)


# ==========================================
# SQLite Database Loader
# ==========================================

@st.cache_data(ttl=CACHE_TTL)
def load_database():

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_PATH}"
        )

    database_uri = (
        DATABASE_PATH.resolve().as_uri() + "?mode=ro"
    )

    connection = sqlite3.connect(
        database_uri,
        uri=True
    )

    try:

        tables = {}

        for table_name in DATABASE_TABLES:

            tables[table_name] = pd.read_sql_query(
                f'SELECT * FROM "{table_name}"',
                connection
            )

        return tables

    finally:

        connection.close()


# ==========================================
# Advanced Quality Data Loader
# ==========================================

@st.cache_data(ttl=CACHE_TTL)
def load_advanced_quality_data():

    manifest_path = (
        ADVANCED_DATA_DIR / "export_manifest.csv"
    )

    metadata_path = (
        ADVANCED_DATA_DIR / "export_metadata.json"
    )

    manifest = pd.read_csv(
        manifest_path,
        encoding="utf-8-sig"
    )

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    if manifest["Table"].duplicated().any():
        raise ValueError(
            "Duplicate tables in export manifest."
        )

    if len(manifest) != metadata["total_tables"]:
        raise ValueError(
            "Manifest table count mismatch."
        )

    tables = {}

    for _, row in manifest.iterrows():

        expected_filename = f"{row['Table']}.csv"

        if (
            row["Filename"] != expected_filename
            or not str(row["Table"])
            .replace("_", "").isalnum()
        ):
            raise ValueError("Invalid export filename.")

        file_path = ADVANCED_DATA_DIR / expected_filename

        if not file_path.is_file():
            raise FileNotFoundError(file_path)

        current_hash = hashlib.sha256(
            file_path.read_bytes()
        ).hexdigest()

        if current_hash != row["SHA256"]:
            raise ValueError(
                f"Integrity check failed: {file_path.name}"
            )

        dataframe = pd.read_csv(
            file_path,
            encoding="utf-8-sig"
        )

        if dataframe.shape != (
            int(row["Rows"]),
            int(row["Columns"])
        ):
            raise ValueError(
                f"Invalid table dimensions: {file_path.name}"
            )

        tables[row["Table"]] = dataframe

    total_rows = sum(len(df) for df in tables.values())

    if total_rows != metadata["total_exported_rows"]:
        raise ValueError(
            "Exported row count mismatch."
        )

    return tables, metadata


# ==========================================
# Statistical Quality Data Loader
# ==========================================

@st.cache_data(ttl=CACHE_TTL)
def load_statistical_data():

    file_path = (
        STATISTICAL_DIR /
        "all_kpi_statistical_results.csv"
    )

    if not file_path.is_file():
        raise FileNotFoundError(file_path)

    dataframe = pd.read_csv(file_path)

    required_columns = [
        "KPI_ID",
        "Company",
        "Measurements",
        "Conformity",
        "Stability",
        "Cpk",
        "Ppk"
    ]

    missing = [
        column for column in required_columns
        if column not in dataframe.columns
    ]

    if missing:
        raise ValueError(
            f"Missing statistical columns: {missing}"
        )

    if dataframe["KPI_ID"].duplicated().any():
        raise ValueError(
            "Duplicate statistical KPI IDs."
        )

    return dataframe


# ==========================================
# Data Quality Results Loader
# ==========================================

@st.cache_data(ttl=CACHE_TTL)
def load_data_quality_results():

    files = sorted(
        DATA_QUALITY_DIR.glob("*.csv")
    )

    if not files:
        raise FileNotFoundError(
            "No data quality CSV files found."
        )

    return {
        file.stem: pd.read_csv(
            file,
            encoding="utf-8-sig"
        )
        for file in files
    }


# ==========================================
# Integrated Dashboard Data Loader
# ==========================================

def load_all_dashboard_data():

    database = load_database()

    advanced_quality, metadata = (
        load_advanced_quality_data()
    )

    statistical = load_statistical_data()

    data_quality = load_data_quality_results()

    return {
        "database": database,
        "advanced_quality": advanced_quality,
        "statistical": statistical,
        "data_quality": data_quality,
        "metadata": metadata
    }
