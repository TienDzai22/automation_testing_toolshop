"""Security and correctness checks for the aggregate publication boundary."""

import html
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from publish_test_summary import main, result_counts


class SummaryTests(unittest.TestCase):
    def test_only_outcome_counts_leave_a_report_with_sensitive_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "raw.html"
            output = root / "safe" / "summary.html"
            marker = "SENSITIVE_TEST_MARKER_12345"
            data = {"tests": {marker: [{"result": "Failed", "log": marker}, {"result": "Rerun"}, {"result": "Passed"}]}}
            source.write_text('<div id="data-container" data-jsonblob="' + html.escape(json.dumps(data), quote=True) + '"></div>', encoding="utf-8")
            with patch("sys.argv", ["summary", "--output", str(output), str(source)]):
                main()
            result = output.read_text(encoding="utf-8")
            self.assertNotIn(marker, result)
            self.assertEqual(result_counts(source), {"Failed": 1, "Rerun": 1, "Passed": 1})
            self.assertIn("<th>Rerun</th><td>1</td>", result)

    def test_invalid_or_unknown_outcome_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "report.html"
            source.write_text('<div id="data-container" data-jsonblob="' + html.escape(json.dumps({"tests": {"x": [{"result": "unexpected"}]}}), quote=True) + '"></div>', encoding="utf-8")
            with self.assertRaises(ValueError):
                result_counts(source)

    def test_missing_report_produces_fixed_setup_failure_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "summary.html"
            with patch("sys.argv", ["summary", "--output", str(output), str(root / "missing.html")]):
                main()
            self.assertIn("No pytest report was available", output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
