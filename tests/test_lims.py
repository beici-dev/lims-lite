"""lims-lite 的行为测试（通过 CLI 子进程，零依赖）。"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LIMS = Path(__file__).resolve().parents[1] / "lims"


def run(*args):
    return subprocess.run([sys.executable, str(LIMS), *args],
                          capture_output=True, text=True, timeout=60)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.db = str(self.tmp / "lab.db")
        r = run("init", self.db)
        self.assertEqual(r.returncode, 0, r.stderr)

    def tearDown(self):
        self._tmp.cleanup()


class SampleTest(Base):
    def test_register_and_duplicate(self):
        r = run("sample", self.db, "--id", "S-001", "--kind", "clay",
                "--lat", "25.1", "--lon", "102.7", "--region", "EXAMPLE")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("sample", self.db, "--id", "S-001")
        self.assertEqual(r.returncode, 1)
        self.assertIn("已存在", r.stderr)

    def test_bad_coordinates(self):
        r = run("sample", self.db, "--id", "S-002", "--lat", "25.1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("同时给出", r.stderr)
        r = run("sample", self.db, "--id", "S-003", "--lat", "95.0", "--lon", "10.0")
        self.assertEqual(r.returncode, 1)
        self.assertIn("超出范围", r.stderr)


class MeasureTest(Base):
    def test_negative_uncertainty_rejected(self):
        run("sample", self.db, "--id", "S-001")
        r = run("measure", self.db, "--sample", "S-001", "--analyte", "Li",
                "--value", "42", "--uncertainty", "-1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--uncertainty", r.stderr)


class ExportTest(Base):
    def test_location_private_by_default(self):
        run("sample", self.db, "--id", "S-001", "--kind", "clay",
            "--lat", "25.1", "--lon", "102.7")
        run("measure", self.db, "--sample", "S-001", "--analyte", "Li",
            "--value", "42", "--unit", "ppm")
        out = self.tmp / "m.csv"
        r = run("export", self.db, "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        header = out.read_text(encoding="utf-8").splitlines()[0]
        self.assertNotIn("lat", header)
        out2 = self.tmp / "m2.csv"
        run("export", self.db, "--out", str(out2), "--include-location")
        self.assertIn("lat", out2.read_text(encoding="utf-8").splitlines()[0])

    def test_measure_requires_existing_sample(self):
        r = run("measure", self.db, "--sample", "NOPE", "--analyte", "Li", "--value", "1")
        self.assertEqual(r.returncode, 1)


class QCTest(Base):
    def test_qc_counts_and_crm_stats(self):
        run("sample", self.db, "--id", "S-001")
        run("batch", self.db, "--instrument", "ICP-MS")
        for flag, val in (("crm", "10.0"), ("crm", "10.4"), ("duplicate", "9.9"), ("blank", "0.01")):
            r = run("measure", self.db, "--sample", "S-001", "--batch", "1",
                    "--analyte", "Li", "--value", val, "--qc", flag)
            self.assertEqual(r.returncode, 0, r.stderr)
        r = run("qc", self.db)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("crm", r.stdout)
        self.assertIn("10.2", r.stdout)  # CRM 均值

    def test_invalid_qc_flag(self):
        run("sample", self.db, "--id", "S-001")
        r = run("measure", self.db, "--sample", "S-001", "--analyte", "Li",
                "--value", "1", "--qc", "nope")
        self.assertEqual(r.returncode, 2)


class CustodyTest(Base):
    def test_event_is_shown(self):
        run("sample", self.db, "--id", "S-001")
        r = run("custody", self.db, "--sample", "S-001", "--action", "registered", "--actor", "lab")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("show", self.db, "--sample", "S-001")
        self.assertIn("registered", r.stdout)

    def test_unknown_sample(self):
        r = run("custody", self.db, "--sample", "NOPE", "--action", "x")
        self.assertEqual(r.returncode, 1)


class WorkflowTest(Base):
    def test_end_to_end(self):
        steps = [
            ("sample", self.db, "--id", "S-001", "--kind", "clay"),
            ("batch", self.db, "--instrument", "ICP-MS", "--standard", "NIST 610",
             "--operator", "test"),
            ("measure", self.db, "--sample", "S-001", "--batch", "1", "--analyte", "Li",
             "--value", "42.3", "--unit", "ppm", "--qc", "crm"),
            ("custody", self.db, "--sample", "S-001", "--action", "registered", "--actor", "test"),
        ]
        for args in steps:
            r = run(*args)
            self.assertEqual(r.returncode, 0, f"{args}: {r.stderr}")

        r = run("show", self.db, "--sample", "S-001")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("S-001", r.stdout)

        r = run("qc", self.db)
        self.assertEqual(r.returncode, 0, r.stderr)

        out = self.tmp / "measurements.csv"
        r = run("export", self.db, "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        text = out.read_text(encoding="utf-8")
        self.assertIn("Li", text)
        self.assertIn("42.3", text)


if __name__ == "__main__":
    unittest.main()
