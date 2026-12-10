
# ==========================================
# QDIS - Data Quality Analysis
# ==========================================

import sqlite3
import pandas as pd
import numpy as np

from pathlib import Path


# Project paths

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "database" / "qdis.db"


# Load database tables

def load_data():

    tables = [
        "companies",
        "departments",
        "processes",
        "kpis",
        "measurements",
        "non_conformities",
        "capa",
        "risks"
    ]

    data = {}

    conn = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True
    )

    try:

        for table in tables:

            df = pd.read_sql_query(
                f"SELECT * FROM {table}",
                conn
            )

            data[table] = df

    finally:

        conn.close()

    return data


# Database overview

def database_overview(data):

    print("\n" + "=" * 65)
    print("QDIS - DATA QUALITY ANALYSIS")
    print("=" * 65)

    summary = []

    for table_name, df in data.items():

        summary.append({
            "Table": table_name,
            "Rows": df.shape[0],
            "Columns": df.shape[1]
        })

    summary_df = pd.DataFrame(summary)

    print(summary_df.to_string(index=False))

    print("\nTotal tables:", len(data))

    print(
        "Total records:",
        summary_df["Rows"].sum()
    )


# Data profiling

def data_profiling(data):

    print("\n" + "=" * 65)
    print("QDIS - DATA PROFILING")
    print("=" * 65)

    profiling_results = []

    for table_name, df in data.items():

        total_rows = len(df)

        for column in df.columns:

            missing_values = df[column].isna().sum()

            non_null_values = df[column].notna().sum()

            unique_values = df[column].nunique()

            missing_percentage = (
                missing_values / total_rows * 100
                if total_rows > 0 else None
            )

            completeness = (
                non_null_values / total_rows * 100
                if total_rows > 0 else None
            )

            profiling_results.append({

                "Table": table_name,
                "Column": column,
                "Data Type": str(df[column].dtype),
                "Total Values": total_rows,
                "Non-null Values": non_null_values,
                "Missing Values": missing_values,
                "Missing %": missing_percentage,
                "Unique Values": unique_values,
                "Completeness %": completeness

            })

    profiling_df = pd.DataFrame(profiling_results)

    profiling_df = profiling_df.round(2)

    print(profiling_df.to_string(index=False))

    return profiling_df

# Missing values analysis

def missing_values_analysis(data):

    print("\n" + "=" * 65)
    print("QDIS - MISSING VALUES ANALYSIS")
    print("=" * 65)

    optional_fields = {

        "companies": [
            "country"
        ],

        "processes": [
            "description"
        ],

        "kpis": [
            "lower_spec_limit",
            "upper_spec_limit"
        ],

        "measurements": [
            "notes"
        ],

        "non_conformities": [
            "closed_date"
        ],

        "capa": [
            "closed_date"
        ]
    }

    results = []

    for table_name, df in data.items():

        for column in df.columns:

            missing_mask = df[column].isna()

            total_missing = int(missing_mask.sum())

            if total_missing == 0:
                continue

            # Conditional fields

            if (
                table_name in ["non_conformities", "capa"]
                and column == "closed_date"
            ):

                unexpected_missing = int(
                    (
                        missing_mask
                        & df["status"].eq("Closed")
                    ).sum()
                )

                expected_missing = (
                    total_missing - unexpected_missing
                )

                field_type = "Conditional"

            # Optional fields

            elif column in optional_fields.get(
                table_name, []
            ):

                expected_missing = total_missing

                unexpected_missing = 0

                field_type = "Optional"

            # Mandatory fields

            else:

                expected_missing = 0

                unexpected_missing = total_missing

                field_type = "Mandatory"

            results.append({

                "Table": table_name,

                "Column": column,

                "Field Type": field_type,

                "Total Missing": total_missing,

                "Expected Missing": expected_missing,

                "Unexpected Missing": unexpected_missing,

                "Result": (
                    "PASS"
                    if unexpected_missing == 0
                    else "FAIL"
                )

            })

    missing_df = pd.DataFrame(
        results,
        columns=[
            "Table",
            "Column",
            "Field Type",
            "Total Missing",
            "Expected Missing",
            "Unexpected Missing",
            "Result"
        ]
    )

    print(missing_df.to_string(index=False))

    print(
        "\nTotal missing values:",
        missing_df["Total Missing"].sum()
    )

    print(
        "Expected missing values:",
        missing_df["Expected Missing"].sum()
    )

    print(
        "Unexpected missing values:",
        missing_df["Unexpected Missing"].sum()
    )

    return missing_df


