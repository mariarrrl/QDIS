
# ==========================================
# QDIS - Machine Learning Feature Engineering
# ==========================================

import sqlite3
import numpy as np
import pandas as pd

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

DATABASE_PATH = BASE_DIR / "database" / "qdis.db"

OUTPUT_DIR = (
    BASE_DIR / "data" / "processed" / "machine_learning"
)

REFERENCE_DATE = pd.Timestamp("2026-11-25")


# ==========================================
# Model Feature Definitions
# ==========================================

NC_FEATURES = [
    "company_name",
    "department_name",
    "process_name",
    "kpi_name",
    "direction",
    "normalized_value",
    "lag_1",
    "lag_2",
    "lag_3",
    "rolling_mean_7",
    "rolling_std_7",
    "rolling_mean_14",
    "rolling_std_14",
    "change_1",
    "distance_to_limit",
    "current_oos",
    "rolling_oos_rate_7"
]

ANOMALY_FEATURES = [
    "normalized_value",
    "change_1",
    "historical_deviation_7",
    "historical_std_7",
    "distance_to_limit"
]

CAPA_FEATURES = [
    "company_name",
    "department_name",
    "process_name",
    "severity",
    "action_type",
    "planned_duration",
    "nc_age_at_opening",
    "opening_month",
    "opening_weekday"
]


# ==========================================
# Database Loading
# ==========================================

def load_database():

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

    uri = DATABASE_PATH.resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(uri, uri=True)

    try:

        return {
            table: pd.read_sql_query(
                f'SELECT * FROM "{table}"',
                connection
            )
            for table in tables
        }

    finally:

        connection.close()


# ==========================================
# Organizational Context
# ==========================================

def prepare_organization(database):

    return (
        database["processes"]
        .merge(
            database["departments"],
            on="department_id",
            validate="many_to_one"
        )
        .merge(
            database["companies"],
            on="company_id",
            validate="many_to_one"
        )
    )


# ==========================================
# Measurement Feature Engineering
# ==========================================

def prepare_measurement_features(database):

    organization = prepare_organization(database)

    df = (
        database["measurements"]
        .merge(
            database["kpis"],
            on="kpi_id",
            validate="many_to_one"
        )
        .merge(
            organization,
            on="process_id",
            validate="many_to_one"
        )
    )

    df["measurement_date"] = pd.to_datetime(
        df["measurement_date"]
    )

    df = df.sort_values([
        "kpi_id",
        "measurement_date"
    ]).reset_index(drop=True)

    if df.duplicated([
        "kpi_id", "measurement_date"
    ]).any():

        raise ValueError(
            "Duplicate KPI measurement dates."
        )

    # Normalize values using specification limits

    df["spec_width"] = (
        df["upper_spec_limit"]
        - df["lower_spec_limit"]
    )

    df = df.loc[
        df["spec_width"].gt(0)
    ].copy()

    df["normalized_value"] = (
        df["measured_value"]
        - df["lower_spec_limit"]
    ) / df["spec_width"]

    df["distance_to_limit"] = np.minimum(
        df["normalized_value"],
        1 - df["normalized_value"]
    )

    # Current out-of-specification indicator

    df["current_oos"] = (
        df["measured_value"].lt(
            df["lower_spec_limit"]
        )
        |
        df["measured_value"].gt(
            df["upper_spec_limit"]
        )
    ).astype(int)

    grouped = df.groupby("kpi_id")

    # Historical lags

    for lag in [1, 2, 3]:

        df[f"lag_{lag}"] = (
            grouped["normalized_value"].shift(lag)
        )

    # Rolling features available at prediction time

    for window in [7, 14]:

        df[f"rolling_mean_{window}"] = (
            grouped["normalized_value"].transform(
                lambda values: values.rolling(
                    window,
                    min_periods=window
                ).mean()
            )
        )

        df[f"rolling_std_{window}"] = (
            grouped["normalized_value"].transform(
                lambda values: values.rolling(
                    window,
                    min_periods=window
                ).std()
            )
        )

    df["change_1"] = (
        df["normalized_value"] - df["lag_1"]
    )

    df["rolling_oos_rate_7"] = (
        grouped["current_oos"].transform(
            lambda values: values.rolling(
                7,
                min_periods=7
            ).mean()
        )
    )

    # Historical baseline excludes current measurement

    historical_mean = (
        grouped["normalized_value"].transform(
            lambda values: values.shift(1)
            .rolling(7, min_periods=7).mean()
        )
    )

    df["historical_std_7"] = (
        grouped["normalized_value"].transform(
            lambda values: values.shift(1)
            .rolling(7, min_periods=7).std()
        )
    )

    df["historical_deviation_7"] = (
        df["normalized_value"] - historical_mean
    )

    # Prediction target: next measurement OOS

    df["target_next_oos"] = (
        grouped["current_oos"].shift(-1)
    )

    df["target_date"] = (
        grouped["measurement_date"].shift(-1)
    )

    return df


# ==========================================
# Non-Conformity Prediction Dataset
# ==========================================

def prepare_nc_prediction_dataset(database):

    df = prepare_measurement_features(database)

    columns = [
        "measurement_id",
        "kpi_id",
        "measurement_date",
        "target_date"
    ] + NC_FEATURES + ["target_next_oos"]

    df = df[columns].replace(
        [np.inf, -np.inf],
        np.nan
    )

    df = df.dropna(
        subset=NC_FEATURES + ["target_next_oos"]
    ).copy()

    df["target_next_oos"] = (
        df["target_next_oos"].astype(int)
    )

    return df.reset_index(drop=True)


