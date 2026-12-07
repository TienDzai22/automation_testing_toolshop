# Test case inventory

45 collected invocations with `--browser chromium`; replace `chromium` in browser node IDs when collecting another browser. Preconditions also require valid test configuration. This inventory describes assertions, not execution results. Cart and BDD tests create isolated accounts; contact submission sends a message.

## API

| ID | Functionality | Description | Preconditions | Steps | Test data | Expected result | Test node ID |
|---|---|---|---|---|---|---|---|
| API-01 | Authentication | Reject anonymous profile | API reachable | GET /users/me | No token | 401 and message | `tests/api/test_auth_api.py::test_current_user_endpoint_rejects_missing_bearer_token` |
| API-02 | Authentication | Retrieve own profile | Registered user | Login; GET /users/me with token | Fresh account | 200, valid token and matching profile | `tests/api/test_auth_api.py::test_registered_user_token_authenticates_current_user_endpoint` |
| API-03 | Catalogue | Validate product envelope | Products exist | GET /products; inspect fields | First product | Pagination and field types match environment contract | `tests/api/test_products_api.py::test_product_list_has_documented_pagination_and_product_types` |
| API-04 | Search | Search products | Matches exist | GET /products/search | hammer | 200 and all names match | `tests/api/test_products_api.py::test_product_search_returns_only_names_matching_query` |
| API-05 | Catalogue | Request unknown product | API reachable | GET generated product ID | Absent environment-specific ID | 404 and message | `tests/api/test_products_api.py::test_unknown_product_id_returns_documented_not_found_status` |
| API-06 | Brands | List brands | Brands exist | GET /brands | First brand | 200, nonempty list and valid ID/name | `tests/api/test_status_api.py::test_brands_endpoint_is_available_and_returns_brand_objects` |

## BDD

| ID | Functionality | Description | Preconditions | Steps | Test data | Expected result | Test node ID |
|---|---|---|---|---|---|---|---|
| BDD-01 | Shopping | Search and add | Fresh account and available matching product | Search; open; add; view cart | hammer | Matching item, quantity 1 and correct total | `tests/bdd/step_defs/test_shopping_steps.py::test_search_for_and_add_a_catalogue_product_to_the_cart[hammer]` |
| BDD-02 | Shopping | Search and add | Fresh account and available matching product | Search; open; add; view cart | pliers | Matching item, quantity 1 and correct total | `tests/bdd/step_defs/test_shopping_steps.py::test_search_for_and_add_a_catalogue_product_to_the_cart[pliers]` |

## Configuration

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

## UI and page objects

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