# Duplicate detection

def duplicate_detection(data):

    print("\n" + "=" * 65)
    print("QDIS - DUPLICATE DETECTION")
    print("=" * 65)

    primary_keys = {

        "companies": "company_id",
        "departments": "department_id",
        "processes": "process_id",
        "kpis": "kpi_id",
        "measurements": "measurement_id",
        "non_conformities": "nc_id",
        "capa": "capa_id",
        "risks": "risk_id"

    }

    business_keys = {

        "companies": [
            "company_name", "country"
        ],

        "departments": [
            "company_id", "department_name"
        ],

        "processes": [
            "department_id", "process_name"
        ],

        "kpis": [
            "process_id", "kpi_name"
        ],

        "measurements": [
            "kpi_id", "measurement_date"
        ],

        "risks": [
            "process_id", "description"
        ]

    }

    results = []

    for table_name, df in data.items():

        # Full row duplicates

        full_duplicates = int(
            df.duplicated().sum()
        )

        # Primary key duplicates

        primary_key = primary_keys[table_name]

        pk_duplicates = int(
            df.duplicated(
                subset=[primary_key]
            ).sum()
        )

        # Business key duplicates

        if table_name in business_keys:

            bk_duplicates = int(
                df.duplicated(
                    subset=business_keys[table_name]
                ).sum()
            )

        else:

            bk_duplicates = None

        if full_duplicates > 0 or pk_duplicates > 0:

            result = "FAIL"

        elif bk_duplicates is not None and bk_duplicates > 0:

            result = "REVIEW"

        else:

            result = "PASS"

        results.append({

            "Table": table_name,

            "Total Records": len(df),

            "Full Duplicates": full_duplicates,

            "PK Duplicates": pk_duplicates,

            "BK Duplicates": bk_duplicates,

            "Result": result

        })

    duplicates_df = pd.DataFrame(results)

    duplicates_df["BK Duplicates"] = (
        duplicates_df["BK Duplicates"]
        .astype("Int64")
    )

    print(duplicates_df.to_string(index=False))

    print(
        "\nTotal full duplicates:",
        duplicates_df["Full Duplicates"].sum()
    )

    print(
        "Total primary key duplicates:",
        duplicates_df["PK Duplicates"].sum()
    )

    print(
        "Total potential business duplicates:",
        duplicates_df["BK Duplicates"].sum()
    )

    return duplicates_df

# Referential integrity validation

def referential_integrity(data):

    print("\n" + "=" * 65)
    print("QDIS - REFERENTIAL INTEGRITY")
    print("=" * 65)

    relationships = [

        ("departments", "company_id",
         "companies", "company_id"),

        ("processes", "department_id",
         "departments", "department_id"),

        ("kpis", "process_id",
         "processes", "process_id"),

        ("measurements", "kpi_id",
         "kpis", "kpi_id"),

        ("non_conformities", "process_id",
         "processes", "process_id"),

        ("capa", "nc_id",
         "non_conformities", "nc_id"),

        ("risks", "process_id",
         "processes", "process_id")

    ]

    results = []

    for child_table, foreign_key, parent_table, primary_key in relationships:

        child_df = data[child_table]

        parent_df = data[parent_table]

        # Check missing foreign keys

        missing_mask = child_df[foreign_key].isna()

        # Check orphan records

        orphan_mask = (
            child_df[foreign_key].notna()
            & ~child_df[foreign_key].isin(
                parent_df[primary_key].dropna()
            )
        )

        missing_keys = int(missing_mask.sum())

        orphan_records = int(orphan_mask.sum())

        total_invalid = missing_keys + orphan_records

        total_records = len(child_df)

        valid_records = total_records - total_invalid

        integrity_rate = (
            valid_records / total_records * 100
            if total_records > 0 else None
        )

        results.append({

            "Child Table": child_table,

            "Foreign Key": foreign_key,

            "Parent Table": parent_table,

            "Total Records": total_records,

            "Valid Records": valid_records,

            "Missing FK": missing_keys,

            "Orphan Records": orphan_records,

            "Integrity %": integrity_rate,

            "Result": (
                "PASS"
                if total_invalid == 0
                else "FAIL"
            )

        })

    integrity_df = pd.DataFrame(results).round(2)

    print(integrity_df.to_string(index=False))

    print(
        "\nTotal relationships checked:",
        len(relationships)
    )

    print(
        "Total missing foreign keys:",
        integrity_df["Missing FK"].sum()
    )

    print(
        "Total orphan records:",
        integrity_df["Orphan Records"].sum()
    )

    return integrity_df


