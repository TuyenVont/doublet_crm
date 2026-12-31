# Đối chiếu Form thu Leads công khai: Bitrix24 CRM Form vs DoubleT CRM

## 1. Cấu trúc CRM Form của Bitrix24
Bitrix24 CRM Form là mô-đun thu thập khách hàng tiềm năng (Lead/Contact/Deal) không cần đăng nhập, được thiết kế xoay quanh 4 trụ cột:
1. **Trường thu thập & pháp lý:** Hỗ trợ kéo-thả trường CRM chuẩn (Tên, SĐT, Email, Công ty, Ghi chú), trường tùy biến và checkbox đồng ý xử lý dữ liệu cá nhân (*User Agreement / Consent*) bắt buộc trước khi gửi.
2. **Hidden fields & UTM Tracking:** Cho phép khai báo trường ẩn nhận giá trị từ tham số URL (`utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`) để gắn thẳng vào hồ sơ Lead phục vụ đo lường hiệu quả chiến dịch.
3. **Duplicate Control (kiểm soát trùng lặp):** Ba chế độ xử lý khi trùng SĐT/Email: *Allow* (tạo mới), *Replace* (ghi đè trường mới), hoặc *Merge* (gộp vào bản ghi cũ). Sau khi tạo, Lead đi thẳng vào hàng đợi/phân công nhân viên theo rule.
4. **Phân phối & Nhúng website:** Xuất bản qua 1 đường dẫn công khai (hosted link), mã `<script>`/`<iframe>` nhúng vào landing page hoặc website ngoài, hoặc nút bật widget nổi (Site Widget).

---

## 2. Bảng đối chiếu trực tiếp: Bitrix24 vs DoubleT CRM (`/lead-form`)

| Tiêu chí | Bitrix24 CRM Form | DoubleT CRM (`/lead-form`) | Trạng thái / Ghi chú |
|---|---|---|---|
| **Đường dẫn công khai (không cần login)** | Hosted page riêng theo portal | `http://doublet.localhost:8000/lead-form` (Frappe `www`, `no_cache = 1`) | **Đạt** — không bị chặn bởi auth SPA, load nhanh |
| **Trường thu thập cơ bản** | Họ tên, SĐT, Email, Công ty, Ghi chú, trường tùy biến | Họ tên (`*`), SĐT (`*`), Email, Công ty (tùy chọn), Nhu cầu/Ghi chú | **Đạt** (MVP); chưa có kéo-thả custom fields |
| **Đồng ý xử lý dữ liệu (Consent)** | User Agreement checkbox bắt buộc | Checkbox đồng ý **NĐ 13/2023/NĐ-CP** bắt buộc, ghi timestamp vào `notes` của Lead | **Đạt** — không cần thêm cột/migration |
| **Tự bắt UTM ẩn từ URL** | Hidden fields đọc `utm_*` từ URL | Tự đọc `utm_source`, `utm_medium`, `utm_campaign`, `utm_content`, `utm_term`, `source` từ query string (fallback an toàn `direct` / `web_form`) | **Đạt** — chuẩn hóa chữ thường theo `marketing_attribution.normalize_utm_value` |
| **Gán `DoubleT Lead Source` hợp lệ** | Chọn 1 source cố định trong cấu hình form | Tự khớp không phân biệt hoa/thường với `DoubleT Lead Source` sẵn có; mặc định về `Website` | **Đạt** — tránh lỗi Link validation |
| **Kiểm soát trùng lặp (Duplicate Control)** | 3 chế độ (Allow / Replace / Merge) | Tái sử dụng `normalize_phone` (quy đổi `+84` → `0...`) & `normalize_email` từ `duplicate_merge.py`; chặn tạo rác khi gửi lặp | **Đạt** (chế độ chặn trùng im lặng, không lộ dữ liệu CRM cũ cho Guest) |
| **Bảo mật biên Guest** | Endpoint public có anti-spam (reCAPTCHA / token) | `allow_guest=True` chỉ `POST`, kiểm tra CSRF, honeypot `website_url`, **không trả ID nội bộ / owner / bản ghi trùng** | **Đạt** — cô lập hoàn toàn dữ liệu nội bộ |
| **Phân bổ Lead tự động** | CRM automation rules | Tự chạy `apply_lead_assignment_rules` + `record_lead_assignment_outcome` qua hook `DoubleT Lead` khi `insert()` | **Đạt** — tận dụng sẵn kiến trúc hiện có |
| **Nhúng website ngoài (Embed)** | `<iframe>`, `<script>`, Site Widget nổi | Hỗ trợ chế độ `?embed=1` (layout gọn nền trắng) + khung sao chép mã `<iframe>` giữ nguyên UTM hiện tại | **Đạt** (mã `<iframe>` sẵn sàng dùng) |
| **Responsive & UX** | Responsive desktop/mobile | Mobile `360×800` & Desktop, nút chạm ≥ 44px, validate inline, loading spinner, màn hình thành công rõ ràng | **Đạt** |

---

## 3. Hướng mở rộng tiếp theo (ngoài phạm vi P1 hiện tại)
1. **Form Builder động cho Admin:** Cấu hình nhiều form theo chiến dịch (tiêu đề, CTA, `source` mặc định, trường tùy chọn) lưu trong DocType `DoubleT Web Form`.
2. **Site Widget & Webhook thông báo:** Đóng gói nút floating `<script>` nhúng lên landing page ngoài và kích hoạt thông báo Zalo/Email ngay khi có Lead mới.
3. **Nâng cấp chống trùng & hiệu năng:** Thêm cột indexed `normalized_phone` / `normalized_email` trên `DoubleT Lead` khi dữ liệu vượt ~20.000 bản ghi; tùy chọn *Merge/Update* ghi chú nhu cầu mới vào Lead trùng thay vì chỉ bỏ qua.
4. **Bảo vệ chống bot nâng cao:** Bổ sung rate-limiting theo IP (`@frappe.rate_limit`) hoặc Cloudflare Turnstile/reCAPTCHA khi triển khai production công khai.
