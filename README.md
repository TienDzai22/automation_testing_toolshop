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

Use Python 3.12 (the CI version), Git and a virtual environment. In PowerShell:

```powershell
git clone https://github.com/TienDzai22/automation_testing_toolshop.git
cd automation_testing_toolshop
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install
Copy-Item .env.example .env
```

On Linux activate with `source .venv/bin/activate` and copy with `cp .env.example .env`. Install browser OS dependencies with `python -m playwright install --with-deps` on a supported Linux host. For BUGGY use `.env.buggy.example` instead. Never commit `.env` or authentication state. Process variables override `.env`, including empty values.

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

CI checks out [Toolshop 2.5](https://github.com/testsmith-io/practice-software-testing) at `9e7736c3841ec2bbb9a6822c9e6602353b7b9a65`; review upstream licensing before use. Docker with Compose v2 supporting the [`!reset` YAML tag](https://docs.docker.com/reference/compose-file/merge/#reset-value) and the Linux container engine is required. The upstream Compose files plus [docker/compose.ci.yml](docker/compose.ci.yml) run Angular, Laravel, nginx and MariaDB. Frontend is on port 4200, API on 8091 and MailCatcher on 1080; MariaDB remains internal. The overlay initializes ownership of dedicated runtime cache/log volumes after Composer completes.

For a reproducible setup, follow the commands in [the workflow](.github/workflows/ci.yml): check out the pinned upstream revision, set `SPRINT=sprint5`, a dedicated `COMPOSE_PROJECT_NAME`, and `COMPOSE_FILE` to the upstream compose and override files plus this repository's overlay. Start with `docker compose --project-directory "$TOOLSHOP_DIR" up --detach --build`, wait for `composer` and `runtime-init` to finish successfully and MariaDB readiness, then run `php artisan migrate --seed --force` in `laravel-api`. Check frontend and `/brands` readiness and configure the Docker URLs above before testing. Use `docker compose --project-directory "$TOOLSHOP_DIR" down` to stop that project; CI also removes its dedicated volumes.

Example for Linux with Docker Compose v2, from this repository's root:

```bash
set -euo pipefail
git clone --no-checkout https://github.com/testsmith-io/practice-software-testing.git .toolshop-upstream
git -C .toolshop-upstream checkout --detach 9e7736c3841ec2bbb9a6822c9e6602353b7b9a65
export TOOLSHOP_DIR="$PWD/.toolshop-upstream" SPRINT=sprint5 COMPOSE_PROJECT_NAME=toolshop-local
export COMPOSE_FILE="$TOOLSHOP_DIR/docker-compose.yml:$TOOLSHOP_DIR/docker-compose.override.yml:$PWD/docker/compose.ci.yml"
docker compose --project-directory "$TOOLSHOP_DIR" config --quiet
docker compose --project-directory "$TOOLSHOP_DIR" up -d --build
composer_id="$(docker compose --project-directory "$TOOLSHOP_DIR" ps -a -q composer)"
runtime_id="$(docker compose --project-directory "$TOOLSHOP_DIR" ps -a -q runtime-init)"
test -n "$composer_id"
test "$(docker wait "$composer_id")" = 0
test -n "$runtime_id"
test "$(docker wait "$runtime_id")" = 0
for attempt in {1..60}; do
  if docker compose --project-directory "$TOOLSHOP_DIR" exec -T mariadb mysqladmin ping -h 127.0.0.1 -u root -proot --silent >/dev/null 2>&1; then
    break
  fi
  test "$attempt" -lt 60
  sleep 2
done
docker compose --project-directory "$TOOLSHOP_DIR" exec -T laravel-api php artisan migrate --seed --force
export TEST_ENV=prod BASE_URL=http://localhost:4200 API_URL=http://localhost:8091 ROUTE_PREFIX=''
export GITHUB_FOOTER_URL=https://github.com/testsmith-io/practice-software-testing
for url in "$BASE_URL" "$API_URL/brands"; do
  for attempt in {1..60}; do
    if curl --fail --silent --show-error --max-time 5 "$url" >/dev/null; then
      break
    fi
    test "$attempt" -lt 60
    sleep 2
  done
done
python -m pytest --browser chromium -n 2 --reruns 1
docker compose --project-directory "$TOOLSHOP_DIR" down
```

If an earlier command fails, inspect the output and run the final `down` command with the same project variables to stop the stack. On Windows PowerShell use `$env:NAME = 'value'` for each variable and separate the three `COMPOSE_FILE` paths with semicolons. `down` leaves named volumes intact; CI uses `down --volumes --remove-orphans` only for its dedicated Compose project.

The workflow runs on pushes to main, pull requests and manual dispatch. Three `ubuntu-latest` PROD matrix jobs use `fail-fast: false`, a separately built Docker stack, two workers and one retry. Required checks are `PROD / chromium`, `PROD / firefox` and `PROD / webkit`; the independent BUGGY job runs the same full 45-test suite serially without retries and is non-blocking. At the 9 December 2026 review, the active `Protect main` ruleset required these three checks and pull requests. [Latest main run reviewed: 48000209345](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/48000209345), attempt 1 at `af8936b`, passed all three PROD jobs; each downloaded report contains 45 passed results with no reruns. This verifies the reviewed main commit, not a future documentation PR.

Every run executes all 45 BUGGY invocations serially without retries. It remains non-blocking, and its pass/fail/error results are recorded rather than forced green. Use it with care because the public environment receives disposable accounts and a contact message. The reviewed main run reported **16 passed, 23 failed and 6 errors** on BUGGY. Its inspected sorting, login-validation and contact screenshots show a Cloudflare security challenge; the smoke screenshot is blank. These are real regression-run failures, but they do not demonstrate the seven product bugs or establish new TRUE_BUG findings. The same totals in historical [dispatch 47873254932](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47873254932) refer to a separate run.

The workflow uploads a three-day artifact for each browser, including the non-blocking BUGGY run. It contains a self-contained pytest-html report rendered from reviewed test IDs, outcomes and durations. For failures with Playwright evidence, open `failures/<test-case>/` to find action timelines (`trace.zip` or numbered `trace-1.zip`, `trace-2.zip`) and, when a same-origin page was available, a masked `screenshot.png`. A screenshot may capture a challenge or blank page; inspect its contents before treating it as product evidence. Published traces retain reviewed actions and timings. DOM snapshots, network data, arguments, source files and stack paths are excluded from publication. Use the separate screenshot to inspect the page. Some failures have a trace without a screenshot, and a setup failure may have neither.

To download and inspect evidence:

1. Open repository **Actions → Toolshop Docker regression**, filter to `main`, and select the latest completed run. Record its commit, attempt, job conclusions and date; overall workflow success alone does not mean BUGGY passed.
2. In **Artifacts**, download `buggy-chromium-results` (GitHub sign-in and repository read access are needed), or the matching `prod-<browser>-results`. Extract into an ignored directory such as `artifacts/final-review/buggy-chromium-results/`.
3. Open the extracted `report.html` in a browser. Check all outcomes, including setup errors and reruns. Logs and attachments are intentionally withheld; this report cannot establish root cause by itself.
4. Inspect the corresponding failure directory's screenshot and ZIP contents for credentials, personal data or session state before sharing. A masked screenshot still needs visual review.
5. With this project's virtual environment active, open a trace locally using `python -m playwright show-trace "artifacts/final-review/buggy-chromium-results/failures/<test-case>/trace.zip"` (use the actual numbered filename when present). [Trace Viewer usage](https://playwright.dev/python/docs/trace-viewer) describes the CLI. Empty snapshot/network/source panels are expected for these sanitized traces.

Artifacts expire after three days. The reviewed BUGGY artifact expires on **11 December 2026 at 13:23:10 Asia/Saigon**, according to the API metadata. Keep any needed, reviewed copy in ignored local storage; do not commit raw reports, downloaded ZIPs, authentication state or runner logs. See [the final quality review](docs/FINAL_QUALITY_REVIEW.md) for artifact IDs, digest, inspection results and limitations.

The opt-in `failure_probe` remains available to check report, screenshot and trace upload independently with a fixed, network-free page.

The following image shows [PR #4 run 47980255552](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47980255552) at commit `058d8c7`: Chromium and Firefox passed; WebKit first failed waiting for frontend/API readiness and passed after rerunning that job. The final workflow succeeded, while BUGGY remained non-blocking. Despite the filename, this is a **PR run**, not a main-branch run.

![GitHub Actions PR run after the WebKit rerun](docs/screenshots/ci-main-success.png)

This Trace Viewer image comes from the published controlled-failure-probe artifact in [manual run 47980269105](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47980269105). It verifies the artifact mechanism, **not a Toolshop product bug**. Snapshots and screencast are disabled by design, so the preview is blank; the selected action shows the fixed probe HTML.

![Trace Viewer for the controlled failure probe](docs/screenshots/trace-viewer-probe.png)

## Regression evidence

The recorded local baseline was 45/45 PROD tests on each browser and 35 passed / 10 failed on public BUGGY. These ten failures map to seven distinct behaviours; subtotal and login parameterizations are grouped by behaviour. See [the bug report](docs/BUG_REPORT.md) for evidence and limitations. Login timeouts on the GitHub runner are not counted as new bugs. To run the full BUGGY suite, use the settings in `.env.buggy.example` and run `python -m pytest --browser chromium --reruns 0`.

The [test case inventory](docs/TEST_CASES.md) lists all 45 collected Chromium invocations, including configuration, UI, API and BDD cases.

## Test case inventory

45 collected invocations with `--browser chromium`; replace `chromium` in browser node IDs when collecting another browser. Preconditions also require valid test configuration. This inventory describes assertions, not execution results. Cart and BDD tests create isolated accounts; contact submission sends a message.

### API

| ID | Functionality | Description | Preconditions | Steps | Test data | Expected result | Test node ID |
|---|---|---|---|---|---|---|---|
| API-01 | Authentication | Reject anonymous profile | API reachable | GET /users/me | No token | 401 and message | `tests/api/test_auth_api.py::test_current_user_endpoint_rejects_missing_bearer_token` |
| API-02 | Authentication | Retrieve own profile | Registered user | Login; GET /users/me with token | Fresh account | 200, valid token and matching profile | `tests/api/test_auth_api.py::test_registered_user_token_authenticates_current_user_endpoint` |
| API-03 | Catalogue | Validate product envelope | Products exist | GET /products; inspect fields | First product | Pagination and field types match environment contract | `tests/api/test_products_api.py::test_product_list_has_documented_pagination_and_product_types` |
| API-04 | Search | Search products | Matches exist | GET /products/search | hammer | 200 and all names match | `tests/api/test_products_api.py::test_product_search_returns_only_names_matching_query` |
| API-05 | Catalogue | Request unknown product | API reachable | GET generated product ID | Absent environment-specific ID | 404 and message | `tests/api/test_products_api.py::test_unknown_product_id_returns_documented_not_found_status` |
| API-06 | Brands | List brands | Brands exist | GET /brands | First brand | 200, nonempty list and valid ID/name | `tests/api/test_status_api.py::test_brands_endpoint_is_available_and_returns_brand_objects` |

### BDD

| ID | Functionality | Description | Preconditions | Steps | Test data | Expected result | Test node ID |
|---|---|---|---|---|---|---|---|
| BDD-01 | Shopping | Search and add | Fresh account and available matching product | Search; open; add; view cart | hammer | Matching item, quantity 1 and correct total | `tests/bdd/step_defs/test_shopping_steps.py::test_search_for_and_add_a_catalogue_product_to_the_cart[hammer]` |
| BDD-02 | Shopping | Search and add | Fresh account and available matching product | Search; open; add; view cart | pliers | Matching item, quantity 1 and correct total | `tests/bdd/step_defs/test_shopping_steps.py::test_search_for_and_add_a_catalogue_product_to_the_cart[pliers]` |

### Configuration

| ID | Functionality | Description | Preconditions | Steps | Test data | Expected result | Test node ID |
|---|---|---|---|---|---|---|---|
| CFG-01 | Routes | Normalize PROD route | Isolated environment | Set values; build contact URL | prod, empty prefix | Normalized API and contact URL | `tests/test_configuration.py::test_configured_routes[prod--http://localhost:4200/contact]` |
| CFG-02 | Routes | Normalize BUGGY route | Isolated environment | Set values; build URLs | buggy, /#/ | Contact and root use hash route | `tests/test_configuration.py::test_configured_routes[buggy-/#/-http://localhost:4200/#/contact]` |
| CFG-03 | Validation | Require base URL | Isolated environment | Remove BASE_URL; load settings | BASE_URL missing | ValueError names BASE_URL | `tests/test_configuration.py::test_missing_required_url[BASE_URL]` |
| CFG-04 | Validation | Require API URL | Isolated environment | Remove API_URL; load settings | API_URL missing | ValueError names API_URL | `tests/test_configuration.py::test_missing_required_url[API_URL]` |
| CFG-05 | Settings | Environment takes precedence | Mock dotenv | Set process values; load settings | Conflicting file and process values | Process values used | `tests/test_configuration.py::test_environment_overrides_dotenv` |
| CFG-06 | Validation | Reject environment | Isolated environment | Set invalid value; load settings | TEST_ENV=other | ValueError names TEST_ENV | `tests/test_configuration.py::test_invalid_configuration[TEST_ENV-other]` |
| CFG-07 | Validation | Reject malformed URL | Isolated environment | Set invalid value; load settings | BASE_URL=not-a-url | ValueError names BASE_URL | `tests/test_configuration.py::test_invalid_configuration[BASE_URL-not-a-url]` |
| CFG-08 | Validation | Reject invalid prefix | Isolated environment | Set invalid value; load settings | ROUTE_PREFIX=/bad | ValueError names ROUTE_PREFIX | `tests/test_configuration.py::test_invalid_configuration[ROUTE_PREFIX-/bad]` |

### UI and page objects

| ID | Functionality | Description | Preconditions | Steps | Test data | Expected result | Test node ID |
|---|---|---|---|---|---|---|---|
| UI-01 | Authentication | Restore login | Registered user logged in | Restore state; open account | Worker-private account | Account URL and profile heading | `tests/ui/test_auth.py::test_authenticated_context_opens_account_for_registered_user[chromium]` |
| UI-02 | Authentication | Wrong password | Fresh user exists | Submit incorrect password | Registered email, altered password | Error shown; stays on login | `tests/ui/test_auth.py::test_login_wrong_password_for_registered_user_shows_error[chromium]` |
| UI-03 | Authentication | Missing email | Login form available | Submit form | Empty email | Email required; stays on login | `tests/ui/test_auth.py::test_login_invalid_input_shows_client_validation[chromium-missing-email]` |
| UI-04 | Authentication | Invalid email | Login form available | Submit form | not-an-email | Email format error; stays on login | `tests/ui/test_auth.py::test_login_invalid_input_shows_client_validation[chromium-malformed-email]` |
| UI-05 | Authentication | Missing password | Login form available | Submit form | qa@example.test, empty password | Password required; stays on login | `tests/ui/test_auth.py::test_login_invalid_input_shows_client_validation[chromium-missing-password]` |
| UI-06 | Cart | Line total for one | Fresh user, in-stock product | Select quantity; add; open cart | Quantity 1 | Line and cart totals equal unit price | `tests/ui/test_cart.py::test_cart_line_total_matches_price_times_quantity[chromium-1]` |
| UI-07 | Cart | Line total for two | Fresh user, in-stock product | Select quantity; add; open cart | Quantity 2 | Line and cart totals equal twice price | `tests/ui/test_cart.py::test_cart_line_total_matches_price_times_quantity[chromium-2]` |
| UI-08 | Cart | Add product | Fresh user, in-stock product | Add; open cart | Available product | Link, name, quantity and total match | `tests/ui/test_cart.py::test_cart_add_product_exposes_checkout_cart_link[chromium]` |
| UI-09 | Cart | Change quantity | Fresh user, in-stock product | Add; open cart; set quantity | Quantity 2 | Quantity and total update | `tests/ui/test_cart.py::test_cart_quantity_changed_updates_checkout_line_quantity[chromium]` |
| UI-10 | Cart | Remove item | Fresh user, in-stock product | Add; open cart; remove | Available product | No product line remains | `tests/ui/test_cart.py::test_cart_remove_product_control_is_available_for_cart_item[chromium]` |
| UI-11 | Contact | Required fields | Empty contact form | Submit | Empty subject and message | Both controls invalid | `tests/ui/test_contact.py::test_contact_empty_required_fields_show_validation[chromium]` |
| UI-12 | Contact | Empty attachment | Contact form available | Fill; attach; submit | Customer service, zero-byte file | Attachment selected and success message | `tests/ui/test_contact.py::test_contact_zero_byte_file_can_be_attached_to_completed_form[chromium]` |
| UI-13 | Navigation | GitHub footer | Contact page available | Click footer link | Upstream project URL | New tab opens project | `tests/ui/test_contact.py::test_footer_github_link_opens_project_in_new_tab[chromium]` |
| UI-14 | Filtering | Filter brand | Catalogue has branded product | Select initial product brand | Dynamic brand ID | Response and rendered items match brand | `tests/ui/test_filters.py::test_brand_filter_displays_only_selected_brand[chromium]` |
| UI-15 | Filtering | Filter category | Selectable category with products | Select category | Dynamic category ID | Displayed items match category | `tests/ui/test_filters.py::test_category_filter_selects_an_available_category[chromium]` |
| UI-16 | Sorting | Ascending price | Multiple distinct prices | Select low-to-high sort | price,asc | Displayed prices ascending | `tests/ui/test_filters.py::test_sort_price_low_to_high_orders_displayed_product_prices[chromium]` |
| UI-17 | Filtering | Price range | Products inside and above range | Set slider to 0–20 | 0, 20 | Displayed prices within range | `tests/ui/test_filters.py::test_price_slider_limits_rendered_products_to_selected_maximum[chromium]` |
| UI-18 | Mocking | Block images | Catalogue available | Abort image requests; open catalogue | Image routes | Names and prices remain visible | `tests/ui/test_mocking.py::test_blocking_product_images_keeps_catalogue_content_available[chromium]` |
| UI-19 | Mocking | Empty catalogue response | Live envelope available | Intercept products; return empty data | Empty collection | No cards; search visible; no page errors | `tests/ui/test_mocking.py::test_mocking_empty_products_response_renders_an_empty_catalogue[chromium]` |
| UI-20 | POM | Construct page objects | Page and settings available | Construct each object | Six page classes | Initialization succeeds | `tests/ui/test_pom_navigation.py::test_all_page_objects_can_be_constructed[chromium]` |
| UI-21 | Navigation | Open core pages | Application and catalogue reachable | Open home, product, login and contact | Current product | Primary controls visible | `tests/ui/test_pom_navigation.py::test_page_objects_navigate_prod[chromium]` |
| UI-22 | Catalogue | Product cards | Products exist | Open home | Catalogue | Cards, names and prices visible | `tests/ui/test_products.py::test_product_list_available_displays_product_cards[chromium]` |
| UI-23 | Catalogue | Product detail | Product card exists | Open first product | First card | Name and price match; description visible | `tests/ui/test_products.py::test_product_detail_opened_from_list_displays_product_information[chromium]` |
| UI-24 | Catalogue | Select quantity | In-stock product exists | Open available product; set quantity | 2 | Control shows 2 and add enabled | `tests/ui/test_products.py::test_product_quantity_changed_updates_accessible_quantity_control[chromium]` |
| UI-25 | Search | Search JSON case | Matching products exist | Search; compare API and UI | hammer | Names match response and query | `tests/ui/test_search.py::test_search_returns_only_products_matching_json_case[chromium-hammer]` |
| UI-26 | Search | Search JSON case | Matching products exist | Search; compare API and UI | pliers | Names match response and query | `tests/ui/test_search.py::test_search_returns_only_products_matching_json_case[chromium-pliers]` |
| UI-27 | Search | Unknown keyword | Catalogue reachable | Search absent term | no-product-should-match-this-qa-search | No cards | `tests/ui/test_search.py::test_search_unknown_keyword_returns_no_product_cards[chromium]` |
| UI-28 | Smoke | Home availability | Deployment reachable | Open configured home | Configured URL | Successful response and nonempty title | `tests/ui/test_smoke.py::test_toolshop_home_page_is_available[chromium]` |
| UI-29 | Routing | BUGGY hash route | Independent settings | Construct contact URL | /# | URL contains hash route | `tests/ui/test_pom_navigation.py::test_page_objects_apply_buggy_hash_route_prefix` |

## Team and AI disclosure

Member names and GitHub usernames were supplied by Nguyễn Văn Thuận. No student IDs were supplied, so none are recorded. The scopes below distinguish recorded Git/PR contributions from the final QA assignment supplied by Thuận; they do not establish authorship of unrecorded work.

| Member | GitHub | Responsibility / observed scope | Evidence and status |
| --- | --- | --- | --- |
| Huỳnh Hiến Anh Quý | [huynhhienanhquy](https://github.com/huynhhienanhquy) | Regression evidence, artifact publication and BUGGY documentation | Opened and merged [PR #5](https://github.com/TienDzai22/automation_testing_toolshop/pull/5); commit `c3d4bd9` records author `huynhhienanhquy2005` and changes to screenshot/trace publication, tests and documentation. |
| Nguyễn Tiến | [TienDzai22](https://github.com/TienDzai22) | Framework and tests, Docker/CI, regression documentation | Commit `e43462c` establishes the initial framework; authored changes and [PRs #1–#4](https://github.com/TienDzai22/automation_testing_toolshop/pulls?q=is%3Apr+is%3Amerged+author%3ATienDzai22) cover Docker/CI, bug evidence and project documentation. |
| Nguyễn Văn Thuận | [thuantcn1802](https://github.com/thuantcn1802) | Final Quality Assurance, Artifact Verification and Project Documentation | Authored commit `c262cef` and opened and merged [PR #6](https://github.com/TienDzai22/automation_testing_toolshop/pull/6), which updated the final quality review, bug report and README. |

AI assisted analysis, test design, page objects, fixtures, debugging, Docker/CI and documentation. Execution results are evidence from the cited test runs, not AI-generated results; human review and individual attribution should be recorded accurately by the team.
