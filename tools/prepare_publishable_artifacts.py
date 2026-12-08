"""Create a small, reviewable publication boundary for CI test artifacts.

Raw pytest-html output and Playwright evidence are never uploaded directly.
The HTML projection keeps each test id, outcome, and duration, while discarding
logs, extras, environment metadata, and all embedded attachments. Regression
failure evidence uses separately masked screenshots and an action-only trace.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import shutil
import struct
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit
import pytest_html
from pytest_html.util import _read_template, _process_css
from slugify import slugify


OUTCOMES = {"Passed", "Failed", "Error", "Skipped", "XFailed", "XPassed", "Rerun"}
SENSITIVE_KEYS = {
    "authorization", "cookie", "set-cookie", "password", "token", "access_token",
    "refresh_token", "storage", "storage_state", "sessionstorage", "localstorage",
    "x-api-key", "proxy-authorization",
}
SENSITIVE_HEADER_NAMES = {"authorization", "cookie", "set-cookie", "x-api-key", "proxy-authorization"}
PNG_CHUNKS = {b"IHDR", b"PLTE", b"IDAT", b"IEND"}
TRACE_BROWSERS = {"chromium", "firefox", "webkit"}
TRACE_ACTIONS = {
    "APIRequestContext": {"fetch", "dispose"},
    "BrowserContext": {"addInitScript", "newPage", "storageState", "close"},
    "Frame": {
        "check", "click", "count", "evaluateExpression", "expect", "fill", "focus",
        "getAttribute", "goto", "innerText", "inputValue", "isVisible", "locator",
        "press", "selectOption", "setChecked", "setInputFiles", "textContent", "waitForSelector",
    },
    "Page": {"close", "screenshot", "title", "waitForEvent"},
}


@dataclass
class HtmlContainer:
    start_tag: str
    payload: str


class ContainerParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.container: HtmlContainer | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag != "div" or attributes.get("id") != "data-container":
            return
        if self.container is not None or not attributes.get("data-jsonblob"):
            raise ValueError("invalid pytest-html data container")
        self.container = HtmlContainer(self.get_starttag_text(), attributes["data-jsonblob"])


def _reviewed_test_ids() -> set[str]:
    inventory = Path(__file__).resolve().parents[1] / "docs" / "TEST_CASES.md"
    known = set(re.findall(r"`(tests/[^`]+)`", inventory.read_text(encoding="utf-8")))
    return known | {node.replace("chromium", browser) for node in known for browser in TRACE_BROWSERS}


def _safe_test_id(value: Any) -> str:
    if not isinstance(value, str) or len(value) > 500:
        raise ValueError("unexpected test id")
    known = _reviewed_test_ids() | {"tools/ci_failure_probe.py::test_ci_failure_probe[chromium]"}
    if value not in known and not any(value == node + "::" + phase for node in known for phase in ("setup", "teardown", "collect")):
        raise ValueError("test id is not in the reviewed test inventory")
    return value


def _safe_duration(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"(?:\d+ ms|\d{2,}:\d{2}:\d{2})", value):
        raise ValueError("unexpected test duration")
    return value


def _row(result: str, test_id: str, duration: str) -> list[str]:
    return [
        f'<td class="col-result">{html.escape(result)}</td>',
        f'<td class="col-testId">{html.escape(test_id)}</td>',
        f'<td class="col-duration">{html.escape(duration)}</td>',
        '<td class="col-links"></td>',
    ]


def sanitised_payload(payload: str) -> str:
    """Return a structural allow-list projection of pytest-html's JSON payload."""
    parsed = json.loads(payload)
    tests = parsed.get("tests") if isinstance(parsed, dict) else None
    if not isinstance(tests, dict):
        raise ValueError("pytest-html payload has no test results")

    clean_tests: dict[str, list[dict[str, Any]]] = {}
    for raw_test_id, attempts in tests.items():
        test_id = _safe_test_id(raw_test_id)
        if not isinstance(attempts, list) or not attempts:
            raise ValueError("invalid pytest-html test attempts")
        clean_attempts: list[dict[str, Any]] = []
        for attempt in attempts:
            if not isinstance(attempt, dict):
                raise ValueError("invalid pytest-html test attempt")
            result = attempt.get("result")
            if result not in OUTCOMES:
                raise ValueError("unknown pytest outcome")
            entry_id = _safe_test_id(attempt.get("testId"))
            if entry_id not in {test_id, test_id + "::setup", test_id + "::teardown", test_id + "::collect"}:
                raise ValueError("pytest-html test id mismatch")
            duration = _safe_duration(attempt.get("duration"))
            clean_attempts.append({
                "extras": [],
                "result": result,
                "testId": entry_id,
                "duration": duration,
                "resultsTableRow": _row(result, entry_id, duration),
                "log": "Result detail withheld by artifact publication policy.",
            })
        clean_tests[test_id] = clean_attempts

    return json.dumps({
        "environment": {"Artifact policy": "Sensitive runtime metadata removed"},
        "tests": clean_tests,
    }, ensure_ascii=False)