# Domain validation

def domain_validation(data):

    print("\n" + "=" * 65)
    print("QDIS - DOMAIN VALIDATION")
    print("=" * 65)

    results = []

    # Reusable validation function

    def check_rule(table_name, rule_name,
                   invalid_mask, total_checked=None):

        invalid_records = int(
            invalid_mask.fillna(True).sum()
        )

        if total_checked is None:

            total_checked = len(invalid_mask)

        valid_records = (
            total_checked - invalid_records
        )

        validation_rate = (
            valid_records / total_checked * 100
            if total_checked > 0 else None
        )

        results.append({

            "Table": table_name,
            "Rule": rule_name,
            "Checked": total_checked,
            "Valid": valid_records,
            "Invalid": invalid_records,
            "Validity %": validation_rate,
            "Result": (
                "FAIL" if invalid_records > 0
                else "N/A" if total_checked == 0
                else "PASS"
            )

        })

    # ======================================
    # KPI VALIDATION
    # ======================================

    kpis = data["kpis"]

    check_rule(
        "kpis",
        "Valid KPI direction",
        ~kpis["direction"].isin(
            ["higher", "lower", "range"]
        )
    )

    lsl = pd.to_numeric(
        kpis["lower_spec_limit"],
        errors="coerce"
    )

    usl = pd.to_numeric(
        kpis["upper_spec_limit"],
        errors="coerce"
    )

    target = pd.to_numeric(
        kpis["target_value"],
        errors="coerce"
    )

    check_rule(
        "kpis",
        "Coherent specification limits",
        (
            lsl.notna()
            & usl.notna()
            & (lsl > usl)
        )
        | (
            kpis["lower_spec_limit"].notna()
            & ~np.isfinite(lsl)
        )
        | (
            kpis["upper_spec_limit"].notna()
            & ~np.isfinite(usl)
        )
    )

    check_rule(
        "kpis",
        "Required specification limits",
        (
            kpis["direction"].eq("higher")
            & lsl.isna()
        )
        | (
            kpis["direction"].eq("lower")
            & usl.isna()
        )
        | (
            kpis["direction"].eq("range")
            & (lsl.isna() | usl.isna())
        )
    )

    check_rule(
        "kpis",
        "Target within specification limits",
        ~np.isfinite(target)
        | (
            lsl.notna()
            & (target < lsl)
        )
        | (
            usl.notna()
            & (target > usl)
        )
    )

    # ======================================
    # MEASUREMENT VALIDATION
    # ======================================

    measurements = data["measurements"]

    measured_values = pd.to_numeric(
        measurements["measured_value"],
        errors="coerce"
    )

    check_rule(
        "measurements",
        "Finite numerical measurements",
        ~np.isfinite(measured_values)
    )

    measurement_units = measurements.merge(
        kpis[["kpi_id", "unit"]],
        on="kpi_id",
        how="left",
        validate="many_to_one"
    )

    percentage_data = measurement_units[
        measurement_units["unit"].isin(
            ["%", "percent", "percentage"]
        )
    ]

    percentage_values = pd.to_numeric(
        percentage_data["measured_value"],
        errors="coerce"
    )

    check_rule(
        "measurements",
        "Percentage between 0 and 100",
        ~np.isfinite(percentage_values)
        | (percentage_values < 0)
        | (percentage_values > 100)
    )

    # ======================================
    # NON-CONFORMITY VALIDATION
    # ======================================

    nc = data["non_conformities"]

    valid_severities = [
        "Low", "Medium", "High", "Critical"
    ]

    valid_statuses = [
        "Open", "In Progress", "Closed"
    ]

    check_rule(
        "non_conformities",
        "Valid NC severity",
        ~nc["severity"].isin(valid_severities)
    )

    check_rule(
        "non_conformities",
        "Valid NC status",
        ~nc["status"].isin(valid_statuses)
    )

    costs = pd.to_numeric(
        nc["cost"],
        errors="coerce"
    )

    check_rule(
        "non_conformities",
        "Non-negative finite cost",
        ~np.isfinite(costs) | (costs < 0)
    )

    # ======================================
    # CAPA VALIDATION
    # ======================================

    capa = data["capa"]

    check_rule(
        "capa",
        "Valid CAPA action type",
        ~capa["action_type"].isin(
            ["Corrective", "Preventive"]
        )
    )

    check_rule(
        "capa",
        "Valid CAPA status",
        ~capa["status"].isin(valid_statuses)
    )

    # ======================================
    # FMEA RISK VALIDATION
    # ======================================

    risks = data["risks"]

    risk_scores = {}

    for column in [
        "severity",
        "occurrence",
        "detection"
    ]:

        values = pd.to_numeric(
            risks[column],
            errors="coerce"
        )

        risk_scores[column] = values

        check_rule(
            "risks",
            f"Valid {column} score",
            ~values.between(1, 10)
            | (values % 1 != 0)
        )

    calculated_rpn = (
        risk_scores["severity"]
        * risk_scores["occurrence"]
        * risk_scores["detection"]
    )

    stored_rpn = pd.to_numeric(
        risks["rpn"],
        errors="coerce"
    )

    check_rule(
        "risks",
        "Correct RPN calculation",
        ~np.isfinite(stored_rpn)
        | ~np.isfinite(calculated_rpn)
        | (stored_rpn != calculated_rpn)
    )

    # ======================================
    # VALIDATION REPORT
    # ======================================

    domain_df = pd.DataFrame(results).round(2)

    print(domain_df.to_string(index=False))

    print("\nTotal rules checked:", len(domain_df))

    print(
        "Rules passed:",
        domain_df["Result"].eq("PASS").sum()
    )

    print(
        "Rules failed:",
        domain_df["Result"].eq("FAIL").sum()
    )

    print(
        "Rules not applicable:",
        domain_df["Result"].eq("N/A").sum()
    )

    print(
        "Total validation violations:",
        domain_df["Invalid"].sum()
    )

    return domain_df



