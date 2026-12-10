
import json
import unittest
from pathlib import Path

import pandas as pd
import numpy as np
import joblib


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data/processed/machine_learning"

MODEL_DIR = BASE_DIR / "machine_learning/models"

REPORT_DIR = BASE_DIR / "reports/machine_learning"


class MachineLearningTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.nc = pd.read_csv(
            DATA_DIR / "nc_prediction_dataset.csv"
        )

        cls.capa = pd.read_csv(
            DATA_DIR / "capa_prediction_dataset.csv"
        )

        cls.anomaly = pd.read_csv(
            DATA_DIR / "anomaly_detection_dataset.csv"
        )

        cls.metrics = pd.read_csv(
            REPORT_DIR / "model_metrics.csv"
        )

        cls.nc_predictions = pd.read_csv(
            REPORT_DIR / "nc_predictions.csv"
        )

        cls.capa_predictions = pd.read_csv(
            REPORT_DIR / "capa_predictions.csv"
        )

        cls.anomaly_results = pd.read_csv(
            REPORT_DIR / "anomaly_results.csv"
        )

    def test_01_nc_dataset_size(self):

        self.assertEqual(len(self.nc), 8600)

    def test_02_anomaly_dataset_size(self):

        self.assertEqual(len(self.anomaly), 9300)

    def test_03_capa_dataset(self):

        self.assertGreater(len(self.capa), 0)

        self.assertLessEqual(len(self.capa), 169)

    def test_04_binary_targets(self):

        self.assertEqual(
            set(self.nc["target_next_oos"]),
            {0, 1}
        )

        self.assertEqual(
            set(self.capa["target_delay"]),
            {0, 1}
        )

    def test_05_future_prediction_target(self):

        dates = pd.to_datetime(
            self.nc["measurement_date"]
        )

        targets = pd.to_datetime(
            self.nc["target_date"]
        )

        self.assertTrue(
            targets.gt(dates).all()
        )

    def test_06_trained_models(self):

        files = list(MODEL_DIR.glob("*.joblib"))

        self.assertEqual(len(files), 7)

        for file in files:

            with self.subTest(model=file.name):

                model = joblib.load(file)

                self.assertTrue(
                    hasattr(model, "predict")
                )

    def test_07_model_comparison(self):

        self.assertEqual(len(self.metrics), 6)

        self.assertEqual(
            self.metrics["Task"].nunique(),
            2
        )

        self.assertEqual(
            self.metrics["Model"].nunique(),
            3
        )

    def test_08_metric_ranges(self):

        columns = [
            "Accuracy",
            "Balanced_Accuracy",
            "Precision",
            "Recall",
            "F1",
            "ROC_AUC",
            "PR_AUC",
            "Brier_Score"
        ]

        for column in columns:

            values = self.metrics[column].dropna()

            self.assertTrue(
                values.between(0, 1).all()
            )

    def test_09_confusion_matrices(self):

        total = self.metrics[
            ["TN", "FP", "FN", "TP"]
        ].sum(axis=1)

        self.assertTrue(
            total.eq(
                self.metrics["Test_Records"]
            ).all()
        )

    def test_10_prediction_scores(self):

        for dataframe in [
            self.nc_predictions,
            self.capa_predictions
        ]:

            self.assertTrue(
                dataframe["Estimated_Risk"]
                .between(0, 1).all()
            )

            self.assertTrue(
                dataframe["Prediction"]
                .isin([0, 1]).all()
            )

    def test_11_temporal_holdout(self):

        tasks = [

            (
                "NC_Prediction",
                self.nc_predictions,
                "measurement_date"
            ),

            (
                "CAPA_Delay",
                self.capa_predictions,
                "opened_date"
            )

        ]

        for task, dataframe, column in tasks:

            cutoff = pd.Timestamp(
                self.metrics.loc[
                    self.metrics["Task"].eq(task),
                    "Temporal_Cutoff"
                ].iloc[0]
            )

            dates = pd.to_datetime(
                dataframe[column]
            )

            self.assertTrue(
                dates.ge(cutoff).all()
            )

    def test_12_training_label_availability(self):

        tasks = [

            (
                "NC_Prediction",
                self.nc,
                "measurement_date",
                "target_date"
            ),

            (
                "CAPA_Delay",
                self.capa,
                "opened_date",
                "label_available_date"
            )

        ]

        for task, df, date_field, label_field in tasks:

            row = self.metrics.loc[
                self.metrics["Task"].eq(task)
            ].iloc[0]

            cutoff = pd.Timestamp(
                row["Temporal_Cutoff"]
            )

            train = df.loc[
                pd.to_datetime(df[date_field]).lt(cutoff)
                & pd.to_datetime(df[label_field]).lt(cutoff)
            ]

            self.assertEqual(
                len(train),
                row["Train_Records"]
            )

    def test_13_anomaly_scores(self):

        self.assertTrue(
            np.isfinite(
                self.anomaly_results["Anomaly_Score"]
            ).all()
        )

        self.assertTrue(
            self.anomaly_results["Is_Anomaly"]
            .isin([0, 1]).all()
        )

    def test_14_anomaly_summary(self):

        summary = pd.read_csv(
            REPORT_DIR / "anomaly_summary.csv"
        ).iloc[0]

        self.assertEqual(
            len(self.anomaly_results),
            summary["Test_Records"]
        )

        self.assertEqual(
            self.anomaly_results["Is_Anomaly"].sum(),
            summary["Detected_Anomalies"]
        )

        overlap = (
            self.anomaly_results["Is_Anomaly"].eq(1)
            & self.anomaly_results["current_oos"].eq(1)
        ).sum()

        self.assertEqual(
            overlap,
            summary["Anomaly_OOS_Overlap"]
        )

    def test_15_metadata(self):

        with open(
            REPORT_DIR / "ml_metadata.json",
            encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        self.assertEqual(
            metadata["total_models"], 7
        )

        self.assertEqual(
            metadata["dataset_type"], "Synthetic"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
