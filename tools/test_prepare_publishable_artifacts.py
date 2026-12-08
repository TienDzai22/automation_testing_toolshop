"""Tests for the structural CI artifact publication boundary."""

import base64
import html
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from prepare_publishable_artifacts import add_regression_evidence, main, sanitised_payload, validate_probe_trace


class PublishableArtifactTests(unittest.TestCase):
    def _payload(self, marker: str) -> str:
        return json.dumps({
            "environment": {"TOKEN": marker},
            "tests": {"tests/api/test_auth_api.py::test_current_user_endpoint_rejects_missing_bearer_token": [{
                "result": "Failed", "testId": "tests/api/test_auth_api.py::test_current_user_endpoint_rejects_missing_bearer_token",
                "duration": "00:00:01", "log": marker, "extras": [{"content": marker}],
            }]},
        })

    def test_structural_projection_removes_sensitive_fields_but_keeps_result(self):
        marker = "SENSITIVE_TEST_MARKER_12345"
        rendered = sanitised_payload(self._payload(marker))
        self.assertNotIn(marker, rendered)
        result = next(iter(json.loads(rendered)["tests"].values()))[0]
        self.assertEqual((result["result"], result["duration"]), ("Failed", "00:00:01"))
        self.assertEqual(result["extras"], [])

    def test_rejects_unknown_outcomes(self):
        payload = json.loads(self._payload("marker"))
        next(iter(payload["tests"].values()))[0]["result"] = "Unknown"
        with self.assertRaises(ValueError):
            sanitised_payload(json.dumps(payload))

    def test_rejects_unreviewed_test_id_and_duration(self):
        payload = json.loads(self._payload("CANARY"))
        entry = next(iter(payload["tests"].values()))[0]
        entry["duration"] = "CANARY_SECRET"
        with self.assertRaises(ValueError):
            sanitised_payload(json.dumps(payload))
        entry["duration"] = "1 ms"
        payload["tests"] = {"tests/CANARY_SECRET.py::test_leak": [entry]}
        with self.assertRaises(ValueError):
            sanitised_payload(json.dumps(payload))

    def test_rewrites_a_self_contained_pytest_html_report(self):
        marker = "SENSITIVE_TEST_MARKER_12345"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "raw.html"
            output = root / "publishable"
            source.write_text(
                '<html data-canary="' + marker + '"><script>' + marker + '</script><!-- ' + marker + ' --><div id="data-container" data-jsonblob="' + html.escape(self._payload(marker), quote=True) + '"></div></html>',
                encoding="utf-8",
            )
            with patch("sys.argv", ["publish", "--report", str(source), "--output", str(output)]):
                main()
            published = (output / "report.html").read_text(encoding="utf-8")
            self.assertNotIn(marker, published)
            self.assertIn("test_current_user_endpoint_rejects_missing_bearer_token", published)

    def test_trace_validation_allows_static_probe_events(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "trace.zip"
            with zipfile.ZipFile(archive, "w") as output:
                events = [{"type": "before", "method": name, "params": ({"html": "<title>Artifact probe</title><h1>Controlled failure probe</h1>"} if name == "setContent" else {})} for name in ("newPage", "setContent", "title", "screenshot")]
                output.writestr("trace.trace", "\n".join(map(json.dumps, events)))
                output.writestr("trace.network", "")
                output.writestr("trace.stacks", '{"files": [], "stacks": []}')
            validate_probe_trace(archive)

    def test_regression_publication_keeps_masked_png_and_actions_only(self):
        marker = "CANARY_REGRESSION_CREDENTIAL"
        case_name = "tests-ui-test-auth-py-test-login-invalid-input-shows-client-validation-chromium-missing-email-retry1"
        screenshot = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jPioAAAAASUVORK5CYII="
        )
        with tempfile.TemporaryDirectory() as directory:
            evidence = Path(directory) / "raw"
            case = evidence / case_name
            case.mkdir(parents=True)
            (case / "masked-failure.png").write_bytes(screenshot)
            (case / "test-failed-1.png").write_text(marker)
            unreviewed = evidence / "unreviewed-test"
            unreviewed.mkdir()
            (unreviewed / "masked-failure.png").write_bytes(screenshot)
            with zipfile.ZipFile(case / "trace.zip", "w") as archive:
                entries = [
                    {"type": "context-options", "version": 8, "browserName": "chromium",
                     "wallTime": 1, "monotonicTime": 2, "options": {"storageState": marker}},
                    {"type": "before", "callId": marker, "startTime": 3, "class": "Frame",
                     "method": "fill", "params": {"value": marker}},
                    {"type": "after", "callId": marker, "endTime": 4, "error": {"message": marker}},
                    {"type": "frame-snapshot", "snapshot": {"html": marker}},
                ]
                archive.writestr("trace.trace", "\n".join(map(json.dumps, entries)))
                archive.writestr("trace.network", marker)
                archive.writestr("trace.stacks", marker)
                archive.writestr("resources/screenshot.png", marker)

            published = Path(directory) / "published"
            add_regression_evidence(evidence, published)

            failures = published / "failures"
            self.assertEqual([item.name for item in failures.iterdir()], [case_name])
            output = failures / case_name
            self.assertEqual({item.name for item in output.iterdir()}, {"trace.zip", "screenshot.png"})
            self.assertEqual((output / "screenshot.png").read_bytes(), screenshot)
            with zipfile.ZipFile(output / "trace.zip") as archive:
                self.assertEqual(set(archive.namelist()), {"trace.trace", "trace.network"})
                self.assertEqual(archive.read("trace.network"), b"")
                trace = archive.read("trace.trace").decode()
            self.assertNotIn(marker, trace)
            context, before, after = map(json.loads, trace.splitlines())
            self.assertEqual(context["browserName"], "chromium")
            self.assertEqual((before["method"], before["params"]), ("fill", {}))
            self.assertEqual(before["callId"], after["callId"])
            self.assertEqual(after["error"]["message"], "Action failed. Details removed.")

    def test_trace_validation_rejects_sensitive_header(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "trace.zip"
            with zipfile.ZipFile(archive, "w") as output:
                output.writestr("trace.network", json.dumps({
                    "request": {
                        "method": "GET", "url": "https://example.test/",
                        "headers": [{"name": "authorization", "value": "not-shared"}],
                    },
                }) + "\n")
            with self.assertRaises(ValueError):
                validate_probe_trace(archive)

    def test_trace_rejects_snapshot_or_unexpected_trace_content(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "trace.zip"
            for event in ({"type": "frame-snapshot", "snapshot": {"html": "CANARY_SECRET"}}, {"type": "log", "message": "CANARY_SECRET"}):
                with zipfile.ZipFile(archive, "w") as output:
                    output.writestr("trace.trace", json.dumps(event))
                    output.writestr("trace.network", "")
                    output.writestr("trace.stacks", '{"files": [], "stacks": []}')
                with self.assertRaises(ValueError):
                    validate_probe_trace(archive)

    def test_trace_rejects_unknown_resource_and_network_body(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "trace.zip"
            for extra in ("src/source.py", "resources/body.json", "screencast/image.jpeg"):
                with zipfile.ZipFile(archive, "w") as output:
                    output.writestr("trace.trace", "")
                    output.writestr("trace.network", "")
                    output.writestr("trace.stacks", '{"files": [], "stacks": []}')
                    output.writestr(extra, "CANARY_SECRET")
                with self.assertRaises(ValueError):
                    validate_probe_trace(archive)
            with zipfile.ZipFile(archive, "w") as output:
                output.writestr("trace.trace", "")
                output.writestr("trace.network", '{"request":{"method":"GET"},"response":{"body":"CANARY_SECRET"}}')
                output.writestr("trace.stacks", '{"files": [], "stacks": []}')
            with self.assertRaises(ValueError):
                validate_probe_trace(archive)


if __name__ == "__main__":
    unittest.main()
