# Final compliance verification

Ngày 09-12-2026 (Asia/Bangkok). Baseline `origin/main` **f3c80e64200d33e012ae923aaf90930357271022**, main run [48336864571](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/48336864571). Nội dung yêu cầu và rubric do người dùng cung cấp trực tiếp từ PDF bảy trang; chưa đối chiếu trực tiếp bản PDF gốc. Các thay đổi nằm trên `fix/final-compliance`, chưa commit, push hoặc tạo PR.

## Đối chiếu yêu cầu

| Mục | Trạng thái | Evidence và giới hạn |
| --- | --- | --- |
| 2 — môi trường, tài khoản, URL, isolation | PASS (có giới hạn diễn giải) | `src/config/settings.py:33` đọc URL từ cấu hình; `tests/conftest.py:114` sinh tài khoản/mật khẩu ngẫu nhiên, `:150` đăng ký qua API, `:182` dùng storage riêng, `:247` tạo tài khoản cart mới. Fixture xử lý address, sessionStorage và cart BUGGY. Không phát hiện đổi password tài khoản chung hoặc dùng account chung cho negative login. Contact test `tests/ui/test_contact.py:30` gửi message ẩn danh với email `contact.<random>@example.test`, không đọc hay thay đổi tài khoản chung. Source upstream Docker được pin tại `9e7736c`: `sprint5/API/routes/api.php:131` đăng ký POST messages, `ContactController.php:22` loại `send` và `attachFile` khỏi middleware auth, và `StoreContact.php:17` authorize trả true; targeted test PROD ẩn danh pass. Đây là hành vi public Contact hợp lệ; cách hiểu literal “mọi test thay đổi dữ liệu” vẫn có thể do giảng viên quyết định. |
| 3.1 — POM | PASS (sau sửa) | `src/pages/base_page.py:12`, page object tại `src/pages/`, `tests/conftest.py:90` autouse session set test ID. Locator nghiệp vụ ở cart, contact, filter được chuyển vào page object; assertions vẫn ở test. XPath ancestor vẫn dùng có chủ đích để giữ nguyên phạm vi và assertion; không assert trong POM. |
| 3.2 — UI | PASS | 29 UI/POM invocation trong inventory, sáu nhóm tại `tests/ui/`; slider `test_filters.py`, upload rỗng và tab GitHub `test_contact.py`. |
| 3.3 — data-driven | PASS | `tests/ui/test_cart.py:40`, `tests/ui/test_auth.py:50`, `tests/ui/test_search.py:35`; dữ liệu `data/search_cases.json`. |
| 3.4 — fixture và marker | PASS | Session/function fixtures và storage state `tests/conftest.py:161`; `pytest.ini` khai báo smoke, regression, api, bdd, buggy. `README.md` có lệnh `pytest -m smoke`. |
| 3.5 — API | PASS | Sáu test tại `tests/api/` dùng APIRequestContext; GET và POST login `test_auth_api.py:41`, 401, schema/kiểu và bearer token. |
| 3.6 — mocking | PASS | `tests/ui/test_mocking.py:47` chặn ảnh; `:107` giả lập response rỗng và kiểm chứng UI. |
| 3.7 — BDD | PASS | `tests/bdd/features/shopping.feature:4` Scenario Outline và Examples; `tests/bdd/step_defs/test_shopping_steps.py` dùng pytest-bdd và page objects. |
| 3.8 — Git/GitHub | PASS | Public repo, `.gitignore`, sáu PR merged, ba tác giả commit; ruleset active, một approval, ba PROD checks theo API audit baseline. PR #6 approval được ghi sau merge; không suy ra rule một approval đã áp dụng trước merge. |
| 3.9 — Actions | PASS | `.github/workflows/ci.yml:3` ba trigger; `:22` matrix ba browser, ubuntu-latest, fail-fast false, Docker và dependencies; run main success ba job PROD. |
| 3.10 — report/artifact | PASS (cấu hình và artifact baseline) | Workflow `:126-147`, `:227-252`: self-contained HTML, trace/screenshot khi fail, `always()`, tách browser, retention 3 ngày. Đã tải bốn artifact, đọc bốn report, mở trace BUGGY trong Trace Viewer. Payload được lược bỏ chi tiết nhạy cảm; không có screenshot trên các PROD report 45/45 pass. |
| 3.11 — flaky | PASS | Workflow `:126` dùng `-n 2 --reruns 1`; `requirements.txt` có xdist/rerunfailures; README có lệnh local. |
| 3.12 — full BUGGY | PARTIAL | Baseline main PROD 45/45 ba browser, workflow chạy cùng suite BUGGY với config/fixture và non-blocking. Sau thay đổi POM, targeted PROD 4/4 pass; chưa chạy lại full ba browser hoặc full BUGGY ở branch mới. CI main BUGGY failure không tự chứng minh product bug do các failure có thể chịu challenge môi trường. |
| 3.13 — TRUE_BUG | PASS (historical evidence) | `docs/BUG_REPORT.md:17` có bảy lỗi phân biệt, steps, expected, actual, test và screenshot; báo cáo local baseline PROD pass/BUGGY fail. Với BUG-001 và BUG-007, report local `artifacts/phase7/final-verification/{prod-chromium,buggy-chromium}/report.html` được đọc: cả hai pass PROD, fail BUGGY lần lượt tại `to_have_count` và `to_have_value`; ảnh mô tả trạng thái cuối. BUG-007 có thêm `cart-quantity-repro/report.html` fail. Không bắt buộc đồng thời trace và screenshot. |
| 4 — sản phẩm / README | PASS (nội dung được cung cấp) | README có phân công 3 thành viên, cài đặt, chạy, badge, ảnh CI/Trace Viewer, AI disclosure và bảng đầy đủ inventory (tái bản từ `docs/TEST_CASES.md`). Ảnh CI là PR #4, ảnh Trace Viewer là probe, cả hai được ghi nhãn trung thực. |
| 5 — rubric và trừ điểm | PARTIAL | Bảng điểm bên dưới là dự kiến; không phát hiện hard-code base URL trong test, `time.sleep`, file rác tracked, hoặc đổi shared password. Không thể kiểm chứng vấn đáp cá nhân, tác quyền nhóm khác hoặc mọi hành vi ngoài repository. |
| 6 — AI | PASS (documentation) / NOT VERIFIED (vấn đáp) | README disclosure nêu các phần có AI hỗ trợ; từng thành viên phải tự giải thích code. |

