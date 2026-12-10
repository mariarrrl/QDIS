
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline

from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.dummy import DummyClassifier
from sklearn.inspection import permutation_importance

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    brier_score_loss
)

from feature_engineering import (
    NC_FEATURES,
    CAPA_FEATURES,
    ANOMALY_FEATURES
)


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data/processed/machine_learning"

MODEL_DIR = BASE_DIR / "machine_learning/models"

REPORT_DIR = BASE_DIR / "reports/machine_learning"

RANDOM_STATE = 42

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# Preprocessing
# ==========================================

def create_preprocessor(df, features):

    categorical = [
        col for col in features
        if not pd.api.types.is_numeric_dtype(df[col])
    ]

    numerical = [
        col for col in features
        if col not in categorical
    ]

    return ColumnTransformer([

        (
            "numerical",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler())
            ]),
            numerical
        ),

        (
            "categorical",
            Pipeline([
                ("imputer", SimpleImputer(
                    strategy="most_frequent"
                )),
                ("encoder", OneHotEncoder(
                    handle_unknown="ignore"
                ))
            ]),
            categorical
        )

    ])


# ==========================================
# Temporal Train-Test Split
# ==========================================

def temporal_split(df, date_column, label_date=None):

    df = df.copy()

    df[date_column] = pd.to_datetime(df[date_column])

    dates = sorted(df[date_column].dropna().unique())

    if len(dates) < 5:
        raise ValueError("Insufficient temporal observations.")

    cutoff = pd.Timestamp(
        dates[int(len(dates) * 0.8)]
    )

    train = df.loc[
        df[date_column].lt(cutoff)
    ].copy()

    test = df.loc[
        df[date_column].ge(cutoff)
    ].copy()

    if label_date is not None:

        train = train.loc[
            pd.to_datetime(train[label_date]).lt(cutoff)
        ].copy()

    if train.empty or test.empty:
        raise ValueError("Empty training or test partition.")

    return train, test, cutoff


# ==========================================
# Classification Models
# ==========================================

def create_classifiers():

    return {

        "Dummy Baseline": DummyClassifier(
            strategy="prior"
        ),

        "Logistic Regression": LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=RANDOM_STATE
        ),

        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            max_depth=8,
            min_samples_leaf=5,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1
        )

    }


# ==========================================
# Classification Evaluation
# ==========================================

def evaluate_classifier(y_true, prediction, probability):

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        prediction,
        labels=[0, 1]
    ).ravel()

    both_classes = len(np.unique(y_true)) == 2

    return {

        "Accuracy": accuracy_score(y_true, prediction),

        "Balanced_Accuracy": (
            balanced_accuracy_score(y_true, prediction)
            if both_classes else np.nan
        ),

        "Precision": precision_score(
            y_true, prediction, zero_division=0
        ),

        "Recall": recall_score(
            y_true, prediction, zero_division=0
        ),

        "F1": f1_score(
            y_true, prediction, zero_division=0
        ),

        "ROC_AUC": (
            roc_auc_score(y_true, probability)
            if both_classes else np.nan
        ),

        "PR_AUC": (
            average_precision_score(y_true, probability)
            if both_classes else np.nan
        ),

        "Brier_Score": brier_score_loss(
            y_true, probability
        ),

        "TN": int(tn),
        "FP": int(fp),
        "FN": int(fn),
        "TP": int(tp)

    }


# ==========================================
# Classification Training
# ==========================================

def train_classification(
    task,
    df,
    features,
    target,
    date_column,
    label_date
):

    train, test, cutoff = temporal_split(
        df,
        date_column,
        label_date
    )

    X_train = train[features]
    y_train = train[target]

    X_test = test[features]
    y_test = test[target]

    if y_train.nunique() != 2:

        raise ValueError(
            f"{task}: both training classes are required."
        )

    metrics = []
    predictions = []
    importance_results = []

    for model_name, estimator in create_classifiers().items():

        pipeline = Pipeline([

            (
                "preprocessor",
                create_preprocessor(train, features)
            ),

            ("model", estimator)

        ])

        pipeline.fit(X_train, y_train)

        prediction = pipeline.predict(X_test)

        probability = pipeline.predict_proba(
            X_test
        )[:, 1]

        result = evaluate_classifier(
            y_test,
            prediction,
            probability
        )

        result.update({

            "Task": task,
            "Model": model_name,
            "Train_Records": len(train),
            "Test_Records": len(test),
            "Train_Positive_Rate": y_train.mean(),
            "Test_Positive_Rate": y_test.mean(),
            "Temporal_Cutoff": str(cutoff.date())

        })

        metrics.append(result)

        # Save model

        model_filename = (
            task + "_" + model_name
            .lower().replace(" ", "_") + ".joblib"
        )

        joblib.dump(
            pipeline,
            MODEL_DIR / model_filename
        )

        # Save holdout predictions

        output = test.copy()

        output["Task"] = task
        output["Model"] = model_name

        output["Actual"] = y_test.to_numpy()
        output["Prediction"] = prediction
        output["Estimated_Risk"] = probability

        predictions.append(output)

        # Permutation importance on holdout data

        if (
            model_name != "Dummy Baseline"
            and y_test.nunique() == 2
        ):

            importance = permutation_importance(
                pipeline,
                X_test,
                y_test,
                scoring="average_precision",
                n_repeats=5,
                random_state=RANDOM_STATE,
                n_jobs=-1
            )

            for feature, mean, std in zip(
                features,
                importance.importances_mean,
                importance.importances_std
            ):

                importance_results.append({

                    "Task": task,
                    "Model": model_name,
                    "Feature": feature,
                    "Importance": mean,
                    "Importance_STD": std

                })

        print(
            f"{task} | {model_name} | "
            f"F1: {result['F1']:.4f} | "
            f"PR-AUC: {result['PR_AUC']:.4f}"
        )

    return (
        pd.DataFrame(metrics),
        pd.concat(predictions, ignore_index=True),
        pd.DataFrame(importance_results)
    )