def sanitise_report(source: Path, destination: Path) -> None:
    document = source.read_text(encoding="utf-8")
    parser = ContainerParser()
    parser.feed(document)
    parser.close()
    if parser.container is None:
        raise ValueError("pytest-html report has no data container")
    payload = json.loads(sanitised_payload(parser.container.payload))
    payload.update({"renderCollapsed": ["passed"], "initialSort": "result", "title": "Test report"})
    counts = {name.lower(): {"label": name, "value": 0} for name in OUTCOMES}
    for attempts in payload["tests"].values():
        for attempt in attempts:
            counts[attempt["result"].lower()]["value"] += 1
    resources = Path(pytest_html.__file__).parent / "resources"
    template = _read_template([resources])
    rendered = template.render(title="Test report", date="", time="", version=pytest_html.__version__,
        styles=_process_css(resources / "style.css", []), self_contained=True,
        run_count=f"{sum(item['value'] for item in counts.values())} results", running_state="finished",
        outcomes=counts, test_data=json.dumps(payload),
        table_head=['<th class="sortable" data-column-type="result">Result</th>',
                    '<th class="sortable" data-column-type="testId">Test</th>',
                    '<th class="sortable" data-column-type="duration">Duration</th>', '<th>Links</th>'],
        additional_summary={"prefix": [], "summary": [], "postfix": []})
    destination.write_text(rendered, encoding="utf-8")