# Date validation

def date_validation(data):

    print("\n" + "=" * 65)
    print("QDIS - DATE VALIDATION")
    print("=" * 65)

    reference_date = pd.Timestamp("2026-11-25")

    results = []

    # Reusable validation function

    def check_rule(table_name, rule_name, invalid_mask):

        total_checked = len(invalid_mask)

        invalid_records = int(
            invalid_mask.fillna(True).sum()
        )

        valid_records = (
            total_checked - invalid_records
        )

        validation_rate = (
            valid_records / total_checked * 100
            if total_checked > 0 else None
        )

        results.append({

            "Table": table_name,
            "Rule": rule_name,
            "Checked": total_checked,
            "Valid": valid_records,
            "Invalid": invalid_records,
            "Validity %": validation_rate,

            "Result": (
                "FAIL" if invalid_records > 0
                else "N/A" if total_checked == 0
                else "PASS"
            )

        })

    # ======================================
    # DATE FORMAT VALIDATION
    # ======================================

    date_fields = {

        "measurements": [
            "measurement_date"
        ],

        "non_conformities": [
            "detected_date",
            "closed_date"
        ],

        "capa": [
            "opened_date",
            "due_date",
            "closed_date"
        ]

    }

    parsed_dates = {}

    for table_name, columns in date_fields.items():

        df = data[table_name]

        parsed_dates[table_name] = {}

        for column in columns:

            converted = pd.to_datetime(
                df[column],
                format="%Y-%m-%d",
                errors="coerce"
            )

            parsed_dates[table_name][column] = converted

            present_mask = df[column].notna()

            invalid_mask = converted[
                present_mask
            ].isna()

            check_rule(
                table_name,
                f"Valid {column} format",
                invalid_mask
            )

    # ======================================
    # MEASUREMENT DATE VALIDATION
    # ======================================

    measurement_dates = parsed_dates[
        "measurements"
    ]["measurement_date"]

    check_rule(
        "measurements",
        "No future measurements",
        measurement_dates.dropna() > reference_date
    )

    # ======================================
    # NON-CONFORMITY DATE VALIDATION
    # ======================================

    nc = data["non_conformities"]

    detected = parsed_dates[
        "non_conformities"
    ]["detected_date"]

    nc_closed = parsed_dates[
        "non_conformities"
    ]["closed_date"]

    check_rule(
        "non_conformities",
        "No future NC detection",
        detected.dropna() > reference_date
    )

    nc_pair_mask = (
        detected.notna()
        & nc_closed.notna()
    )

    check_rule(
        "non_conformities",
        "Closure after detection",
        nc_closed[nc_pair_mask]
        < detected[nc_pair_mask]
    )

    check_rule(
        "non_conformities",
        "No future NC closure",
        nc_closed.dropna() > reference_date
    )

    check_rule(
        "non_conformities",
        "Consistent NC closure status",
        (
            nc["status"].eq("Closed")
            & nc["closed_date"].isna()
        )
        | (
            nc["status"].ne("Closed")
            & nc["closed_date"].notna()
        )
    )

    # ======================================
    # CAPA DATE VALIDATION
    # ======================================

    capa = data["capa"]

    opened = parsed_dates[
        "capa"
    ]["opened_date"]

    due = parsed_dates[
        "capa"
    ]["due_date"]

    closed = parsed_dates[
        "capa"
    ]["closed_date"]

    check_rule(
        "capa",
        "No future CAPA opening",
        opened.dropna() > reference_date
    )

    due_pair_mask = (
        opened.notna()
        & due.notna()
    )

    check_rule(
        "capa",
        "Due date after opening",
        due[due_pair_mask]
        < opened[due_pair_mask]
    )

    closed_pair_mask = (
        opened.notna()
        & closed.notna()
    )

    check_rule(
        "capa",
        "Closure after opening",
        closed[closed_pair_mask]
        < opened[closed_pair_mask]
    )

    check_rule(
        "capa",
        "No future CAPA closure",
        closed.dropna() > reference_date
    )

    check_rule(
        "capa",
        "Consistent CAPA closure status",
        (
            capa["status"].eq("Closed")
            & capa["closed_date"].isna()
        )
        | (
            capa["status"].ne("Closed")
            & capa["closed_date"].notna()
        )
    )

    # ======================================
    # DATE VALIDATION REPORT
    # ======================================

    dates_df = pd.DataFrame(results).round(2)

    print(dates_df.to_string(index=False))

    print("\nReference date:", reference_date.date())

    print(
        "Total rules checked:",
        len(dates_df)
    )

    print(
        "Rules passed:",
        dates_df["Result"].eq("PASS").sum()
    )

    print(
        "Rules failed:",
        dates_df["Result"].eq("FAIL").sum()
    )

    print(
        "Rules not applicable:",
        dates_df["Result"].eq("N/A").sum()
    )

    print(
        "Total date violations:",
        dates_df["Invalid"].sum()
    )

    return dates_df


