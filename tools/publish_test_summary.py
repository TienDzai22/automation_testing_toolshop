"""Publish only aggregate pytest-html result counts; never copy raw evidence."""

from __future__ import annotations

import argparse
import html
import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


class ReportParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.payload: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "div" and attributes.get("id") == "data-container":
            if self.payload is not None or not attributes.get("data-jsonblob"):
                raise ValueError("Invalid report data container")
            self.payload = attributes["data-jsonblob"]


def result_counts(report: Path) -> Counter[str]:
    parser = ReportParser()
    parser.feed(report.read_text(encoding="utf-8"))
    if parser.payload is None:
        raise ValueError("Missing pytest-html data")
    data = json.loads(parser.payload)
    tests = data["tests"]
    if not isinstance(tests, dict):
        raise ValueError("Invalid test results")
    allowed = {"Passed", "Failed", "Error", "Skipped", "XFailed", "XPassed", "Rerun"}
    counts: Counter[str] = Counter()
    for entries in tests.values():
        if not isinstance(entries, list):
            raise ValueError("Invalid result entries")
        for entry in entries:
            result = entry["result"]
            if result not in allowed:
                raise ValueError("Unknown test outcome")
            counts[result] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    existing = [p for p in args.reports if p.is_file()]
    sections = []
    for index, path in enumerate(existing, 1):
        counts = result_counts(path)
        rows = "".join(f"<tr><th>{html.escape(name)}</th><td>{counts[name]}</td></tr>" for name in sorted(counts))
        sections.append(f"<h2>Test run {index}</h2><table>{rows}</table>")
    if not existing:
        sections.append("<p>No pytest report was available; a setup or test step may have failed before a report was written.</p>")
    output = "<!doctype html><html lang='en'><meta charset='utf-8'><title>Test summary</title><body><h1>Test summary</h1><p>Aggregate outcomes only. Retry entries are counted separately.</p>" + "".join(sections) + "</body></html>"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