def _walk_json(value: Any) -> Iterable[tuple[str | None, Any]]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key), child
            yield from _walk_json(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_json(child)


def _validate_url(value: str) -> None:
    if value == "about:blank":
        return
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password or parsed.query:
        raise ValueError("trace contains a non-public request URL")


def _validate_trace_event(event: Any) -> None:
    if not isinstance(event, dict):
        raise ValueError("trace event is not an object")
    for key, value in _walk_json(event):
        if key is None:
            continue
        normalised = key.lower().replace("-", "_")
        if normalised in {item.replace("-", "_") for item in SENSITIVE_KEYS}:
            raise ValueError(f"trace has forbidden field: {key}")
        if key == "url" and isinstance(value, str):
            _validate_url(value)
        if key == "headers":
            _validate_headers(value)
        if key in {"postData", "postDataBuffer"} and value:
            raise ValueError("probe trace contains request body data")
    request = event.get("request")
    if isinstance(request, dict):
        method = request.get("method")
        if method not in {"GET", "HEAD"}:
            raise ValueError("probe trace contains a state-changing request")
        if isinstance(request.get("url"), str):
            _validate_url(request["url"])


def _validate_headers(value: Any) -> None:
    """Inspect the header data structure instead of searching arbitrary trace text."""
    if isinstance(value, dict):
        names = value.keys()
    elif isinstance(value, list):
        names = [item.get("name") for item in value if isinstance(item, dict)]
    else:
        raise ValueError("trace has malformed headers")
    for name in names:
        if not isinstance(name, str):
            raise ValueError("trace has malformed header name")
        if name.lower() in SENSITIVE_HEADER_NAMES:
            raise ValueError(f"trace has sensitive header: {name}")


def validate_probe_trace(source: Path) -> None:
    """Only accept the fixed, network-free, resource-free local probe trace."""
    with zipfile.ZipFile(source) as archive:
        names = archive.namelist()
        if set(names) != {"trace.trace", "trace.network", "trace.stacks"} or len(names) != 3:
            raise ValueError("unexpected Playwright trace archive structure")
        if archive.read("trace.network").strip():
            raise ValueError("probe must not perform network requests")
        allowed_keys = {"version", "type", "origin", "browserName", "playwrightVersion", "options", "viewport", "width", "height", "platform", "wallTime", "monotonicTime", "sdkLanguage", "testIdAttributeName", "callId", "startTime", "class", "method", "params", "time", "pageId", "endTime", "result", "page", "html", "waitUntil", "timeout", "message", "value", "binary"}
        allowed_values = {"context-options", "library", "chromium", "python", "data-testid", "before", "after", "event", "log", "BrowserContext", "newPage", "page", "<Page>", "Frame", "setContent", "<title>Artifact probe</title><h1>Controlled failure probe</h1>", "load", 'setting frame content, waiting until "load"', "title", "Artifact probe", "Page", "screenshot", "png", "taking page screenshot", "waiting for fonts to load...", "fonts loaded", "<Buffer>", "linux", "win32", "darwin"}
        methods = []
        for line in archive.read("trace.trace").decode("utf-8").splitlines():
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("invalid probe event")
            if event.get("type") == "before":
                methods.append(event.get("method"))
                if event.get("method") == "setContent" and event.get("params", {}).get("html") != "<title>Artifact probe</title><h1>Controlled failure probe</h1>":
                    raise ValueError("unexpected probe page")
            for key, value in _walk_json(event):
                if key not in allowed_keys:
                    raise ValueError("unknown probe trace field")
                if isinstance(value, str) and value not in allowed_values and not re.fullmatch(r"(?:[a-z]{4}@\d+|page@[0-9a-f]+|\d+\.\d+\.\d+)", value):
                    raise ValueError("unexpected probe trace value")
                if value is None or not isinstance(value, (str, int, float, bool, list, dict)):
                    raise ValueError("unexpected probe trace value type")
        if methods != ["newPage", "setContent", "title", "screenshot"]:
            raise ValueError("unexpected probe action sequence")
        stacks = json.loads(archive.read("trace.stacks"))
        if not isinstance(stacks, dict) or set(stacks) != {"files", "stacks"}:
            raise ValueError("unexpected stack structure")


def validate_probe_png(source: Path) -> None:
    """Accept only a plain PNG with no textual or ancillary metadata chunks."""
    raw = source.read_bytes()
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("probe screenshot is not a PNG")
    offset = 8
    seen_iend = False
    while offset < len(raw):
        if offset + 12 > len(raw):
            raise ValueError("truncated PNG")
        length = struct.unpack(">I", raw[offset:offset + 4])[0]
        chunk = raw[offset + 4:offset + 8]
        offset += 12 + length
        if offset > len(raw) or chunk not in PNG_CHUNKS:
            raise ValueError("probe screenshot has disallowed metadata")
        seen_iend = seen_iend or chunk == b"IEND"
    if not seen_iend:
        raise ValueError("PNG is missing IEND")


def add_probe_evidence(evidence_root: Path, destination: Path) -> None:
    candidates = list(evidence_root.rglob("trace.zip"))
    screenshots = list(evidence_root.rglob("test-failed-1.png"))
    if len(candidates) != 1 or len(screenshots) != 1:
        raise ValueError("expected exactly one controlled failure-probe trace and screenshot")
    validate_probe_trace(candidates[0])
    validate_probe_png(screenshots[0])
    # Stacks contain absolute local paths. The viewer can render without them.
    with zipfile.ZipFile(candidates[0]) as original, zipfile.ZipFile(destination / "failure-probe-trace.zip", "w", zipfile.ZIP_DEFLATED) as clean:
        for name in ("trace.trace", "trace.network"):
            clean.writestr(name, original.read(name))
    shutil.copy2(screenshots[0], destination / "failure-probe-screenshot.png")


def _trace_time(value: Any) -> int | float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("invalid Playwright trace time")
    return value


def _project_trace(events: Iterable[str]) -> list[dict[str, Any]]:
    """Keep the Playwright action timeline without carrying arbitrary strings or payloads."""
    projected: list[dict[str, Any]] = []
    calls: dict[str, str] = {}
    for line in events:
        event = json.loads(line)
        if event["type"] == "context-options":
            browser = event.get("browserName")
            projected.append({
                "type": "context-options", "version": int(event["version"]),
                "origin": "library", "browserName": browser if browser in TRACE_BROWSERS else "",
                "sdkLanguage": "python", "options": {},
                "wallTime": _trace_time(event["wallTime"]),
                "monotonicTime": _trace_time(event["monotonicTime"]),
            })
        elif event["type"] == "before":
            action_class = event.get("class")
            method = event.get("method")
            if method not in TRACE_ACTIONS.get(action_class, ()):
                continue
            call_id = f"call@{len(calls) + 1}"
            calls[event["callId"]] = call_id
            projected.append({
                "type": "before", "callId": call_id, "startTime": _trace_time(event["startTime"]),
                "class": action_class, "method": method, "params": {},
            })
        elif event["type"] == "after" and event.get("callId") in calls:
            action = {"type": "after", "callId": calls[event["callId"]], "endTime": _trace_time(event["endTime"])}
            if event.get("error"):
                action["error"] = {"name": "Error", "message": "Action failed. Details removed."}
            projected.append(action)
    return projected if projected and projected[0]["type"] == "context-options" and calls else []


def sanitise_regression_trace(source: Path, destination: Path) -> bool:
    """Write a Trace Viewer archive with timings and reviewed action names only."""
    with zipfile.ZipFile(source) as archive:
        with archive.open("trace.trace") as stream:
            events = _project_trace(line.decode("utf-8") for line in stream)
    if not events:
        return False
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as clean:
        clean.writestr("trace.trace", "".join(json.dumps(event) + "\n" for event in events))
        clean.writestr("trace.network", "")
    return True


def add_regression_evidence(evidence_root: Path, destination: Path) -> None:
    if not evidence_root.is_dir():
        return
    case_names = {slugify(node) for node in _reviewed_test_ids()}
    for case in sorted(evidence_root.iterdir()):
        base_name = re.sub(r"-retry[1-9][0-9]*$", "", case.name)
        if case.is_symlink() or not case.is_dir() or base_name not in case_names:
            continue
        target = destination / "failures" / case.name
        sources = sorted(source for source in case.iterdir() if source.is_file() and not source.is_symlink())
        for source in sources:
            try:
                if source.name == "masked-failure.png":
                    validate_probe_png(source)
                    target.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target / "screenshot.png")
                elif re.fullmatch(r"trace(?:-[1-9][0-9]*)?\.zip", source.name):
                    target.mkdir(parents=True, exist_ok=True)
                    sanitise_regression_trace(source, target / source.name)
            except (ValueError, KeyError, TypeError, zipfile.BadZipFile):
                print(f"Skipped unsupported evidence for {case.name}/{source.name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--probe-evidence-root", type=Path)
    parser.add_argument("--regression-evidence-root", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.probe_evidence_root:
        raw = ContainerParser()
        raw.feed(args.report.read_text(encoding="utf-8"))
        if raw.container is None:
            raise ValueError("missing probe report")
        entries = json.loads(raw.container.payload).get("tests", {})
        expected = entries.get("tools/ci_failure_probe.py::test_ci_failure_probe[chromium]")
        if len(entries) != 1 or not isinstance(expected, list) or len(expected) != 1 or expected[0].get("result") != "Failed" or "CI_ARTIFACT_PROBE_INTENTIONAL_FAILURE" not in expected[0].get("log", ""):
            raise ValueError("probe did not fail at the expected assertion")
    if args.report.is_file():
        sanitise_report(args.report, args.output / "report.html")
    else:
        (args.output / "report-unavailable.html").write_text(
            "<!doctype html><title>Report unavailable</title><p>pytest did not create a report.</p>", encoding="utf-8"
        )
    if args.probe_evidence_root:
        add_probe_evidence(args.probe_evidence_root, args.output)
    if args.regression_evidence_root:
        add_regression_evidence(args.regression_evidence_root, args.output)


if __name__ == "__main__":
    main()