# Business consistency validation

def business_consistency(data):

    print("\n" + "=" * 65)
    print("QDIS - BUSINESS CONSISTENCY")
    print("=" * 65)

    results = []

    nc = data["non_conformities"].copy()

    capa = data["capa"].copy()

    # Reusable business rule function

    def check_rule(rule_name, invalid_mask,
                   failure_result="FAIL"):

        total_checked = len(invalid_mask)

        invalid_records = int(
            invalid_mask.fillna(True).sum()
        )

        valid_records = (
            total_checked - invalid_records
        )

        compliance_rate = (
            valid_records / total_checked * 100
            if total_checked > 0 else None
        )

        results.append({

            "Rule": rule_name,

            "Checked": total_checked,

            "Valid": valid_records,

            "Violations": invalid_records,

            "Compliance %": compliance_rate,

            "Result": (
                failure_result
                if invalid_records > 0
                else "N/A"
                if total_checked == 0
                else "PASS"
            )

        })

    # ======================================
    # PREPARE CAPA DATA
    # ======================================

    corrective = capa[
        capa["action_type"].eq("Corrective")
    ]

    preventive = capa[
        capa["action_type"].eq("Preventive")
    ]

    pending_corrective = corrective[
        corrective["status"].ne("Closed")
    ]

    closed_nc = nc[
        nc["status"].eq("Closed")
    ]

    critical_nc = nc[
        nc["severity"].eq("Critical")
    ]

    high_nc = nc[
        nc["severity"].eq("High")
    ]

    # ======================================
    # RULE 1 - CLOSED NC WITH OPEN CAPA
    # ======================================

    check_rule(
        "Closed NC with pending corrective actions",
        closed_nc["nc_id"].isin(
            pending_corrective["nc_id"]
        ),
        failure_result="REVIEW"
    )

    # ======================================
    # RULE 2 - CRITICAL NC WITH CORRECTIVE
    # ======================================

    check_rule(
        "Critical NC requires corrective action",
        ~critical_nc["nc_id"].isin(
            corrective["nc_id"]
        )
    )

    # ======================================
    # RULE 3 - HIGH NC WITH CORRECTIVE
    # ======================================

    check_rule(
        "High NC requires corrective action",
        ~high_nc["nc_id"].isin(
            corrective["nc_id"]
        )
    )

    # ======================================
    # PREPARE CROSS-TABLE DATES
    # ======================================

    capa_nc = capa.merge(

        nc[
            [
                "nc_id",
                "detected_date",
                "closed_date",
                "status"
            ]
        ],

        on="nc_id",

        how="inner",

        suffixes=("_capa", "_nc"),

        validate="many_to_one"

    )

    opened = pd.to_datetime(
        capa_nc["opened_date"],
        errors="coerce"
    )

    detected = pd.to_datetime(
        capa_nc["detected_date"],
        errors="coerce"
    )

    nc_closed_date = pd.to_datetime(
        capa_nc["closed_date_nc"],
        errors="coerce"
    )

    capa_closed_date = pd.to_datetime(
        capa_nc["closed_date_capa"],
        errors="coerce"
    )

    # ======================================
    # RULE 4 - CAPA OPENING SEQUENCE
    # ======================================

    valid_date_pairs = (
        opened.notna()
        & detected.notna()
    )

    check_rule(
        "CAPA opening before NC detection",
        opened[valid_date_pairs]
        < detected[valid_date_pairs]
    )

    # ======================================
    # RULE 5 - CROSS-TABLE CLOSURE
    # ======================================

    closed_corrective_mask = (

        capa_nc["action_type"].eq("Corrective")

        & capa_nc["status_capa"].eq("Closed")

        & capa_nc["status_nc"].eq("Closed")

        & nc_closed_date.notna()

        & capa_closed_date.notna()

    )

    check_rule(
        "NC closed before corrective action",
        nc_closed_date[closed_corrective_mask]
        < capa_closed_date[closed_corrective_mask],
        failure_result="REVIEW"
    )

    # ======================================
    # RULE 6 - CRITICAL NC WITH PREVENTIVE
    # ======================================

    check_rule(
        "Critical NC requires preventive action",
        ~critical_nc["nc_id"].isin(
            preventive["nc_id"]
        )
    )

    # ======================================
    # RULE 7 - HIGH NC WITH PREVENTIVE
    # ======================================

    check_rule(
        "High NC requires preventive action",
        ~high_nc["nc_id"].isin(
            preventive["nc_id"]
        )
    )

    # ======================================
    # BUSINESS CONSISTENCY REPORT
    # ======================================

    consistency_df = pd.DataFrame(
        results
    ).round(2)

    print(
        consistency_df.to_string(index=False)
    )

    print(
        "\nTotal business rules checked:",
        len(consistency_df)
    )

    print(
        "Rules passed:",
        consistency_df["Result"].eq("PASS").sum()
    )

    print(
        "Rules failed:",
        consistency_df["Result"].eq("FAIL").sum()
    )

    print(
        "Rules requiring review:",
        consistency_df["Result"].eq("REVIEW").sum()
    )

    print(
        "Rules not applicable:",
        consistency_df["Result"].eq("N/A").sum()
    )

    print(
        "Total business rule violations:",
        consistency_df["Violations"].sum()
    )

    return consistency_df

