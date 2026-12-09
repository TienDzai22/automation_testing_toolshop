# Báo cáo regression Toolshop BUGGY

Ngày 05-12-2026 (Asia/Bangkok), local, không retry: PROD Chromium, Firefox, WebKit và Chromium hai worker đều 45/45 pass; BUGGY Chromium 35 pass, 10 fail. Hai invocation subtotal là một lỗi BUG-004; ba invocation login là một lỗi BUG-006. Tổng cộng bảy hành vi TRUE_BUG. Các báo cáo và trace gốc chỉ lưu cục bộ, không được xuất bản; kết quả local là bằng chứng lịch sử, không phải kết quả GitHub Actions.

CI hiện chạy đủ 45 ca trên BUGGY, không retry, với `continue-on-error: true`. Lượt chạy đầy đủ [47873254932](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/47873254932) ghi nhận 16 pass, 23 fail và 6 error. Job lưu báo cáo pytest-html và bằng chứng có thể công bố ở thư mục `failures/` trong artifact. Timeout hoặc lỗi thiết lập do môi trường chạy không xác lập lỗi sản phẩm mới.

Ảnh bên dưới ghi lại trạng thái thực tế của ứng dụng sau bước tái hiện. Ngày 08-12-2026, chạy lại bốn ca của BUG-002 và BUG-006 trên Chromium không retry cho kết quả 4 pass trên PROD và 4 fail trên BUGGY. Ảnh mới của hai lỗi được lấy từ lượt chạy đó. Root cause ở mức source chưa được xác minh cho cả bảy lỗi.

## Đối chiếu CI khi review cuối — 09-12-2026 (Asia/Saigon)

