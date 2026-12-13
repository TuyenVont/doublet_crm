# B13-1 · AI Chat tư vấn khách hàng (`n8n Chat Trigger` + WooCommerce Widget + Consent NĐ13)

- **Batch / Checklist:** `B13-1` · `EXT-24`, `R3-01`, `R3-04` · **BA:** `FR-08`, `FR-29`
- **Owner:** Tuyền · **Baseline:** `main` (`637f2bb`)
- **Workflow JSON:** `docs/integrations/workflow_doublet_ai_chat_advisor.json` (`B131AiChatAdv001`, `active = 1`)
- **Public Chat URL (n8n `Chat Trigger`):** `http://localhost:5678/webhook/doublet-ai-chat-advisor/chat`
- **WooCommerce Storefront Widget:** `http://localhost:8081/` (MU-Plugin `wp-content/mu-plugins/doublet-ai-chat-widget.php` trong container `wordpress-demo-web`)

---

## 1. Mục tiêu & Ranh giới kiến trúc

1. Cung cấp kênh **Public Chat** (`hostedChat`, `public: true`, `availableInChat: true`, tiêu đề `"Trợ lý AI DoubleT CRM"`, subtitle sạch không chứa `&amp;`: `"Tư vấn sản phẩm và báo giá chính xác từ DoubleT CRM"`) và **bong bóng Chat Widget** nhúng trực tiếp ở góc dưới bên phải trang bán hàng WooCommerce (`http://localhost:8081/`).
2. **Tuân thủ Nghị định 13/2023/NĐ-CP (Explicit Opt-in Consent):**
   - Khi khách cung cấp SĐT/Email nhưng **chưa** xác nhận đồng ý, hệ thống **không** tự tạo `DoubleT Lead`; bot trả lời tư vấn bình thường và yêu cầu nhắn **`Đồng ý`** (hoặc **`Không đồng ý`** nếu chỉ hỏi thông tin).
   - Chỉ khi khách xác nhận đồng ý (`đồng ý`, `dong y`, `chấp nhận`, `agree`, `yes`), luồng mới chạy `Check Duplicate Lead` → `Create DoubleT Lead` và ghi dòng kiểm chứng `[NĐ13 Consent: Đã xác nhận đồng ý lưu thông tin tư vấn | <ISO timestamp>]` vào `notes`.
   - Nếu khách nhắn từ chối (`không đồng ý`, `khong dong y`, `hủy`, `từ chối`, `no`), workflow xóa ngay `phone`, `email`, `first_name` khỏi `session` trong `$getWorkflowStaticData('global')`, phản hồi xác nhận không lưu dữ liệu cá nhân và không tạo Lead.
3. **Không sửa code app CRM:** Toàn bộ tương tác với `DoubleT CRM` đi qua REST/RPC API chuẩn tại `http://frappe:8000` (header `Host: doublet.localhost`, credential `DoubleT CRM Header Auth` — ID `pXPHjIuCX6On8409`).
4. **Bộ nhớ hội thoại ngắn hạn theo `sessionId`:** Lưu tối đa 6 lượt hội thoại gần nhất (12 message) và danh sách sản phẩm đã quan tâm bằng `$getWorkflowStaticData('global')`.
5. **Chống trùng & Tự động kích hoạt B21/B08b:** Kiểm tra trùng qua `check_duplicate_lead(email, phone)` trước khi tạo Lead; chỉ tạo `DoubleT Lead` mới khi chưa trùng và để hook `after_insert` của CRM tự bắn `lead.created` sang workflow B21/B08b (`0JBX8fHx58yaMYto`).

---

## 2. Nhúng Chat Widget vào WooCommerce (`http://localhost:8081`)

- **Vị trí cài đặt:** `/var/www/html/wp-content/mu-plugins/doublet-ai-chat-widget.php` trong container `wordpress-demo-web`.
- **Thư viện & Giao diện:** Nhúng `@n8n/chat` (`https://cdn.jsdelivr.net/npm/@n8n/chat/dist/style.css` và `chat.bundle.es.js` tương thích n8n `2.35.3`), cấu hình `mode: 'window'`, `webhookUrl: 'http://localhost:5678/webhook/doublet-ai-chat-advisor/chat'`, tông màu navy/indigo (`#1e3a8a` → `#4f46e5`), bo góc `16px`, dòng footer *"Bảo vệ dữ liệu cá nhân theo Nghị định 13/2023/NĐ-CP"*.