# ==========================================
# Data Quality Score
# ==========================================

def data_quality_score(
    profiling_df,
    missing_df,
    duplicates_df,
    integrity_df,
    domain_df,
    dates_df,
    consistency_df
):

    print("\n" + "=" * 75)
    print("QDIS - DATA QUALITY SCORE")
    print("=" * 75)

    # Reusable score calculation

    def calculate_score(valid, total):

        if total == 0:
            return np.nan

        return 100 * valid / total

    # ======================================
    # 1. COMPLETENESS
    # ======================================

    total_cells = (
        profiling_df["Total Values"].sum()
    )

    expected_missing = (
        missing_df["Expected Missing"].sum()
    )

    unexpected_missing = (
        missing_df["Unexpected Missing"].sum()
    )

    applicable_cells = (
        total_cells - expected_missing
    )

    completeness_score = calculate_score(

        applicable_cells - unexpected_missing,

        applicable_cells

    )

    # ======================================
    # 2. UNIQUENESS
    # ======================================

    total_records = (
        duplicates_df["Total Records"].sum()
    )

    duplicate_records = (
        duplicates_df["PK Duplicates"].sum()
    )

    uniqueness_score = calculate_score(

        total_records - duplicate_records,

        total_records

    )

    # ======================================
    # 3. REFERENTIAL INTEGRITY
    # ======================================

    integrity_score = calculate_score(

        integrity_df["Valid Records"].sum(),

        integrity_df["Total Records"].sum()

    )

    # ======================================
    # 4. DOMAIN VALIDITY
    # ======================================

    domain_score = calculate_score(

        domain_df["Valid"].sum(),

        domain_df["Checked"].sum()

    )

    # ======================================
    # 5. TEMPORAL VALIDITY
    # ======================================

    temporal_score = calculate_score(

        dates_df["Valid"].sum(),

        dates_df["Checked"].sum()

    )

    # ======================================
    # 6. BUSINESS CONSISTENCY
    # ======================================

    consistency_score = calculate_score(

        consistency_df["Valid"].sum(),

        consistency_df["Checked"].sum()

    )

    # ======================================
    # BUILD SCORECARD
    # ======================================

    score_df = pd.DataFrame({

        "Dimension": [

            "Completeness",
            "Uniqueness",
            "Referential Integrity",
            "Domain Validity",
            "Temporal Validity",
            "Business Consistency"

        ],

        "Score": [

            completeness_score,
            uniqueness_score,
            integrity_score,
            domain_score,
            temporal_score,
            consistency_score

        ],

        "Weight": [

            0.20,
            0.15,
            0.20,
            0.20,
            0.10,
            0.15

        ]

    })

    score_df["Weighted Score"] = (

        score_df["Score"]
        * score_df["Weight"]

    )

    # Calculate overall score

    applicable = score_df["Score"].notna()

    applicable_weight = score_df.loc[
        applicable, "Weight"
    ].sum()

    if applicable_weight > 0:

        overall_score = (

            score_df.loc[
                applicable, "Weighted Score"
            ].sum()

            / applicable_weight

        )

    else:

        overall_score = np.nan

    # Classify overall score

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

    # Display scorecard

    print(

        score_df.round(4)
        .to_string(index=False)

    )

    print(
        f"\nOverall Data Quality Score: "
        f"{overall_score:.2f}/100"
    )

    print("Classification:", classification)

    # Business consistency warnings

    review_rules = int(

        consistency_df["Result"]
        .eq("REVIEW")
        .sum()

    )

    print(
        "Business rules requiring review:",
        review_rules
    )

    return score_df, overall_score

# Main program


# Main program

def main():

    data = load_data()

    database_overview(data)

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


if __name__ == "__main__":
    main()
