
# ==========================================
# QDIS - Dashboard Automated Testing
# ==========================================

import sys
import unittest
from pathlib import Path

import pandas as pd
import numpy as np


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR / "dashboard"))

from core.data_loader import load_all_dashboard_data

from core.filters import create_filter_context

from core.metrics import calculate_executive_metrics

from core.statistical_charts import (
    prepare_kpi_measurements,
    create_imr_chart,
    create_distribution_chart,
    create_qq_chart,
    create_capability_chart
)

from views.advanced_quality import ADVANCED_PAGES

from views.reports import create_report_zip

from core.config import ADVANCED_QUALITY_DIR


class DashboardTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.data = load_all_dashboard_data()

        cls.database = cls.data["database"]

        cls.advanced = cls.data["advanced_quality"]

        cls.global_filters = {
            "company_id": None,
            "department_id": None,
            "process_id": None
        }

        cls.context = create_filter_context(
            cls.data,
            cls.global_filters
        )

        cls.metrics = calculate_executive_metrics(
            cls.data,
            cls.context
        )

    # ======================================
    # Data Loading Tests
    # ======================================

    def test_01_database_tables(self):

        self.assertEqual(len(self.database), 8)

    def test_02_database_records(self):

        total = sum(
            len(df)
            for df in self.database.values()
        )

        self.assertEqual(total, 10636)

    def test_03_advanced_tables(self):

        self.assertEqual(len(self.advanced), 42)

    def test_04_advanced_rows(self):

        self.assertEqual(
            sum(len(df) for df in self.advanced.values()),
            883
        )

    def test_05_statistical_results(self):

        self.assertEqual(
            len(self.data["statistical"]),
            100
        )

    def test_06_data_quality_tables(self):

        self.assertEqual(
            len(self.data["data_quality"]),
            9
        )

    # ======================================
    # Global Filter Tests
    # ======================================

    def test_07_global_scope(self):

        db = self.context["database"]

        self.assertEqual(len(db["companies"]), 5)
        self.assertEqual(len(db["departments"]), 25)
        self.assertEqual(len(db["processes"]), 50)
        self.assertEqual(len(db["kpis"]), 100)
        self.assertEqual(len(db["measurements"]), 10000)

    def test_08_company_filters(self):

        for company_id in self.database[
            "companies"
        ]["company_id"]:

            with self.subTest(company=company_id):

                context = create_filter_context(
                    self.data,
                    {
                        "company_id": company_id,
                        "department_id": None,
                        "process_id": None
                    }
                )

                db = context["database"]

                self.assertEqual(len(db["companies"]), 1)
                self.assertEqual(len(db["departments"]), 5)
                self.assertEqual(len(db["processes"]), 10)
                self.assertEqual(len(db["kpis"]), 20)
                self.assertEqual(
                    len(db["measurements"]), 2000
                )

    def test_09_department_filters(self):

        for _, row in self.database[
            "departments"
        ].iterrows():

            with self.subTest(
                department=row["department_id"]
            ):

                context = create_filter_context(
                    self.data,
                    {
                        "company_id": row["company_id"],
                        "department_id": row["department_id"],
                        "process_id": None
                    }
                )

                db = context["database"]

                self.assertEqual(len(db["departments"]), 1)
                self.assertEqual(len(db["processes"]), 2)
                self.assertEqual(len(db["kpis"]), 4)
                self.assertEqual(
                    len(db["measurements"]), 400
                )

    def test_10_process_filters(self):

        for process_id in self.database[
            "processes"
        ]["process_id"]:

            with self.subTest(process=process_id):

                context = create_filter_context(
                    self.data,
                    {
                        "company_id": None,
                        "department_id": None,
                        "process_id": process_id
                    }
                )

                db = context["database"]

                self.assertEqual(len(db["companies"]), 1)
                self.assertEqual(len(db["departments"]), 1)
                self.assertEqual(len(db["processes"]), 1)
                self.assertEqual(len(db["kpis"]), 2)
                self.assertEqual(
                    len(db["measurements"]), 200
                )

    def test_11_filtered_referential_integrity(self):

        for process_id in self.database[
            "processes"
        ]["process_id"]:

            with self.subTest(process=process_id):

                context = create_filter_context(
                    self.data,
                    {
                        "company_id": None,
                        "department_id": None,
                        "process_id": process_id
                    }
                )

                db = context["database"]

                self.assertTrue(
                    db["measurements"]["kpi_id"].isin(
                        db["kpis"]["kpi_id"]
                    ).all()
                )

                self.assertTrue(
                    db["capa"]["nc_id"].isin(
                        db["non_conformities"]["nc_id"]
                    ).all()
                )

                self.assertTrue(
                    db["risks"]["process_id"].isin(
                        db["processes"]["process_id"]
                    ).all()
                )

    # ======================================
    # Executive KPI Tests
    # ======================================

    def test_12_conformity(self):

        self.assertAlmostEqual(
            self.metrics["conformity"],
            98.13,
            places=2
        )

    def test_13_statistical_stability(self):

        self.assertAlmostEqual(
            self.metrics["stability"],
            3.00,
            places=2
        )

    def test_14_non_conformities(self):

        self.assertEqual(
            self.metrics["nc_total"], 187
        )

        self.assertEqual(
            self.metrics["nc_closed"], 94
        )

        self.assertEqual(
            self.metrics["nc_pending"], 93
        )

    def test_15_capa_performance(self):

        self.assertEqual(
            self.metrics["capa_total"], 169
        )

        self.assertEqual(
            self.metrics["capa_closed"], 106
        )

        self.assertEqual(
            self.metrics["capa_overdue"], 63
        )

        self.assertAlmostEqual(
            self.metrics["capa_on_time_rate"],
            100 * 45 / 106,
            places=6
        )

    def test_16_copq(self):

        self.assertAlmostEqual(
            self.metrics["copq"],
            150681.00,
            places=2
        )

    def test_17_fmea(self):

        self.assertEqual(
            self.metrics["risks_total"], 100
        )

        self.assertEqual(
            self.metrics["risks_investigation"], 45
        )

    def test_18_integrated_quality_score(self):

        self.assertAlmostEqual(
            self.metrics["iqs"],
            53.79,
            places=2
        )

    def test_19_process_priority(self):

        self.assertEqual(
            self.metrics["critical_review"],
            28
        )

    def test_20_decision_support(self):

        self.assertEqual(
            self.metrics["recommendations"],
            190
        )

        self.assertEqual(
            self.metrics["action_packages"],
            160
        )

        self.assertEqual(
            self.metrics["critical_recommendations"],
            45
        )

        self.assertEqual(
            self.metrics["critical_action_packages"],
            43
        )

    def test_21_process_iqs_unavailable(self):

        context = create_filter_context(
            self.data,
            {
                "company_id": None,
                "department_id": None,
                "process_id": 1
            }
        )

        metrics = calculate_executive_metrics(
            self.data,
            context
        )

        self.assertTrue(pd.isna(metrics["iqs"]))

    # ======================================
    # Statistical Chart Tests
    # ======================================

    def test_22_kpi_measurements(self):

        measurements = prepare_kpi_measurements(
            self.database, 2
        )

        self.assertEqual(len(measurements), 100)

        self.assertEqual(
            measurements["Moving_Range"].notna().sum(),
            99
        )

    def test_23_statistical_charts(self):

        measurements = prepare_kpi_measurements(
            self.database, 2
        )

        result = self.data["statistical"].loc[
            self.data["statistical"]["KPI_ID"].eq(2)
        ].iloc[0]

        charts = [
            create_imr_chart(measurements, result),
            create_distribution_chart(measurements, result),
            create_qq_chart(measurements),
            create_capability_chart(result)
        ]

        for chart in charts:

            self.assertGreater(len(chart.data), 0)

            self.assertTrue(chart.to_json())

    def test_24_measurement_consistency(self):

        actual = self.database[
            "measurements"
        ].groupby("kpi_id").size()

        results = self.data[
            "statistical"
        ].set_index("KPI_ID")

        self.assertEqual(
            set(actual.index),
            set(results.index)
        )

        expected = results["Measurements"].reindex(
            actual.index
        )

        self.assertTrue(
            np.array_equal(
                actual.to_numpy(),
                expected.to_numpy()
            )
        )

    # ======================================
    # Application and Export Tests
    # ======================================

    def test_25_advanced_page_router(self):

        self.assertEqual(len(ADVANCED_PAGES), 6)

        for renderer in ADVANCED_PAGES.values():

            self.assertTrue(callable(renderer))

    def test_26_advanced_report_exists(self):

        report = (
            ADVANCED_QUALITY_DIR
            / "advanced_quality_management_report.html"
        )

        self.assertTrue(report.is_file())

    def test_27_report_archive(self):

        import io
        import zipfile

        content = create_report_zip(
            ADVANCED_QUALITY_DIR
        )

        self.assertGreater(len(content), 0)

        with zipfile.ZipFile(
            io.BytesIO(content)
        ) as archive:

            self.assertIsNone(archive.testzip())

            self.assertIn(
                "advanced_quality_management_report.html",
                archive.namelist()
            )

    def test_28_unique_analytical_ids(self):

        for name, column in [

            (
                "process_priority_ranking",
                "process_id"
            ),

            (
                "dss_recommendations",
                "Recommendation_ID"
            ),

            (
                "integrated_action_plan",
                "Action_ID"
            )

        ]:

            with self.subTest(table=name):

                self.assertFalse(
                    self.advanced[name][column]
                    .duplicated().any()
                )

    # ======================================
    # Streamlit Page Smoke Tests
    # ======================================

    def test_29_dashboard_pages(self):

        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(
            str(BASE_DIR / "dashboard" / "app.py"),
            default_timeout=120
        )

        app.run()

        self.assertFalse(
            app.exception,
            str(app.exception)
        )

        pages = [
            "Executive Overview",
            "Data Quality",
            "Statistical Quality",
            "Non-Conformities",
            "CAPA Management",
            "FMEA & Risks",
            "Economic Performance",
            "Integrated Quality Score",
            "Process Prioritization",
            "Decision Support",
            "Reports & Export",
            "Machine Learning",
            "Data Import"
        ]

        for page in pages:

            with self.subTest(page=page):

                app.sidebar.radio[0].set_value(page)
                app.run(timeout=120)

                self.assertFalse(
                    app.exception,
                    str(app.exception)
                )


if __name__ == "__main__":

    unittest.main(verbosity=2)