# ==========================================
# Anomaly Detection Dataset
# ==========================================

def prepare_anomaly_dataset(database):

    df = prepare_measurement_features(database)

    columns = [
        "measurement_id",
        "kpi_id",
        "company_name",
        "process_name",
        "kpi_name",
        "measurement_date",
        "measured_value",
        "current_oos"
    ] + ANOMALY_FEATURES

    df = df[columns].replace(
        [np.inf, -np.inf],
        np.nan
    )

    df = df.dropna(
        subset=ANOMALY_FEATURES
    )

    return df.reset_index(drop=True)


# ==========================================
# CAPA Delay Prediction Dataset
# ==========================================

def prepare_capa_prediction_dataset(database):

    organization = prepare_organization(database)

    df = (
        database["capa"]
        .merge(
            database["non_conformities"][[
                "nc_id",
                "process_id",
                "severity",
                "detected_date"
            ]],
            on="nc_id",
            validate="many_to_one"
        )
        .merge(
            organization,
            on="process_id",
            validate="many_to_one"
        )
    )

    for column in [
        "opened_date",
        "due_date",
        "closed_date",
        "detected_date"
    ]:

        df[column] = pd.to_datetime(
            df[column],
            errors="coerce"
        )

    df["planned_duration"] = (
        df["due_date"] - df["opened_date"]
    ).dt.days

    df["nc_age_at_opening"] = (
        df["opened_date"] - df["detected_date"]
    ).dt.days

    df["opening_month"] = (
        df["opened_date"].dt.month
    )

    df["opening_weekday"] = (
        df["opened_date"].dt.dayofweek
    )

    # Only use actions whose deadline has passed
    # or whose closure is already observed.

    valid_closed = (
        df["status"].eq("Closed")
        & df["closed_date"].notna()
        & df["closed_date"].le(REFERENCE_DATE)
    )

    overdue_pending = (
        df["status"].isin(["Open", "In Progress"])
        & df["due_date"].lt(REFERENCE_DATE)
    )

    df = df.loc[
        valid_closed | overdue_pending
    ].copy()

    df["target_delay"] = (
        df["closed_date"].gt(df["due_date"])
        |
        (
            df["status"].isin(["Open", "In Progress"])
            & df["due_date"].lt(REFERENCE_DATE)
        )
    ).astype(int)

    # Date when the binary outcome became observable

    df["label_available_date"] = df[
        "closed_date"
    ].where(
        df["closed_date"].le(df["due_date"]),
        df["due_date"] + pd.Timedelta(days=1)
    )

    df = df.loc[
        df["planned_duration"].ge(0)
        & df["nc_age_at_opening"].ge(0)
        & df["opened_date"].le(REFERENCE_DATE)
    ]

    columns = [
        "capa_id",
        "nc_id",
        "opened_date",
        "label_available_date"
    ] + CAPA_FEATURES + ["target_delay"]

    df = df[columns].dropna()

    return df.reset_index(drop=True)


# ==========================================
# Feature Validation
# ==========================================

def validate_features(df, features, target=None):

    if df.empty:

        raise ValueError("Empty ML dataset.")

    if df[features].isna().any().any():

        raise ValueError(
            "Missing values in model features."
        )

    if target is not None:

        if target in features:

            raise ValueError(
                "Target leakage detected."
            )

        if set(df[target].unique()) != {0, 1}:

            raise ValueError(
                "Both target classes are required."
            )

    return True


# ==========================================
# Dataset Summary
# ==========================================

def print_dataset_summary(
    name, df, features, target=None
):

    print("\n" + "=" * 55)

    print(name)

    print("=" * 55)

    print(f"Records: {len(df):,}")

    print(f"Model features: {len(features)}")

    print(f"Missing values: {df[features].isna().sum().sum()}")

    if target is not None:

        print("\nTarget distribution:")

        print(df[target].value_counts().sort_index())

        print(
            f"Positive class rate: "
            f"{100 * df[target].mean():.2f}%"
        )


# ==========================================
# Main
# ==========================================

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    database = load_database()

    nc = prepare_nc_prediction_dataset(database)

    anomaly = prepare_anomaly_dataset(database)

    capa = prepare_capa_prediction_dataset(database)

    datasets = [

        (
            "Non-Conformity Prediction",
            "nc_prediction_dataset.csv",
            nc,
            NC_FEATURES,
            "target_next_oos"
        ),

        (
            "Anomaly Detection",
            "anomaly_detection_dataset.csv",
            anomaly,
            ANOMALY_FEATURES,
            None
        ),

        (
            "CAPA Delay Prediction",
            "capa_prediction_dataset.csv",
            capa,
            CAPA_FEATURES,
            "target_delay"
        )

    ]

    for name, filename, df, features, target in datasets:

        validate_features(
            df, features, target
        )

        print_dataset_summary(
            name, df, features, target
        )

        output_path = OUTPUT_DIR / filename

        df.to_csv(
            output_path,
            index=False,
            encoding="utf-8-sig"
        )

        print(f"\nExported: {output_path}")

    print("\nFeature engineering completed successfully.")


if __name__ == "__main__":

    main()
