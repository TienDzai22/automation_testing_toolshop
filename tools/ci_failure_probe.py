"""An opt-in CI probe; this file is never collected by the regression suite."""

import os
from pathlib import Path

from playwright.sync_api import Browser

def test_ci_failure_probe(browser: Browser) -> None:
    """Create safe failure evidence without authentication or a state-changing request."""
    output = Path(os.environ["PROBE_OUTPUT_DIR"])
    output.mkdir(parents=True, exist_ok=True)
    context = browser.new_context()
    context.tracing.start(screenshots=False, snapshots=False, sources=False)
    page = context.new_page()
    try:
        page.set_content("<title>Artifact probe</title><h1>Controlled failure probe</h1>")
        assert page.title() == "CI_ARTIFACT_PROBE_INTENTIONAL_FAILURE"
    finally:
        page.screenshot(path=output / "test-failed-1.png")
        context.tracing.stop(path=output / "trace.zip")
        context.close()