# ==========================================
# Anomaly Detection
# ==========================================

def train_anomaly_detection(df):

    train, test, cutoff = temporal_split(
        df,
        "measurement_date"
    )

    model = Pipeline([

        (
            "scaler",
            StandardScaler()
        ),

        (
            "isolation_forest",
            IsolationForest(
                n_estimators=300,
                contamination=0.03,
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
        )

    ])

    model.fit(train[ANOMALY_FEATURES])

    result = test.copy()

    result["Anomaly_Score"] = (
        -model.decision_function(
            test[ANOMALY_FEATURES]
        )
    )

    result["Is_Anomaly"] = (

        model.predict(
            test[ANOMALY_FEATURES]
        ) == -1

    ).astype(int)

    result["Detection_Category"] = np.select(

        [
            result["Is_Anomaly"].eq(1)
            & result["current_oos"].eq(1),

            result["Is_Anomaly"].eq(1),

            result["current_oos"].eq(1)
        ],

        [
            "Anomaly and OOS",
            "Anomaly within specifications",
            "OOS without anomaly flag"
        ],

        default="No detected anomaly or OOS"

    )

    result = result.sort_values(
        "Anomaly_Score",
        ascending=False
    )

    joblib.dump(
        model,
        MODEL_DIR / "isolation_forest.joblib"
    )

    summary = pd.DataFrame([{

        "Train_Records": len(train),
        "Test_Records": len(test),
        "Detected_Anomalies": int(
            result["Is_Anomaly"].sum()
        ),
        "Anomaly_Rate": result["Is_Anomaly"].mean(),
        "OOS_Records": int(
            result["current_oos"].sum()
        ),
        "Anomaly_OOS_Overlap": int((
            result["Is_Anomaly"].eq(1)
            & result["current_oos"].eq(1)
        ).sum()),
        "Temporal_Cutoff": str(cutoff.date())

    }])

    return result, summary


# ==========================================
# Export Results
# ==========================================

def export_dataframe(df, name):

    df.to_csv(
        REPORT_DIR / f"{name}.csv",
        index=False,
        encoding="utf-8-sig"
    )


# ==========================================
# Main Machine Learning Pipeline
# ==========================================

def main():

    print("=" * 60)
    print("QDIS MACHINE LEARNING PIPELINE")
    print("=" * 60)

    nc = pd.read_csv(
        DATA_DIR / "nc_prediction_dataset.csv"
    )

    capa = pd.read_csv(
        DATA_DIR / "capa_prediction_dataset.csv"
    )

    anomaly = pd.read_csv(
        DATA_DIR / "anomaly_detection_dataset.csv"
    )

    # Non-Conformity Prediction

    nc_metrics, nc_predictions, nc_importance = (
        train_classification(
            "NC_Prediction",
            nc,
            NC_FEATURES,
            "target_next_oos",
            "measurement_date",
            "target_date"
        )
    )

    # CAPA Delay Prediction

    capa_metrics, capa_predictions, capa_importance = (
        train_classification(
            "CAPA_Delay",
            capa,
            CAPA_FEATURES,
            "target_delay",
            "opened_date",
            "label_available_date"
        )
    )

    # Anomaly Detection

    anomalies, anomaly_summary = (
        train_anomaly_detection(anomaly)
    )

    # Consolidate results

    metrics = pd.concat(
        [nc_metrics, capa_metrics],
        ignore_index=True
    )

    importance = pd.concat(
        [nc_importance, capa_importance],
        ignore_index=True
    )

    if importance.empty:

        importance = pd.DataFrame(columns=[
            "Task", "Model", "Feature",
            "Importance", "Importance_STD"
        ])

    # Export

    export_dataframe(metrics, "model_metrics")

    export_dataframe(
        nc_predictions,
        "nc_predictions"
    )

    export_dataframe(
        capa_predictions,
        "capa_predictions"
    )

    export_dataframe(
        importance,
        "feature_importance"
    )

    export_dataframe(
        anomalies,
        "anomaly_results"
    )

    export_dataframe(
        anomaly_summary,
        "anomaly_summary"
    )

    metadata = {

        "project": "QDIS",

        "dataset_type": "Synthetic",

        "generated_at": pd.Timestamp.now().isoformat(),

        "evaluation": "Chronological holdout",

        "classification_models": 6,

        "anomaly_models": 1,

        "total_models": 7,

        "classification_threshold": 0.5,

        "isolation_forest_contamination": 0.03,

        "limitations": [

            "Synthetic demonstration data",

            "No external industrial validation",

            "Predicted scores are not calibrated risks",

            "Holdout results must not be used for tuning",

            "Feature importance is not causal evidence",

            "Anomalies are not confirmed defects"

        ]

    }

    with open(
        REPORT_DIR / "ml_metadata.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4
        )

    print("\nMODEL PERFORMANCE")

    print(metrics[[
        "Task",
        "Model",
        "Accuracy",
        "Recall",
        "F1",
        "ROC_AUC",
        "PR_AUC"
    ]].round(4).to_string(index=False))

    print("\nANOMALY DETECTION")

    print(anomaly_summary.to_string(index=False))

    print("\nModels saved:", MODEL_DIR)

    print("Results saved:", REPORT_DIR)

    print("\nMACHINE LEARNING PIPELINE COMPLETED")


if __name__ == "__main__":

    main()
