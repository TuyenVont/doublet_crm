# Nghiên cứu bảo mật Webhook & API cho DoubleT CRM

> Tài liệu này được khởi tạo cho chuyên đề **Mục 9 (Optional)**: cơ chế tiếp nhận dữ liệu thô (Raw Payload Ingestion) trực tiếp trên Frappe và phân định vai trò với n8n.

---

## Cơ chế xử lý dữ liệu thô (Raw Payload Ingestion) trực tiếp trên Frappe — So sánh vai trò với n8n

### 1. Kiến trúc 3 lớp xử lý trực tiếp trên Frappe

Khi hệ thống bên ngoài (Landing Page, Form builder, nền tảng quảng cáo, webhook đối tác) gửi dữ liệu thô (`JSON` không đồng nhất) về DoubleT CRM, endpoint mẫu [`raw_ingestion.py`](../../doublet_crm/api/raw_ingestion.py) áp dụng mô hình **3 lớp** tiêu chuẩn của Frappe:

1. **Lớp 1 — Cổng nhận webhook công khai có kiểm soát (`@frappe.whitelist(allow_guest=True, methods=["POST"])`)**
   - Mở endpoint HTTP `POST` nhận request từ dịch vụ ngoài mà không yêu cầu phiên đăng nhập người dùng.
   - Áp dụng nguyên tắc **fail-closed**: không hard-code secret; nếu `frappe.conf` chưa cấu hình secret hợp lệ (`doublet_raw_webhook_secret`) thì lập tức từ chối request (`HTTP 403` / `frappe.PermissionError`).
   - Không trả thông tin nội bộ CRM (owner, ID bản ghi trùng, dữ liệu khách hàng) cho caller bên ngoài.

2. **Lớp 2 — Đọc nguyên vẹn raw bytes & xác thực chữ ký (`frappe.request.get_data(cache=True)`)**
   - Luôn đọc nguyên bản **raw bytes** từ request body trước khi parse JSON.
   - Tính lại `HMAC-SHA256(secret, raw_bytes)` và đối chiếu với header `X-DoubleT-Signature` bằng `hmac.compare_digest(...)` (constant-time, chống timing attack).
   - **Vì sao không dùng `frappe.form_dict` để ký?** Khi Frappe/JSON parser parse lại dữ liệu rồi serialize ngược, thứ tự key, khoảng trắng hoặc unicode escaping có thể thay đổi, làm lệch chữ ký `HMAC-SHA256` dù payload gốc hợp lệ.
   - Sau khi chữ ký hợp lệ mới parse JSON và kiểm tra **idempotency key (`event_id`)** qua Redis cache (`frappe.cache()`) để chặn retry trùng lặp ngay ở biên.

3. **Lớp 3 — Xử lý bất đồng bộ qua Redis Queue (`frappe.enqueue(...)`)**
   - Đẩy tác vụ chuẩn hóa payload và ghi DB sang Background Worker:
     ```python
     frappe.enqueue(
         "doublet_crm.api.raw_ingestion.process_raw_lead_payload",
         queue="short",
         payload=payload,
         event_id=event_id,
     )
     ```
   - Trả nhanh `HTTP 202` với `{"status": "queued", "event_id": ...}` để chống timeout cho hệ thống gửi webhook và tránh giữ HTTP worker khi DB bận.
   - Hàm worker `process_raw_lead_payload` chịu trách nhiệm map các key không đồng nhất (`full_name`/`customer_name`, `tel`/`phone`, chuẩn hóa SĐT `+84` → `0`), gán fallback UTM (`direct` / `webhook_raw`), kiểm tra trùng lặp và tạo `DoubleT Lead` an toàn bằng Frappe ORM.

```text
External Sender (POST raw JSON + X-DoubleT-Signature)
   │
   ▼
[1] @frappe.whitelist(allow_guest=True, methods=["POST"])
   │
   ▼
[2] frappe.request.get_data(cache=True)
    ├─ verify HMAC-SHA256 via hmac.compare_digest (fail-closed)
    ├─ json.loads(raw_bytes) & validate event_id
    └─ Redis idempotency check (event_id)
   │
   ├──► HTTP 202 {"status": "queued", "event_id": "..."}
   │
   ▼
[3] frappe.enqueue(..., queue="short")
    └─ Worker: process_raw_lead_payload()
       ├─ Normalize keys, phone (+84 -> 0), email, UTM fallback (direct / webhook_raw)
       ├─ Deduplicate active DoubleT Lead (phone / email)
       └─ Insert DoubleT Lead safely
```

### 2. So sánh vai trò: Xử lý trực tiếp trên Frappe vs Đẩy qua n8n

| Tiêu chí | Xử lý trực tiếp trên Frappe | Đẩy qua n8n |
| --- | --- | --- |
| **Độ trễ & throughput** | Rất thấp (nhận request → xác thực → enqueue Redis trả `202` ngay). | Cao hơn do thêm hop mạng và overhead của workflow engine. |
| **Logic chuẩn hóa & DB** | Phù hợp khi gắn chặt với schema DocType (`DoubleT Lead`, `DoubleT Contact`), validate ORM và kiểm tra trùng trực tiếp trên DB. | Phù hợp khi biến đổi payload nhẹ, gọi API trung gian trước khi đưa vào CRM. |
| **Chống trùng & idempotency** | Kiểm soát ngay tại biên bằng Redis cache (`event_id`) + kiểm tra trùng SĐT/email bằng ORM trong worker. | Vẫn cần cơ chế chống trùng ở đích (Frappe) khi retry mạng xảy ra. |
| **Tích hợp đa dịch vụ ngoài** | Cần viết code Python, test và deploy mỗi khi thêm dịch vụ mới. | Điểm mạnh nhất: orchestration nhiều SaaS, AI Agent/LLM, Telegram, Slack, email ngoài. |
| **Thay đổi quy trình nghiệp vụ** | Ít đổi, cần kiểm soát phiên bản qua Git và unit test. | Linh hoạt chỉnh sửa trực quan không cần deploy lại code backend. |

**Nguyên tắc kết hợp khuyến nghị:**
- Dùng **Frappe Raw Ingestion** cho các cổng nhận dữ liệu cốt lõi cần độ tin cậy cao, xác thực HMAC chặt chẽ, chống trùng ngay và ghi thẳng `DoubleT Lead`.
- Dùng **n8n** cho các luồng hậu xử lý/orchestration đa dịch vụ (gửi thông báo Telegram, chấm điểm bằng AI Agent/LLM, đồng bộ sang hệ thống bên thứ ba).

### 3. Triển khai mẫu & kiểm thử

- Endpoint & worker mẫu: [`doublet_crm/api/raw_ingestion.py`](../../doublet_crm/api/raw_ingestion.py)
  - Endpoint: `doublet_crm.api.raw_ingestion.ingest_raw_lead_webhook`
  - Worker: `doublet_crm.api.raw_ingestion.process_raw_lead_payload`
- Focused test: [`doublet_crm/test_raw_ingestion.py`](../../doublet_crm/test_raw_ingestion.py)
  - Chặn chữ ký HMAC thiếu/sai hoặc thiếu cấu hình secret (`PermissionError` / `403`).
  - Xác nhận payload hợp lệ gọi `frappe.enqueue` đúng tham số (`queue="short"`) và chặn lặp `event_id`.
  - Xác nhận worker chuẩn hóa raw JSON tạo `DoubleT Lead` kèm UTM fallback và chống trùng khi gửi lặp.