## Locator đã rà soát

| Trước sửa | Mục đích | Kết luận và sửa tối thiểu |
| --- | --- | --- |
| `tests/ui/test_cart.py:59` `product_titles.first.locator('xpath=ancestor::tr')`; `:61` `row.locator('td').nth(-2)` | Dòng sản phẩm và subtotal | Locator giao diện nghiệp vụ: chuyển chính xác chuỗi locator vào `CartPage.product_rows` và `first_line_subtotal`; assertion vẫn tại test. |
| `tests/ui/test_contact.py:55` `subject_select.locator('option:checked')` | Text option đang chọn | Chuyển vào `ContactPage.selected_subject`; giữ nguyên `expect(...).to_have_text`. |
| `tests/ui/test_filters.py:92` `page.locator('input[name="brand_id"][value="..."]')` | Checkbox brand theo ID động từ API | `HomePage.brand_filters` và `brand_filter_by_id()` giao hai điều kiện locator, test giữ nguyên kiểm tra và hành động. |
| `tests/conftest.py:50` | Che thông tin input trên screenshot failure | Locator kỹ thuật phục vụ publication, không phải locator nghiệp vụ; giữ nguyên. |

## Artifact và bảo mật

GitHub CLI đã xác thực bằng tài khoản có quyền repo. Download run main thành công; ba report PROD có **45 passed**, BUGGY **16 passed / 23 failed / 6 errors**. BUGGY artifact có **21 PNG và 36 trace ZIP**. Tất cả trace vượt kiểm tra CRC, chỉ gồm `trace.trace`, `trace.network` rỗng; đã kiểm tra event before không mang params. Đã mở một trace bằng `python -m playwright show-trace`, Chromium headless hiển thị Playwright Trace Viewer và các action Create page, Navigate, Fill, Screenshot. Đây là trace đã sanitizer, không có snapshot/network, nên không dùng để chứng minh TRUE_BUG. Ảnh Cloudflare/trắng không tính là bug.