---

## 3. Luồng xử lý 13 node n8n

1. `Chat Trigger` (`@n8n/n8n-nodes-langchain.chatTrigger` v1.4, `webhookId: doublet-ai-chat-advisor`, `responseMode: lastNode`).
2. `Sanitize & Session Memory`: trích `sessionId`, `chatInput`, phát hiện prompt injection, xử lý trạng thái Consent NĐ13 (`consentDeclinedInTurn`, `consentGrantedInTurn`, `needsConsentPrompt`, `shouldPersistLead`), tách/xóa PII trong `$getWorkflowStaticData('global').sessions[sessionId]`.
3. `Fetch Active Products (CRM)`: `GET /api/resource/DoubleT%20Product` (`is_active=1`, `product_kind != Template`).
4. `Build Advisor Prompt`: ghép sản phẩm thật từ CRM + lịch sử hội thoại + trạng thái Consent + cập nhật `interested_products` (khớp SKU theo ranh giới từ).
5. `Call Beeknoee LLM`: `POST https://platform.beeknoee.com/api/v1/chat/completions` (`model: deepseek/deepseek-v4-flash-0731`, credential `Beeknoee API Header Auth` — ID `34XDTzVodbfu1MNJ`, `onError: continueErrorOutput`).
6. `Guardrail & Parse Output`: kiểm tra lại giá `$` và `%` giảm giá do LLM trả ra so với catalog CRM thật; xử lý phản hồi xác nhận từ chối lưu thông tin hoặc chèn thông báo xin Consent NĐ13; tạo `notes` kèm `[NĐ13 Consent: ... | <ISO>]`.
7. `IF Consented & Has Contact` (`shouldPersistLead === true`):
   - **False** → `Format Chat Reply (No Lead)` (`{ output }`).
   - **True** → `Check Duplicate Lead (CRM)` → `IF Duplicate Lead`:
     - **True** → `Format Duplicate Reply` (thông báo đã ghi nhận trước đó, không tạo trùng).
     - **False** → `Create DoubleT Lead (CRM)` (`source="Website"`, `status="NEW"`, `utm_source="ai_chat"`, `utm_medium="n8n_chat_trigger"`) → `Format Lead Created Reply`.

---

## 4. Bảng ánh xạ API & Field CRM

| Bước | Endpoint | Method | Field / Tham số |
| :--- | :--- | :---: | :--- |
| Lấy sản phẩm active | `/api/resource/DoubleT%20Product` | `GET` | `fields=["name","product_name","sku","product_kind","price","description"]`, `filters=[["is_active","=",1],["product_kind","!=","Template"]]` |
| Kiểm tra trùng Lead/Contact | `/api/method/doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead.check_duplicate_lead` | `POST` | `{"email": "...", "phone": "..."}` → `message.has_duplicates` |
| Tạo Lead mới | `/api/resource/DoubleT%20Lead` | `POST` | `first_name`, `phone`, `email`, `source: "Website"`, `status: "NEW"`, `utm_source: "ai_chat"`, `utm_medium: "n8n_chat_trigger"`, `notes` (có dòng `[NĐ13 Consent: ...]`) |

---

## 5. Nguyên tắc bảo mật

- Không lưu hoặc ghi API key, token hay secret thật vào `workflow_doublet_ai_chat_advisor.json` hoặc bất kỳ file `.md` nào; mọi xác thực sử dụng Credential ID sẵn có trên n8n (`pXPHjIuCX6On8409`, `34XDTzVodbfu1MNJ`).
- Bắt buộc dùng URL trực tiếp `https://platform.beeknoee.com/api/v1/chat/completions` và model `deepseek/deepseek-v4-flash-0731` trong node HTTP Request (không phụ thuộc `$env`).
