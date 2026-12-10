
# ==========================================
# QDIS - Generic Data Import Engine
# ==========================================

import io
import re
import hashlib
import sqlite3

import numpy as np
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

BASE_DIR = Path(__file__).resolve().parents[1]

EXTERNAL_DB = BASE_DIR / "database" / "qdis_external.db"

OUTPUT_DIR = BASE_DIR / "data/processed/external"

REPORT_DIR = BASE_DIR / "reports/data_import"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# Standard Measurement Schema
# ==========================================

REQUIRED_COLUMNS = [
    "company_name",
    "department_name",
    "process_name",
    "kpi_name",
    "measurement_date",
    "measured_value"
]

OPTIONAL_COLUMNS = [
    "unit",
    "target_value",
    "lower_spec_limit",
    "upper_spec_limit",
    "notes"
]

STANDARD_COLUMNS = REQUIRED_COLUMNS + OPTIONAL_COLUMNS

NUMERIC_COLUMNS = [
    "measured_value",
    "target_value",
    "lower_spec_limit",
    "upper_spec_limit"
]

BUSINESS_KEY = [
    "company_name",
    "department_name",
    "process_name",
    "kpi_name",
    "measurement_date"
]

COLUMN_ALIASES = {

    "company_name": [
        "company", "company_name", "empresa",
        "azienda", "societa", "organization"
    ],

    "department_name": [
        "department", "department_name",
        "departamento", "dipartimento",
        "area", "reparto"
    ],

    "process_name": [
        "process", "process_name",
        "proceso", "processo"
    ],

    "kpi_name": [
        "kpi", "kpi_name", "indicator",
        "indicador", "parameter", "parametro"
    ],

    "measurement_date": [
        "date", "measurement_date",
        "fecha", "data", "timestamp"
    ],

    "measured_value": [
        "value", "measured_value",
        "measurement", "valor", "valore",
        "result", "resultado", "risultato"
    ],

    "unit": [
        "unit", "units", "unidad",
        "unita", "measurement_unit"
    ],

    "target_value": [
        "target", "target_value",
        "objetivo", "obiettivo", "nominal"
    ],

    "lower_spec_limit": [
        "lsl", "lower_spec_limit",
        "lower_limit", "minimum", "min"
    ],

    "upper_spec_limit": [
        "usl", "upper_spec_limit",
        "upper_limit", "maximum", "max"
    ],

    "notes": [
        "notes", "comments", "notas",
        "note", "observaciones"
    ]
}


# ==========================================
# File Loading
# ==========================================

def normalize_column(name):

    return re.sub(
        r"[^a-z0-9]",
        "",
        str(name).strip().lower()
    )


def read_input_file(
    content,
    filename,
    sheet_name=0,
    separator=",",
    encoding="utf-8-sig"
):

    extension = Path(filename).suffix.lower()

    buffer = io.BytesIO(content)

    if extension == ".csv":

        df = pd.read_csv(
            buffer,
            sep=separator,
            encoding=encoding,
            dtype=str
        )

    elif extension == ".xlsx":

        df = pd.read_excel(
            buffer,
            sheet_name=sheet_name,
            engine="openpyxl",
            dtype=str
        )

    else:

        raise ValueError(
            "Only CSV and XLSX files are supported."
        )

    if df.empty:

        raise ValueError("The uploaded file is empty.")

    df.columns = [
        str(column).strip()
        for column in df.columns
    ]

    if df.columns.duplicated().any():

        raise ValueError("Duplicate column names.")

    return df


def get_excel_sheets(content):

    with pd.ExcelFile(
        io.BytesIO(content),
        engine="openpyxl"
    ) as workbook:

        return workbook.sheet_names


# ==========================================
# Automatic Column Mapping
# ==========================================

def suggest_column_mapping(df):

    available = {}

    for column in df.columns:

        available.setdefault(
            normalize_column(column), []
        ).append(column)

    mapping = {}

    for standard, aliases in COLUMN_ALIASES.items():

        candidates = []

        for alias in aliases:

            candidates.extend(
                available.get(
                    normalize_column(alias), []
                )
            )

        candidates = list(dict.fromkeys(candidates))

        mapping[standard] = (
            candidates[0]
            if len(candidates) == 1
            else None
        )

    return mapping


def apply_column_mapping(df, mapping):

    selected_columns = [
        value for value in mapping.values()
        if value is not None
    ]

    if len(selected_columns) != len(
        set(selected_columns)
    ):

        raise ValueError(
            "A source column cannot be mapped twice."
        )

    output = pd.DataFrame(index=df.index)

    for column in STANDARD_COLUMNS:

        source = mapping.get(column)

        if source is not None:

            output[column] = df[source]

        elif column in REQUIRED_COLUMNS:

            raise ValueError(
                f"Required column not mapped: {column}"
            )

        else:

            output[column] = pd.NA

    output.insert(
        0,
        "Source_Row",
        np.arange(2, len(output) + 2)
    )

    return output


