# Automation Testing Toolshop

[![Toolshop Docker regression](https://github.com/TienDzai22/automation_testing_toolshop/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/TienDzai22/automation_testing_toolshop/actions/workflows/ci.yml)

Python automation for the [Toolshop practice application](https://practicesoftwaretesting.com), covering UI, API, BDD and regression behaviour. The suite supports public PROD, public BUGGY and an isolated Docker PROD stack. Tests register disposable accounts and the contact test submits a message; use only an environment where these operations are permitted.

## Technology and layout

Dependencies are version ranges in [requirements.txt](requirements.txt): Playwright >=1.49, pytest >=8.3, pytest-playwright >=0.6, pytest-bdd >=7.3, pytest-xdist >=3.6, pytest-html >=4.1 and pytest-rerunfailures >=15. CI uses Python 3.12, Docker Compose and GitHub Actions.

```text
src/config/        Environment settings and validation
src/pages/         BasePage and page objects
tests/conftest.py  Shared account, browser and API fixtures
tests/ui/          Browser tests and catalogue helpers
tests/api/         API tests and contracts
tests/bdd/         Feature and step definitions
tests/test_configuration.py  Configuration tests
data/              Search test data
docker/            CI Compose overlay
.github/workflows/ GitHub Actions workflow
docs/              Bug report and reviewed screenshots
tools/             Artifact publication boundary, report helpers and their tests
```

Page objects centralize navigation and locators through `BasePage`; Playwright's test-id attribute is configured as `data-test`. Settings load `.env` with process environment taking precedence. Session fixtures run once per xdist worker: authenticated storage state is worker-private and BUGGY session storage is restored separately. Each cart test uses a fresh account/context; PROD cleanup targets that test's cart, while BUGGY uses a disposable context. API tests use disposable `APIRequestContext` clients. JSON search cases and parameterization provide data-driven tests; route interception covers network mocking. The BDD Scenario Outline runs hammer and pliers examples. Parallel runs use xdist workers.

## Installation and configuration

Clone this repository, then in PowerShell:

```powershell
git clone https://github.com/TienDzai22/automation_testing_toolshop.git
cd automation_testing_toolshop
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install
Copy-Item .env.example .env
```

On Linux activate with `source .venv/bin/activate` and copy with `cp .env.example .env`. For BUGGY use `.env.buggy.example` instead. Never commit `.env` or authentication state. Process variables override `.env`, including empty values.

| Variable | PROD public | BUGGY public | Docker PROD |
| --- | --- | --- | --- |
| `TEST_ENV` | `prod` | `buggy` | `prod` |
| `BASE_URL` | `https://practicesoftwaretesting.com` | `https://with-bugs.practicesoftwaretesting.com` | `http://localhost:4200` |
| `API_URL` | `https://api.practicesoftwaretesting.com` | `https://api-with-bugs.practicesoftwaretesting.com` | `http://localhost:8091` |
| `ROUTE_PREFIX` | empty | `/#` | empty |

Set `GITHUB_FOOTER_URL` to the Toolshop project's GitHub URL in all environments. Both example files and CI provide the value. If you already have a `.env`, copy this variable from the corresponding example file.

## Running tests

```sh
python -m pytest --collect-only -q --browser chromium
python -m pytest --browser chromium
python -m pytest -m smoke --browser chromium
python -m pytest -m regression --browser chromium
python -m pytest -m api --browser chromium
python -m pytest tests/bdd --browser chromium
python -m pytest --browser firefox
python -m pytest --browser webkit
python -m pytest --browser chromium -n 2 --reruns 1
python -m pytest --browser chromium --html=report.html --self-contained-html --tracing retain-on-failure --screenshot only-on-failure
python -m playwright show-trace path/to/trace.zip
```

Reports, traces, screenshots and storage state can contain sensitive data. Review before sharing. Retries can mask intermittent failures; inspect reruns.

## Docker and CI

CI checks out [Toolshop 2.5](https://github.com/testsmith-io/practice-software-testing) at `9e7736c3841ec2bbb9a6822c9e6602353b7b9a65`; review upstream licensing before use. Docker with Compose and the Linux container engine is required. The upstream Compose files plus [docker/compose.ci.yml](docker/compose.ci.yml) run Angular, Laravel, nginx and MariaDB. Frontend is on port 4200, API on 8091 and MailCatcher on 1080; MariaDB remains internal. The overlay initializes ownership of dedicated runtime cache/log volumes after Composer completes.

For a reproducible setup, follow the commands in [the workflow](.github/workflows/ci.yml): check out the pinned upstream revision, set `SPRINT=sprint5`, a dedicated `COMPOSE_PROJECT_NAME`, and `COMPOSE_FILE` to the upstream compose and override files plus this repository's overlay. Start with `docker compose --project-directory "$TOOLSHOP_DIR" up --detach --build`, wait for `composer` and `runtime-init` to finish successfully and MariaDB readiness, then run `php artisan migrate --seed --force` in `laravel-api`. Check frontend and `/brands` readiness and configure the Docker URLs above before testing. Use `docker compose --project-directory "$TOOLSHOP_DIR" down` to stop that project; CI also removes its dedicated volumes.

Example for Linux with Docker Compose v2, from this repository's root:

```bash
git clone --branch 2.5 https://github.com/testsmith-io/practice-software-testing.git .toolshop-upstream
git -C .toolshop-upstream checkout 9e7736c3841ec2bbb9a6822c9e6602353b7b9a65
export TOOLSHOP_DIR="$PWD/.toolshop-upstream" SPRINT=sprint5 COMPOSE_PROJECT_NAME=toolshop-local
export COMPOSE_FILE="$TOOLSHOP_DIR/docker-compose.yml:$TOOLSHOP_DIR/docker-compose.override.yml:$PWD/docker/compose.ci.yml"
docker compose --project-directory "$TOOLSHOP_DIR" config --quiet
docker compose --project-directory "$TOOLSHOP_DIR" up -d --build
docker wait "$(docker compose --project-directory "$TOOLSHOP_DIR" ps -a -q composer)"
docker wait "$(docker compose --project-directory "$TOOLSHOP_DIR" ps -a -q runtime-init)"
# Confirm both waits returned 0 and MariaDB is ready before migrating.
docker compose --project-directory "$TOOLSHOP_DIR" exec -T laravel-api php artisan migrate --seed --force
export TEST_ENV=prod BASE_URL=http://localhost:4200 API_URL=http://localhost:8091 ROUTE_PREFIX=''
export GITHUB_FOOTER_URL=https://github.com/testsmith-io/practice-software-testing
# Wait until both the frontend and API_URL/brands respond before testing.
python -m pytest --browser chromium -n 2 --reruns 1
docker compose --project-directory "$TOOLSHOP_DIR" down
```

On Windows PowerShell use `$env:NAME = 'value'` for each variable and separate the three `COMPOSE_FILE` paths with semicolons. `down` leaves named volumes intact; CI uses `down --volumes --remove-orphans` only for its dedicated Compose project.

The workflow runs on pushes to main, pull requests and manual dispatch. Three `ubuntu-latest` PROD matrix jobs use `fail-fast: false`, a separately built Docker stack, two workers and one retry. Required checks are `PROD / chromium`, `PROD / firefox` and `PROD / webkit`; the independent BUGGY job runs the same full 45-test suite serially without retries and is non-blocking. [Main run 47868392879](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47868392879) is historical evidence for the previous configuration, not verification of this change.

Every run executes all 45 BUGGY invocations serially without retries. It remains non-blocking, and its pass/fail/error results are recorded rather than forced green. Use it with care because the public environment receives disposable accounts and a contact message. [Dispatch 47873254932](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47873254932) reported 16 passed, 23 failed and 6 errors; those outcomes do not establish additional distinct product bugs.

The workflow uploads a three-day artifact for each browser, including the non-blocking BUGGY run. It contains a self-contained pytest-html report rendered from reviewed test IDs, outcomes and durations. For failures with Playwright evidence, open `failures/<test-case>/` to find the action timeline (`trace.zip`) and, when a Toolshop page was available, a masked `screenshot.png`. Open the trace with `python -m playwright show-trace path/to/trace.zip`. Published traces retain reviewed actions and timings. DOM snapshots, network data, arguments, source files and stack paths stay in the runner's raw output. Use the separate screenshot to inspect the page. API-only failures can have a trace without a screenshot.

The opt-in `failure_probe` remains available to check report, screenshot and trace upload independently with a fixed, network-free page.

The following image shows [PR #4 run 47980255552](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47980255552) at commit `058d8c7`: Chromium and Firefox passed; WebKit first failed waiting for frontend/API readiness and passed after rerunning that job. The final workflow succeeded, while BUGGY remained non-blocking. Despite the filename, this is a **PR run**, not a main-branch run.

![GitHub Actions PR run after the WebKit rerun](docs/screenshots/ci-main-success.png)

This Trace Viewer image comes from the published controlled-failure-probe artifact in [manual run 47980269105](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47980269105). It verifies the artifact mechanism, **not a Toolshop product bug**. Snapshots and screencast are disabled by design, so the preview is blank; the selected action shows the fixed probe HTML.

![Trace Viewer for the controlled failure probe](docs/screenshots/trace-viewer-probe.png)

## Regression evidence

The recorded local baseline was 45/45 PROD tests on each browser and 35 passed / 10 failed on public BUGGY. These ten failures map to seven distinct behaviours; subtotal and login parameterizations are grouped by behaviour. See [the bug report](docs/BUG_REPORT.md) for evidence and limitations. Login timeouts on the GitHub runner are not counted as new bugs. To run the full BUGGY suite, use the settings in `.env.buggy.example` and run `python -m pytest --browser chromium --reruns 0`.

The [test case inventory](docs/TEST_CASES.md) lists all 45 collected Chromium invocations, including configuration, UI, API and BDD cases.

## Team and AI disclosure

Git history identifies `TienDzai22` as an author; names, student IDs, assignments and other members' contributions have not been supplied or verified. They remain to be provided by the team. Do not infer individual contributions from this repository alone.

| Member | Student ID | GitHub | Responsibility | Verified contribution |
| --- | --- | --- | --- | --- |
| To be supplied | To be supplied | TienDzai22 | To be supplied | Author of commits in repository history; assignment not established |
| Other members: to be supplied | To be supplied | To be supplied | To be supplied | Not yet verified |

AI assisted analysis, test design, page objects, fixtures, debugging, Docker/CI and documentation. Execution results are evidence from the cited test runs, not AI-generated results; human review and individual attribution should be recorded accurately by the team.