Main run mới nhất được kiểm tra là [48000209345](https://github.com/TienDzai22/automation_testing_toolshop/actions/runs/48000209345), attempt 1, commit `af8936b`. Ba job PROD Chromium, Firefox và WebKit đều success; mỗi report tải về có 45 pass, không rerun. Report BUGGY có 16 pass, 23 fail, 6 error, không rerun; job BUGGY failure nhưng không chặn workflow.

Artifact `buggy-chromium-results` (ID `16141197542`) tải được, SHA-256 khớp metadata GitHub. Trong artifact có 36 trace ZIP, 21 screenshot và một report, thuộc 28 thư mục failure. Ảnh sorting, login thiếu email và contact có attachment đã mở để kiểm tra đều hiển thị trang xác minh Cloudflare; ảnh smoke là trang trắng. Đây là bằng chứng failure thực tế của lượt CI, **không phải bằng chứng tái hiện TRUE_BUG của Toolshop**. Không cộng challenge, timeout, lỗi thiết lập hoặc trang trắng vào bảy lỗi lịch sử bên dưới; cũng không suy ra root cause cho mọi failure từ các ảnh mẫu này.

Trace sorting được mở trong Playwright Trace Viewer khi thực hiện review; trạng thái xác minh giao diện và giới hạn được ghi tại [FINAL_QUALITY_REVIEW.md](FINAL_QUALITY_REVIEW.md). Trace công bố chỉ giữ action/timing, không có DOM snapshot, network payload, tham số hay source. Vì vậy không thể dùng trace này để xác nhận thứ tự giá, validation hoặc nguyên nhân lỗi sản phẩm. Xem hướng dẫn tải và mở artifact trong [README](../README.md#docker-and-ci). Bảy TRUE_BUG bên dưới vẫn là kết quả local lịch sử được mô tả trong từng mục, chưa được xác nhận lại bằng run main này.

## BUG-001 — Xóa sản phẩm không xóa dòng cart

- Chức năng: Cart; mức độ: High; môi trường: BUGGY, Chromium.
- Điều kiện: tài khoản test riêng đã đăng nhập, giỏ có một sản phẩm.
- Bước: thêm sản phẩm vào giỏ, mở cart, nhấn nút xóa trên dòng sản phẩm.
- Kỳ vọng: dòng biến mất. Thực tế: dòng và badge số lượng 1 vẫn còn sau 5 giây.
- Test: `tests/ui/test_cart.py::test_cart_remove_product_control_is_available_for_cart_item[chromium]`.
- Local: PROD pass; BUGGY fail; tái hiện riêng không retry cùng assertion. [Ảnh](screenshots/BUG-001.png); trace gốc giữ cục bộ.
- Ảnh hưởng: người mua không thể loại sản phẩm qua thao tác đã thử. Root cause: chưa xác minh.

## BUG-002 — Chọn giá tăng nhưng danh sách giảm dần

- Chức năng: Sorting; mức độ: Medium; môi trường: BUGGY, Chromium.
- Điều kiện: catalogue có ít nhất hai mức giá. Bước: mở catalogue, chọn `Price (Low - High)`, xem giá sau khi cập nhật.
- Kỳ vọng: giá tăng dần. Thực tế: chín giá trên trang kết quả giảm từ 125.23 xuống 38.51; option value và request mang `price,desc`.
- Test: `tests/ui/test_filters.py::test_sort_price_low_to_high_orders_displayed_product_prices[chromium]`.
- Local ngày 08-12-2026: PROD pass; BUGGY fail tại assertion thứ tự giá. [Ảnh bộ sắp xếp và chín mức giá](screenshots/BUG-002.png).
- Ảnh hưởng: thứ tự giá trái lựa chọn. Root cause source: chưa xác minh.

## BUG-003 — Contact báo thiếu subject đã chọn

- Chức năng: Contact; mức độ: Medium; môi trường: BUGGY, Chromium.
- Điều kiện: form hợp lệ, chọn `Customer service`, đính kèm file rỗng. Bước: kiểm tra subject đã chọn và gửi form.
- Kỳ vọng: gửi thành công. Thực tế: `Subject is required`; trace tái hiện không ghi nhận POST contact/messages.
- Test: `tests/ui/test_contact.py::test_contact_zero_byte_file_can_be_attached_to_completed_form[chromium]`.
- Local: PROD pass; BUGGY fail; tái hiện riêng fail không retry. [Ảnh subject](screenshots/BUG-003-subject.png), [ảnh thông báo](screenshots/BUG-003.png); trace giữ cục bộ.
- Ảnh hưởng: không gửi được form trong trường hợp thử. Root cause: chưa xác minh.

## BUG-004 — Subtotal dòng cart bằng 0

- Chức năng: Cart; mức độ: Medium; môi trường: BUGGY, Chromium.
- Điều kiện: tài khoản riêng, giỏ trống, sản phẩm còn hàng. Bước: chọn quantity 2, thêm vào cart và xem dòng.
- Kỳ vọng: 2 × 11.14 = 22.28. Thực tế: subtotal dòng 0.00; tổng cart 22.28.
- Test: `tests/ui/test_cart.py::test_cart_line_total_matches_price_times_quantity[chromium-2]` và `[chromium-1]`.
- Local: PROD pass; BUGGY fail; tái hiện riêng fail với locator subtotal. Hai invocation tính là một lỗi. [Ảnh](screenshots/BUG-004.png); trace giữ cục bộ.
- Ảnh hưởng: thông tin dòng sai; chưa kết luận lỗi thanh toán. Root cause: chưa xác minh.

## BUG-005 — Price slider không giới hạn giá

- Chức năng: Price filter; mức độ: Medium; môi trường: BUGGY, Chromium.
- Điều kiện: có sản phẩm trong và ngoài khoảng 0–20. Bước: chọn slider 0–20, đợi cập nhật, kiểm tra giá card.
- Kỳ vọng: giá từ 0 đến 20. Thực tế: sản phẩm giá 48.41 vẫn hiển thị, slider báo 0 và 20.
- Test: `tests/ui/test_filters.py::test_price_slider_limits_rendered_products_to_selected_maximum[chromium]`.
- Local: PROD pass; BUGGY fail; tái hiện riêng fail. [Ảnh](screenshots/BUG-005.png); trace giữ cục bộ.
- Ảnh hưởng: kết quả ngoài ngân sách; root cause: chưa xác minh.

## BUG-006 — Login thiếu validation theo trường

- Chức năng: Login validation; mức độ: Medium; môi trường: BUGGY, Chromium.
- Điều kiện: form login. Bước: để trống email hoặc password, hoặc nhập email sai định dạng; nhấn Login.
- Kỳ vọng: thông báo chỉ rõ trường thiếu hoặc email sai. Thực tế: cả ba trường hợp báo chung `Invalid email or password`, request trả 401.
- Test: `tests/ui/test_auth.py::test_login_invalid_input_shows_client_validation[chromium-missing-email]`, `[chromium-malformed-email]`, `[chromium-missing-password]`.
- Local ngày 08-12-2026: PROD ba pass; BUGGY ba fail tại assertion nội dung thông báo. Ba lần chạy là một lỗi. [Ảnh ca bỏ trống email](screenshots/BUG-006.png) giữ nguyên thông báo lỗi và che nội dung ô nhập.
- Ảnh hưởng: người dùng thiếu hướng dẫn sửa input. Root cause: chưa xác minh; không kết luận bypass authentication.

## BUG-007 — Không thể tăng quantity dòng cart

- Chức năng: Cart quantity; mức độ: Medium; môi trường: BUGGY, Chromium.
- Điều kiện: tài khoản riêng và cart có sản phẩm quantity 1. Bước: nhập 2, nhấn Tab; thử riêng ArrowUp.
- Kỳ vọng: quantity giữ ở 2 và tổng cập nhật. Thực tế: quantity trở lại 1; tổng quan sát vẫn 11.14. Test dừng tại assertion quantity.
- Test: `tests/ui/test_cart.py::test_cart_quantity_changed_updates_checkout_line_quantity[chromium]`.
- Local: PROD pass; BUGGY fail; tái hiện riêng fail, đối chiếu cả nhập và ArrowUp. [Ảnh](screenshots/BUG-007.png); trace giữ cục bộ.
- Ảnh hưởng: không cập nhật được số lượng bằng thao tác thử. Khác BUG-001 (xóa) và BUG-004 (subtotal); root cause chưa xác minh.