# ==========================================
# Data Cleaning and Validation
# ==========================================

def validate_measurements(
    df,
    dayfirst=True,
    decimal_separator="."
):

    clean = df.copy()

    errors = []

    def add_errors(mask, field, message):

        mask = mask.fillna(False)

        for index in clean.index[mask]:

            errors.append({
                "Source_Row": int(
                    clean.at[index, "Source_Row"]
                ),
                "Field": field,
                "Error": message
            })

    # Normalize empty cells and text

    for column in STANDARD_COLUMNS:

        clean[column] = (
            clean[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Mandatory fields

    for column in REQUIRED_COLUMNS:

        add_errors(
            clean[column].isna(),
            column,
            "Required value is missing"
        )

    # Numeric conversion

    for column in NUMERIC_COLUMNS:

        original = clean[column].copy()

        values = original

        if decimal_separator == ",":

            values = values.str.replace(
                ",", ".", regex=False
            )

        converted = pd.to_numeric(
            values,
            errors="coerce"
        )

        invalid = (
            original.notna()
            & (
                converted.isna()
                | converted.isin([np.inf, -np.inf])
            )
        )

        add_errors(
            invalid,
            column,
            "Invalid numeric value"
        )

        clean[column] = converted

    # Date validation

    original_dates = clean["measurement_date"].copy()

    dates = pd.to_datetime(
        original_dates,
        errors="coerce",
        dayfirst=dayfirst,
        format="mixed"
    )

    add_errors(
        original_dates.notna() & dates.isna(),
        "measurement_date",
        "Invalid measurement date"
    )

    clean["measurement_date"] = (
        dates.dt.strftime("%Y-%m-%d")
    )

    # Specification validation

    lower = clean["lower_spec_limit"]

    upper = clean["upper_spec_limit"]

    target = clean["target_value"]

    measured = clean["measured_value"]

    add_errors(
        lower.notna()
        & upper.notna()
        & lower.ge(upper),
        "Specification Limits",
        "Lower limit must be below upper limit"
    )

    add_errors(
        target.notna()
        & lower.notna()
        & target.lt(lower),
        "target_value",
        "Target below lower specification limit"
    )

    add_errors(
        target.notna()
        & upper.notna()
        & target.gt(upper),
        "target_value",
        "Target above upper specification limit"
    )

    # Out-of-specification is a quality outcome,
    # not an invalid imported measurement.

    evaluable = (
        measured.notna()
        & (lower.notna() | upper.notna())
    )

    oos = (
        (lower.notna() & measured.lt(lower))
        | (upper.notna() & measured.gt(upper))
    )

    clean["Conformity_Status"] = np.select(
        [
            ~evaluable.to_numpy(dtype=bool),
            oos.fillna(False).to_numpy(dtype=bool)
        ],
        [
            "Not Evaluable",
            "Out of Specification"
        ],
        default="Conforming"
    )

    # Duplicate business keys

    duplicates = clean.duplicated(
        subset=BUSINESS_KEY,
        keep=False
    )

    add_errors(
        duplicates,
        "Business Key",
        "Duplicate KPI measurement on the same date"
    )

    error_table = pd.DataFrame(
        errors,
        columns=["Source_Row", "Field", "Error"]
    )

    invalid_rows = set(error_table["Source_Row"])

    valid = clean.loc[
        ~clean["Source_Row"].isin(invalid_rows)
    ].copy()

    rejected = clean.loc[
        clean["Source_Row"].isin(invalid_rows)
    ].copy()

    summary = {

        "Total_Records": len(clean),

        "Valid_Records": len(valid),

        "Rejected_Records": len(rejected),

        "Validation_Errors": len(error_table),

        "Duplicate_Records": int(duplicates.sum()),

        "Out_of_Specification": int(
            valid["Conformity_Status"]
            .eq("Out of Specification").sum()
        ),

        "Not_Evaluable": int(
            valid["Conformity_Status"]
            .eq("Not Evaluable").sum()
        ),

        "Acceptance_Rate": (
            100 * len(valid) / len(clean)
            if len(clean) else 0
        )
    }

    return valid, rejected, error_table, summary


# ==========================================
# External SQLite Database
# ==========================================

def initialize_external_database():

    with closing(sqlite3.connect(EXTERNAL_DB)) as connection, connection:

        connection.executescript("""

        CREATE TABLE IF NOT EXISTS import_history (

            import_id TEXT PRIMARY KEY,

            source_file TEXT NOT NULL,

            imported_at TEXT NOT NULL,

            total_records INTEGER NOT NULL,

            inserted_records INTEGER NOT NULL,

            skipped_records INTEGER NOT NULL

        );

        CREATE TABLE IF NOT EXISTS external_measurements (

            measurement_id INTEGER PRIMARY KEY AUTOINCREMENT,

            company_name TEXT NOT NULL,

            department_name TEXT NOT NULL,

            process_name TEXT NOT NULL,

            kpi_name TEXT NOT NULL,

            measurement_date TEXT NOT NULL,

            measured_value REAL NOT NULL,

            unit TEXT,

            target_value REAL,

            lower_spec_limit REAL,

            upper_spec_limit REAL,

            notes TEXT,

            conformity_status TEXT NOT NULL,

            import_id TEXT NOT NULL,

            FOREIGN KEY (import_id)
                REFERENCES import_history(import_id),

            UNIQUE (
                company_name,
                department_name,
                process_name,
                kpi_name,
                measurement_date
            )

        );

        """)


# ==========================================
# Transactional Data Import
# ==========================================

def import_valid_records(df, source_filename):

    if df.empty:

        raise ValueError(
            "No valid records available for import."
        )

    initialize_external_database()

    content = df.to_csv(
        index=False
    ).encode("utf-8")

    import_id = hashlib.sha256(
        content
    ).hexdigest()

    imported_at = datetime.now(
        timezone.utc
    ).isoformat()

    connection = sqlite3.connect(EXTERNAL_DB)

    try:

        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute(

            """
            SELECT import_id
            FROM import_history
            WHERE import_id = ?
            """,

            (import_id,)

        ).fetchone()

        if existing:

            connection.rollback()

            return {
                "Import_ID": import_id,
                "Inserted": 0,
                "Skipped": len(df),
                "Status": "Already imported"
            }

        connection.execute(

            """
            INSERT INTO import_history
            VALUES (?, ?, ?, ?, ?, ?)
            """,

            (
                import_id,
                Path(source_filename).name,
                imported_at,
                len(df),
                0,
                0
            )

        )

        columns = STANDARD_COLUMNS + [
            "Conformity_Status"
        ]

        records = (
            df[columns]
            .astype(object)
            .where(pd.notna(df[columns]), None)
        )

        inserted = 0

        for row in records.itertuples(
            index=False,
            name=None
        ):

            cursor = connection.execute(

                """
                INSERT INTO external_measurements (

                    company_name,
                    department_name,
                    process_name,
                    kpi_name,
                    measurement_date,
                    measured_value,
                    unit,
                    target_value,
                    lower_spec_limit,
                    upper_spec_limit,
                    notes,
                    conformity_status,
                    import_id

                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT (
                    company_name,
                    department_name,
                    process_name,
                    kpi_name,
                    measurement_date
                )

                DO NOTHING
                """,

                tuple(row) + (import_id,)

            )

            inserted += cursor.rowcount

        skipped = len(df) - inserted

        connection.execute(

            """
            UPDATE import_history

            SET inserted_records = ?,
                skipped_records = ?

            WHERE import_id = ?
            """,

            (
                inserted,
                skipped,
                import_id
            )

        )

        connection.commit()

        return {

            "Import_ID": import_id,

            "Inserted": inserted,

            "Skipped": skipped,

            "Status": "Completed"

        }

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


# ==========================================
# Read External Database
# ==========================================

def load_external_database():

    initialize_external_database()

    connection = sqlite3.connect(EXTERNAL_DB)

    try:

        measurements = pd.read_sql_query(
            """
            SELECT *
            FROM external_measurements
            ORDER BY measurement_id DESC
            """,
            connection
        )

        history = pd.read_sql_query(
            """
            SELECT *
            FROM import_history
            ORDER BY imported_at DESC
            """,
            connection
        )

        return measurements, history

    finally:

        connection.close()


# ==========================================
# Generate Demonstration Import Template
# ==========================================

def create_sample_template():

    return pd.DataFrame({

        "company_name": [
            "External Company"
        ] * 5,

        "department_name": [
            "Quality"
        ] * 5,

        "process_name": [
            "Production Control"
        ] * 5,

        "kpi_name": [
            "Product Compliance"
        ] * 5,

        "measurement_date": [
            "2026-01-01",
            "2026-01-02",
            "2026-01-03",
            "2026-01-04",
            "2026-01-05"
        ],

        "measured_value": [
            97.5, 98.2, 89.4, 99.1, 96.8
        ],

        "unit": ["%"] * 5,

        "target_value": [98] * 5,

        "lower_spec_limit": [90] * 5,

        "upper_spec_limit": [100] * 5,

        "notes": ["Demo record"] * 5

    })


if __name__ == "__main__":

    initialize_external_database()

    template = create_sample_template()

    template.to_csv(
        OUTPUT_DIR / "import_template.csv",
        index=False,
        encoding="utf-8-sig"
    )

    template.to_excel(
        OUTPUT_DIR / "import_template.xlsx",
        index=False
    )

    print("External database:", EXTERNAL_DB)

    print("Import templates generated.")

    print("GENERIC DATA IMPORT ENGINE READY")
