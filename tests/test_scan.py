import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import test_bench_setup as tbs  # noqa: E402


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        (self.root / "a").mkdir()
        (self.root / "a" / "unit.Full_Report.html").write_text("x")
        (self.root / "notes.txt").write_text("x")

    def tearDown(self):
        self.dir.cleanup()

    def test_complete_scan_has_no_errors(self):
        a = tbs.VectorCASTReportAnalyser(str(self.root))
        data = a.scan_directory_for_reports()
        self.assertEqual(len(data["full_reports"]), 1)
        self.assertEqual(a.scan_errors, [])

    def test_unreadable_directory_is_recorded(self):
        a = tbs.VectorCASTReportAnalyser(str(self.root))
        real_walk = os.walk

        def walk_with_error(top, onerror=None, **kw):
            if onerror:
                onerror(PermissionError(13, "Permission denied", str(self.root / "locked")))
            yield from real_walk(top, **kw)

        with mock.patch.object(tbs.os, "walk", walk_with_error):
            a.scan_directory_for_reports()
        self.assertEqual(len(a.scan_errors), 1)
        self.assertIn("locked", a.scan_errors[0])

    def test_stat_failure_is_recorded(self):
        a = tbs.VectorCASTReportAnalyser(str(self.root))
        with mock.patch.object(tbs.Path, "stat", side_effect=OSError("stat failed")):
            a.scan_directory_for_reports()
        self.assertTrue(any("stat failed" in e for e in a.scan_errors))

    def test_incomplete_scan_writes_no_excel(self):
        a = tbs.VectorCASTReportAnalyser(str(self.root))
        out = self.root / "out.xlsx"
        real_walk = os.walk

        def walk_with_error(top, onerror=None, **kw):
            if onerror:
                onerror(PermissionError(13, "Permission denied", str(self.root / "locked")))
            yield from real_walk(top, **kw)

        with mock.patch.object(tbs.os, "walk", walk_with_error):
            with self.assertRaises(RuntimeError):
                a.create_excel_report(str(out))
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