Report self-contained được tái dựng từ test ID, result, duration và thay log bằng policy; công cụ publication ở `tools/prepare_publishable_artifacts.py`. Cả 21 PNG chỉ có chunk IHDR/PLTE/IDAT/IEND và đã được xem trực quan: **20 ảnh Cloudflare security challenge**, một ảnh smoke trắng; không có ảnh nào chứng minh lỗi nghiệp vụ hoặc hiển thị credential. Đây là quan sát từng ảnh, không suy ra nguyên nhân toàn bộ failure/error. Cả 36 trace có cấu trúc đã kiểm tra, không có network payload hoặc params; một trace mở được bằng Trace Viewer. Việc review không bảo đảm tuyệt đối không có mọi dạng dữ liệu nhạy cảm. Không upload raw artifacts hoặc credential trong đợt này.

## Kiểm thử thay đổi

- Chromium trên PROD công khai: targeted cart subtotal quantity 1/2, contact file rỗng và brand filter: **4 passed**. Chạy tạo tài khoản test và gửi một contact message theo thiết kế.
- Collection Chromium: **45 tests collected**; gồm cả 8 configuration invocation và 2 BDD invocation, không phải 45 UI tests.
- Configuration + artifact helper tests: **20 passed**, có một warning không ghi được pytest cache trong sandbox.
- `git diff --check`: pass; assertions và browser matrix không bị giảm.
- Kiểm tra 18 relative file links trong README, báo cáo bug, inventory và file này: không có path thiếu; chưa xác minh mọi anchor.
- Bảng test case được chép cơ học từ `docs/TEST_CASES.md` vào README để đáp ứng yêu cầu bảng trong README; tài liệu gốc vẫn là inventory đầy đủ liên kết được.

## Rubric ước tính / 8

| Hạng mục | Tối đa | Ước tính | Giải thích |
| --- | ---: | ---: | --- |
| POM | 1.0 | 0.9 | Đã chuyển locator test; còn XPath ancestor trong page object. |
| UI | 1.5 | 1.5 | Đủ nhóm và các ca bắt buộc; targeted pass. |
| Data-driven / fixture | 0.5 | 0.5 | Parameterization, JSON, storage/fixture. |
| API | 1.0 | 1.0 | 6 test, GET/POST, token, 4xx và JSON. |
| Mocking | 0.5 | 0.5 | Hai hình thức route. |
| BDD | 0.5 | 0.5 | Outline, Examples và page objects. |
| Git/GitHub | 0.5 | 0.5 | Sáu PR, ba tác giả, ruleset. |
| CI/CD và artifact | 1.0 | 0.9 | Artifact thực tế, 21 ảnh và viewer đã kiểm tra; trace công bố lược bỏ snapshot và network nên hạn chế khi phân tích lỗi. |
| Regression BUGGY | 1.5 | 1.5 | Bảy hành vi lịch sử với evidence; ngưỡng ≥5 trong rubric. |
| **Tổng dự kiến** | **8.0** | **7.8** | Ước tính thận trọng, không phải điểm giảng viên. |

Không áp dụng trừ điểm khi không có bằng chứng vi phạm. Điểm vấn đáp cá nhân 2 điểm không thuộc điểm nhóm. Trước nộp, chạy CI trên commit PR thực tế và để từng thành viên chuẩn bị giải thích phần phụ trách.
