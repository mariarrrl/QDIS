
import sys
import io
import unittest
import tempfile
import hashlib

from pathlib import Path
from unittest.mock import patch

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(BASE_DIR / "data_import")
)

import import_engine as engine


class DataImportTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        self.database_path = (
            Path(self.temp.name) / "test_external.db"
        )

        patcher = patch.object(
            engine,
            "EXTERNAL_DB",
            self.database_path
        )

        patcher.start()

        self.addCleanup(patcher.stop)

        self.template = engine.create_sample_template()

    def validate(self, df):

        mapping = engine.suggest_column_mapping(df)

        mapped = engine.apply_column_mapping(
            df, mapping
        )

        return engine.validate_measurements(mapped)

    def test_01_csv_loading(self):

        content = self.template.to_csv(
            index=False
        ).encode("utf-8-sig")

        df = engine.read_input_file(
            content, "test.csv"
        )

        self.assertEqual(len(df), 5)

    def test_02_excel_loading(self):

        buffer = io.BytesIO()

        self.template.to_excel(
            buffer,
            index=False,
            engine="openpyxl"
        )

        df = engine.read_input_file(
            buffer.getvalue(),
            "test.xlsx"
        )

        self.assertEqual(len(df), 5)

    def test_03_automatic_mapping(self):

        mapping = engine.suggest_column_mapping(
            self.template
        )

        for column in engine.REQUIRED_COLUMNS:

            self.assertEqual(mapping[column], column)

    def test_04_multilingual_mapping(self):

        df = self.template.rename(columns={

            "company_name": "Empresa",
            "department_name": "Departamento",
            "process_name": "Proceso",
            "kpi_name": "Indicador",
            "measurement_date": "Fecha",
            "measured_value": "Valor"

        })

        mapping = engine.suggest_column_mapping(df)

        self.assertEqual(
            mapping["company_name"], "Empresa"
        )

        self.assertEqual(
            mapping["measured_value"], "Valor"
        )

    def test_05_valid_records(self):

        valid, rejected, errors, summary = (
            self.validate(self.template)
        )

        self.assertEqual(len(valid), 5)
        self.assertEqual(len(rejected), 0)
        self.assertEqual(len(errors), 0)

    def test_06_oos_records_are_valid(self):

        valid, _, _, summary = self.validate(
            self.template
        )

        self.assertEqual(len(valid), 5)

        self.assertEqual(
            summary["Out_of_Specification"], 1
        )

    def test_07_missing_required_value(self):

        df = self.template.copy()

        df.loc[0, "company_name"] = None

        valid, rejected, errors, _ = (
            self.validate(df)
        )

        self.assertEqual(len(valid), 4)
        self.assertEqual(len(rejected), 1)

    def test_08_invalid_numeric_value(self):

        df = self.template.copy()

        df["measured_value"] = (
            df["measured_value"].astype(object)
        )

        df.loc[0, "measured_value"] = "Invalid"

        valid, rejected, errors, _ = (
            self.validate(df)
        )

        self.assertEqual(len(rejected), 1)

    def test_09_invalid_date(self):

        df = self.template.copy()

        df.loc[0, "measurement_date"] = "Invalid date"

        valid, rejected, errors, _ = (
            self.validate(df)
        )

        self.assertEqual(len(rejected), 1)

    def test_10_invalid_specification_limits(self):

        df = self.template.copy()

        df.loc[0, "lower_spec_limit"] = 110

        valid, rejected, errors, _ = (
            self.validate(df)
        )

        self.assertEqual(len(rejected), 1)

    def test_11_duplicate_records(self):

        df = pd.concat(
            [self.template, self.template.iloc[[0]]],
            ignore_index=True
        )

        valid, rejected, errors, summary = (
            self.validate(df)
        )

        self.assertEqual(len(rejected), 2)

        self.assertEqual(
            summary["Duplicate_Records"], 2
        )

    def test_12_database_import(self):

        valid, _, _, _ = self.validate(
            self.template
        )

        result = engine.import_valid_records(
            valid, "test.csv"
        )

        self.assertEqual(result["Inserted"], 5)

        measurements, history = (
            engine.load_external_database()
        )

        self.assertEqual(len(measurements), 5)

        self.assertEqual(len(history), 1)

    def test_13_repeated_import(self):

        valid, _, _, _ = self.validate(
            self.template
        )

        engine.import_valid_records(
            valid, "test.csv"
        )

        result = engine.import_valid_records(
            valid, "test.csv"
        )

        self.assertEqual(result["Inserted"], 0)

        self.assertEqual(result["Skipped"], 5)

    def test_14_existing_business_keys(self):

        valid, _, _, _ = self.validate(
            self.template
        )

        engine.import_valid_records(
            valid, "original.csv"
        )

        modified = valid.copy()

        modified.loc[
            modified.index[0],
            "measured_value"
        ] = 95.0

        result = engine.import_valid_records(
            modified, "modified.csv"
        )

        self.assertEqual(result["Inserted"], 0)

        self.assertEqual(result["Skipped"], 5)

    def test_15_original_database_protection(self):

        original = BASE_DIR / "database/qdis.db"

        before = hashlib.sha256(
            original.read_bytes()
        ).hexdigest()

        valid, _, _, _ = self.validate(
            self.template
        )

        engine.import_valid_records(
            valid, "test.csv"
        )

        after = hashlib.sha256(
            original.read_bytes()
        ).hexdigest()

        self.assertEqual(before, after)


if __name__ == "__main__":

    unittest.main(verbosity=2)
