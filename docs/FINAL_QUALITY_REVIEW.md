# Final Quality Review — Automation Testing Toolshop

Ngày review: **09-12-2026, Asia/Saigon (UTC+07:00)**. Người được phân công: **Nguyễn Văn Thuận — [thuantcn1802](https://github.com/thuantcn1802)**. Bản này được chuẩn bị với hỗ trợ AI và đang chờ Thuận đọc, hiểu và xác nhận trước khi commit/push/PR.

## 1. Phạm vi và trạng thái repository

- Repository: [TienDzai22/automation_testing_toolshop](https://github.com/TienDzai22/automation_testing_toolshop).
- Khi bắt đầu: branch `main`, working tree sạch. Sau `git fetch origin`, `main` và `origin/main` cùng ở `af8936bb62d4536cfb4a8341979d23aba4c11485`.
- Đã tạo branch `docs/final-submission-review` từ commit này; chưa stage, commit hoặc push.
- Đã đọc [README](../README.md), [TEST_CASES](TEST_CASES.md), [BUG_REPORT](BUG_REPORT.md), [ci.yml](../.github/workflows/ci.yml), cấu hình, assertion test, Compose overlay và công cụ công bố artifact.
- Git history và GitHub REST API xác nhận năm PR đã merge: [#1](https://github.com/TienDzai22/automation_testing_toolshop/pull/1), [#2](https://github.com/TienDzai22/automation_testing_toolshop/pull/2), [#3](https://github.com/TienDzai22/automation_testing_toolshop/pull/3), [#4](https://github.com/TienDzai22/automation_testing_toolshop/pull/4), [#5](https://github.com/TienDzai22/automation_testing_toolshop/pull/5).

Chỉ sửa tài liệu. Không sửa framework, test, assertion, workflow hoặc cấu hình quyền GitHub; không chạy thêm bug hunt hay tạo evidence sản phẩm mới.

## 2. Kết quả GitHub Actions trên main

Run mới nhất trong truy vấn workflow `ci.yml` với `branch=main` lúc review: **[48000209345](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/48000209345)**, event `push`, attempt **1**, head `af8936b`, bắt đầu **08-12-2026 13:11:43 Asia/Saigon**. Workflow `completed / success`.

Kết luận job/check được đọc qua API; số test được đọc từ chính report tải về và kiểm tra lại khi render report bằng Chromium:

| Job | Job ID | Kết luận | Report | Rerun |
| --- | --- | --- | --- | --- |
| PROD / chromium | `147253214914` | success | 45 pass, 0 fail, 0 error | 0 |
| PROD / firefox | `147253214934` | success | 45 pass, 0 fail, 0 error | 0 |
| PROD / webkit | `147253215164` | success | 45 pass, 0 fail, 0 error | 0 |
| BUGGY regression (non-blocking) | `147253214739` | failure | 16 pass, 23 fail, 6 error | 0 |
| Controlled failure artifact probe | `147253217021` | skipped | Không có artifact probe trong run này | — |

Mỗi report có đủ 45 node ID. Sáu kết quả Error của BUGGY là pha `setup` (một authenticated-account case và năm cart invocation). Các PROD check trên đúng head SHA đều `completed / success`. Kết quả này chứng minh commit main được review; PR tài liệu tương lai vẫn phải chạy CI riêng.

## 3. Artifact đã tải và kiểm tra

Đã tải bốn ZIP từ run trên vào `artifacts/final-review/` (đã được `.gitignore` loại trừ), kiểm tra CRC ZIP và SHA-256 khớp digest API cho cả bốn.

| Artifact | Artifact ID | Kích thước ZIP | Nội dung |
| --- | --- | --- | --- |
| prod-chromium-results | `16140578229` | 9,986 byte | report.html |
| prod-firefox-results | `16141890627` | 9,995 byte | report.html |
| prod-webkit-results | `16141372434` | 9,963 byte | report.html |
| buggy-chromium-results | `16141197542` | 912,206 byte | report.html, 36 trace ZIP, 21 PNG; 28 thư mục failure |

SHA-256 của BUGGY ZIP: `8d2bfb3dd4cc72537aa8c6074d44bd14951ef624747cb6452fffab94540abfca`.

BUGGY artifact tạo lúc **08-12-2026 13:23:12**, hết hạn theo API lúc **11-12-2026 13:23:10 Asia/Saigon**. Đây là snapshot metadata tại ngày review, không phải cam kết artifact sẽ luôn còn tải được.

### Screenshot failure thực tế

Đã mở trực tiếp bốn ảnh từ artifact BUGGY mới nhất; tên thư mục dưới `failures/` bắt đầu bằng `tests-ui-`:

| Test / phần tên thư mục | Quan sát ảnh | Cách sử dụng |
| --- | --- | --- |
| test-filters…sort-price-low-to-high… | Cloudflare: “Performing security verification”, checkbox “Verify you are human” | Bằng chứng môi trường bị challenge; chưa thấy catalogue hoặc thao tác sort |
| test-auth…client-validation-chromium-missing-email | Cùng trang challenge | Không chứng minh lỗi validation BUG-006 |
| test-contact…zero-byte-file… | Cùng trang challenge | Không chứng minh lỗi subject BUG-003 |
| test-smoke…home-page-is-available | Trang trắng | Không đủ dữ liệu kết luận nguyên nhân |

Đây là ảnh của failure CI thật, không phải probe giả lập. Tuy nhiên, challenge/timeout/setup failure không được tính thành TRUE_BUG. Không suy ra nguyên nhân của toàn bộ 29 kết quả fail/error chỉ từ bốn ảnh mẫu. Các kết quả bị ảnh hưởng bởi môi trường không xác nhận lại bảy bug sản phẩm lịch sử trong BUG_REPORT.

Đã xem cả 10 ảnh đang được theo dõi trong `docs/screenshots/`. Ảnh BUG-002 cho thấy lựa chọn giá tăng nhưng giá hiển thị giảm; ảnh BUG-006 che input và giữ thông báo lỗi chung. Các ảnh này là evidence local lịch sử được báo cáo trước đó, không phải ảnh từ run main mới nhất. `ci-main-success.png` thực tế là PR #4 run; `trace-viewer-probe.png` là controlled probe. README đã phân biệt hai nguồn này.

### Trace ZIP và Trace Viewer

Tất cả 36 trace ZIP mở được, chỉ có `trace.trace` và `trace.network`; network rỗng. Đối chiếu JSON với phép chiếu allowlist của công cụ publication thành công, tổng cộng 108 action. Không có DOM snapshot, resource, source, stack path, argument payload hoặc storage state được đưa vào các trace công bố.

Đã mở **trace sorting của run main này** bằng CLI thật:

```powershell
python -m playwright show-trace --host 127.0.0.1 --port 9323 "artifacts/final-review/buggy-chromium-results/failures/tests-ui-test-filters-py-test-sort-price-low-to-high-orders-displayed-product-prices-chromium/trace.zip"
```

Sau đó dùng Chromium headless để render giao diện Trace Viewer tại URL gốc localhost do CLI phục vụ, đọc nội dung và lưu ảnh kiểm tra. Viewer có tiêu đề `Playwright Trace Viewer`, hiển thị `Create page`, `Navigate`, `Expect "{expression}"` (~5 giây), `Screenshot`, cùng một action error; không có JavaScript page error khi kiểm tra. Đã mở ảnh render để kiểm tra trực quan. Snapshot preview trống là hệ quả sanitizer; không diễn giải `about:blank` trong preview thành URL thật của trang đã chạy. Trace không đủ dữ liệu để xác nhận assertion giá hay root cause sản phẩm.

Ảnh kiểm tra local: `artifacts/final-review/trace-viewer-latest-buggy.png` và `artifacts/final-review/pytest-html-latest-buggy.png`. Đây là ảnh giao diện viewer/report, không phải ảnh tái hiện bug mới. Không đưa chúng hoặc ZIP tải về vào commit. Công cụ điều khiển browser tích hợp không khởi tạo được do lỗi sandbox `setup refresh`; việc xác minh giao diện ở trên dùng Playwright CLI và browser đã cài trong `.venv`.

### Thông tin nhạy cảm

- Bốn report chỉ giữ test ID đã cho phép, outcome, duration và metadata policy; không có extras, log gốc hoặc attachment nhúng. Dòng log là thông báo cố định `Result detail withheld by artifact publication policy.`
- Tất cả 21 PNG vượt kiểm tra chunk metadata: chỉ IHDR/PLTE/IDAT/IEND. Đây không phải kiểm tra nội dung pixel; chỉ bốn PNG artifact kể trên được xem trực quan trong review này. Không thấy credential hoặc dữ liệu cá nhân trong bốn ảnh đó hay 10 ảnh tài liệu đã xem.
- Trace có schema/action allowlist, không có request headers/body/cookie/token; các tham số đã bị loại bỏ. Đã đọc mã publication và chạy test của công cụ này.
- Quét 110 Git blob trong lịch sử truy cập được qua `--all` theo mẫu GitHub token/PAT, AWS access ID, private key, JWT và literal secret assignment không có finding. Đây là kiểm tra theo mẫu, không bảo đảm tuyệt đối không có secret.
- `root` trong lệnh MariaDB là mật khẩu demo của upstream Docker dùng cho stack test; `ValidPassword!1` là input cố định của ca negative validation, không phải credential tài khoản thật. Tài khoản đăng ký bởi fixture dùng giá trị sinh ngẫu nhiên.
- Credential GitHub chỉ dùng trong bộ nhớ để gọi GitHub API; không ghi token vào file hoặc output. Khi API chuyển hướng tải ZIP sang host khác, header Authorization được bỏ đi. Không upload credential hoặc evidence mới.

## 4. Documentation và test inventory

| Mục | Kiểm tra và kết quả |
| --- | --- |
| Installation | Tạo `.venv`, cài thành công toàn bộ requirements. Review local dùng Python **3.13.11**, pytest **8.4.2**, Playwright **1.65.3**; CI dùng Python **3.12** và pytest-html report ghi **4.2.0**. README nêu Python CI và bước OS dependency cho Linux. |
| Test commands | Collection thành công với Chromium, Firefox, WebKit: mỗi browser 45 invocation. `smoke`: 2; `regression`: 34; `api`: 6; `tests/bdd`: 2. Các tập này có thể giao nhau; không cộng tổng marker. Tùy chọn `-n 2 --reruns 1` và HTML/tracing/screenshot được pytest chấp nhận khi collect. |
| 45 test cases | 45 node ID duy nhất trong TEST_CASES khớp chính xác collection Chromium, không thiếu/thừa: API 6, BDD 2, configuration 8, UI/POM 29. Đối chiếu mô tả với assertion; không cần sửa bảng. |
| Local checks | Chạy `python -m pytest tests/test_configuration.py tools/test_prepare_publishable_artifacts.py tools/test_publish_test_summary.py -q`: **20 passed**, exit 0. Tám configuration invocation thuộc inventory 45; 12 helper tests trong tools nằm ngoài inventory và ngoài `testpaths = tests`. |
| Docker | Đối chiếu overlay/workflow và hai Compose file upstream tại đúng SHA. Sửa ví dụ thành clone không checkout rồi checkout detached SHA; kiểm tra exit code của composer/runtime-init và readiness DB/frontend/API trước khi test. Nêu Compose v2 hỗ trợ `!reset` và khác biệt separator PowerShell. Ví dụ qua kiểm tra syntax `bash -n` bằng Git Bash. Máy review không có Docker CLI, nên **không chạy lại stack Docker local**. Runtime bằng chứng là ba job PROD trên GitHub. |
| Artifact / Viewer | Bổ sung bước chọn main run, tải/extract, đọc report, kiểm tra screenshot/trace, mở CLI; xử lý trace đánh số và artifact hết hạn sau ba ngày. Không dùng probe hoặc trang challenge để chứng minh bug sản phẩm. |
| Relative links | Cả 22 relative link/ảnh trong ba file thay đổi đều trỏ tới file tồn tại; anchor local được đối chiếu với heading Markdown, không có lỗi. |

Collection chỉ xác minh inventory và tùy chọn lệnh, không thay cho execution. Không chạy lại toàn bộ 45 UI/API/BDD trên máy review, không gửi thêm account/contact lên môi trường public.

## 5. Final quality audit

| Hạng mục | Kết quả thực tế / giới hạn |
| --- | --- |
| Hard-coded URL | Không thấy host PROD/BUGGY cố định trong `src/` hoặc test UI/API thực thi. POM/fixture lấy settings; URL literal trong configuration/hash-route tests là dữ liệu kiểm thử. URL ở `.env.*.example` và workflow là cấu hình môi trường rõ ràng. |
| time.sleep / fixed UI wait | Không thấy `time.sleep()` hoặc `wait_for_timeout()` trong src/tests/tools. Các vòng readiness có `sleep 2` ở shell CI và ví dụ Docker là polling có giới hạn; không tính thành fixed UI sleep. |
| Generated artifacts | `git ls-files` không có raw report, trace ZIP, test-results, auth state, `.env`, `.venv` hoặc bytecode. 10 PNG trong docs là evidence tài liệu có chủ đích. Output review nằm dưới artifacts/ và .venv/, đều bị ignore. |
| Credential exposure | Không có finding theo phạm vi quét ở mục 3. Không coi keyword `token` hoặc mật khẩu demo là bằng chứng credential leak. Raw runner report/trace có thể chứa dữ liệu nhạy cảm và không được workflow upload trực tiếp. |
| Test naming | File test và hàm suite theo `test_*.py` / `test_*`, snake_case. `test_page_objects_navigate_prod` vẫn nhận settings cho cả hai môi trường; tên hơi hẹp hơn hành vi, đã ghi nhận nhưng không đổi node ID trong review tài liệu. |
| Docstring | Cả 35 định nghĩa `test_*` trực tiếp trong tests/ có docstring mục tiêu/điều kiện/kết quả. Hai invocation BDD được sinh từ Scenario Outline có Given/When/Then và step docstrings. Một số helper/hook chưa có docstring; 12 helper test method trong tools/ cũng chưa có. Đây là hạn chế style được ghi nhận, không sửa framework trong review này. |
| CI/CD | Push main, PR và manual dispatch; ba browser, fail-fast false, 45-test collection guard, hai worker + tối đa một retry trên PROD; BUGGY serial không retry và non-blocking. Workflow token contents:read, checkout persist-credentials:false, Actions được pin SHA; artifact upload always, retention 3 ngày và publication allowlist. |
| Maintenance CI | Run có cảnh báo Actions target Node.js 20 bị ép sang Node.js 24. Dependency Python dùng version range và upstream có image tag, nên pinned app SHA không tạo build hoàn toàn bất biến. Không đổi Actions/dependencies trong PR tài liệu. Helper tests tools/ chưa được workflow chạy riêng. Mô tả input failure_probe nói “after PROD passes”, nhưng job không có needs và thực tế độc lập. |

### Branch protection

[Ruleset Protect main #28092522](https://github.com/TienDzai22/automation_testing_toolshop/rules/28092522) có `enforcement: active`, áp dụng default branch. Endpoint effective rules trên main xác nhận: ngăn deletion/non-fast-forward, yêu cầu pull request và ba status check **PROD / chromium**, **PROD / firefox**, **PROD / webkit**.

Required approving review count hiện là **0**; không bắt buộc code-owner review, last-push approval hoặc resolve mọi thread. `strict_required_status_checks_policy` là **false**, nên không bắt buộc nhánh cập nhật với base trước merge. API không trả trường bypass actors trong quyền đọc hiện có; chưa xác minh được danh sách bypass. Endpoint classic `/branches/main/protection` trả 404, nhưng **không diễn giải là main không được bảo vệ**, vì ruleset/effective rules đang active. Không thay đổi settings repository.

## 6. Thành viên và đối chiếu đóng góp

Tên và username do Thuận cung cấp; không có MSSV nên không tạo hoặc suy đoán.

| Thành viên | Đóng góp được đối chiếu | Giới hạn xác nhận |
| --- | --- | --- |
| Huỳnh Hiến Anh Quý — huynhhienanhquy | PR #5 do tài khoản này mở/merge; nội dung commit c3d4bd9 sửa publication screenshot/trace, BUGGY test/evidence và docs. | Commit author ghi `huynhhienanhquy2005`; GitHub không gắn author account cho commit đó. Ghi rõ cả PR account và author string, không khẳng định mapping email đã được xác minh. |
| Nguyễn Tiến — TienDzai22 | Initial commit e43462c và các commit/PR #1–#4 về framework, Docker/CI, bug evidence và tài liệu. | Đây là phạm vi thể hiện trong Git/PR, không xác nhận tác giả duy nhất của mọi công việc ngoài Git. |
| Nguyễn Văn Thuận — thuantcn1802 | Nhiệm vụ Final QA / Artifact Verification / Project Documentation theo chính Thuận cung cấp; bản review hiện tại trên docs/final-submission-review. | Chưa có authored commit trong lịch sử được review đến af8936b. Không ghi draft này thành đóng góp đã merge. |

GitHub API `/user` xác nhận tài khoản đang đăng nhập là **thuantcn1802**. Git `user.name`/`user.email` đã có sẵn và được giữ nguyên; không dùng `--author`, không đổi email hoặc giả mạo người khác. `/user/emails` trả 404 với quyền hiện có, nên chưa xác minh được email Git có liên kết/verified với GitHub hay không. Thuận cần xem identity hiện tại khi duyệt trước commit.

## 7. Trạng thái bàn giao và bước sau xác nhận

Các file dự kiến đưa vào PR: `README.md`, `docs/BUG_REPORT.md`, `docs/FINAL_QUALITY_REVIEW.md`. `docs/TEST_CASES.md` được kiểm tra và giữ nguyên. ZIP, ảnh render và dữ liệu audit local không đưa vào PR.

Trạng thái kiểm tra cuối: 22 relative link/ảnh và anchor local hợp lệ; ba file UTF-8 không có ký tự replacement; ví dụ Docker qua `bash -n`; `git diff --check` pass. Danh sách thay đổi chỉ có hai file tài liệu đã theo dõi và file review mới; staging area rỗng. Artifact/ảnh kiểm tra/dependencies đều bị Git ignore.

Theo điều kiện Thuận đã đặt ra, **chưa stage/commit/push/tạo PR**. Sau khi Thuận đã đọc, hiểu và xác nhận thay đổi, dùng Git identity thực tế, stage đúng ba file trên, commit/push branch rồi tạo PR vào main với title:

> Complete final quality review and submission documentation

Theo dõi Actions của **PR commit thực tế** và chỉ xác nhận đủ ba required checks khi mỗi check trên đúng SHA đã completed/success. Không dùng run main cũ thay cho CI của PR; không tự merge. Human review/PR CI là phần còn chờ, chưa được đánh dấu hoàn tất trong báo cáo này.
