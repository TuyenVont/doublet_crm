# B13-1 · AI Chat tư vấn khách hàng (`n8n Chat Trigger`)

- **Batch / Checklist:** `B13-1` · `EXT-24`, `R3-01`, `R3-04` · **BA:** `FR-08`, `FR-29`
- **Owner:** Tuyền · **Baseline:** `main` (`637f2bb`)
- **Workflow JSON:** `docs/integrations/workflow_doublet_ai_chat_advisor.json`
- **Public Chat URL (n8n `Chat Trigger`):** `http://localhost:5678/webhook/doublet-ai-chat-advisor/chat`

---

## 1. Mục tiêu & Ranh giới kiến trúc

1. Cung cấp kênh **Public Chat** (`hostedChat`, `public: true`, `availableInChat: true`) giao diện tiếng Việt (**"Trợ lý AI DoubleT CRM"**) trên n8n để khách hàng hỏi đáp sản phẩm/báo giá.
2. **Không sửa code app CRM:** Toàn bộ tương tác với `DoubleT CRM` đi qua REST/RPC API chuẩn tại `http://frappe:8000` (header `Host: doublet.localhost`, credential `DoubleT CRM Header Auth` — ID `pXPHjIuCX6On8409`).
3. **Bộ nhớ hội thoại ngắn hạn theo `sessionId`:** Lưu tối đa 6 lượt hội thoại gần nhất (12 message) và danh sách sản phẩm đã quan tâm bằng `$getWorkflowStaticData('global')` để khi khách hỏi sản phẩm ở tin 1 rồi để lại SĐT/Email ở tin 2, hồ sơ `DoubleT Lead` vẫn ghi đầy đủ sản phẩm quan tâm vào `notes`.
4. **Chống trùng & Tự động kích hoạt B21/B08b:** Kiểm tra trùng qua `check_duplicate_lead(email, phone)` trước khi tạo Lead; chỉ tạo `DoubleT Lead` mới khi chưa trùng và để hook `after_insert` của CRM tự bắn `lead.created` sang workflow B21/B08b (`0JBX8fHx58yaMYto`).

---

## 2. Luồng xử lý 13 node n8n

1. `Chat Trigger` (`@n8n/n8n-nodes-langchain.chatTrigger` v1.4, `webhookId: doublet-ai-chat-advisor`, `responseMode: lastNode`).
2. `Sanitize & Session Memory`: trích `sessionId`, `chatInput`, phát hiện prompt injection, tách SĐT/Email/Họ tên, cập nhật `$getWorkflowStaticData('global').sessions[sessionId]`.
3. `Fetch Active Products (CRM)`: `GET /api/resource/DoubleT%20Product` (`is_active=1`, `product_kind != Template`).
4. `Build Advisor Prompt`: ghép sản phẩm thật từ CRM + lịch sử hội thoại + cập nhật `interested_products` vào staticData.
5. `Call Beeknoee LLM`: `POST https://platform.beeknoee.com/api/v1/chat/completions` (`model: deepseek/deepseek-v4-flash-0731`, credential `Beeknoee API Header Auth` — ID `34XDTzVodbfu1MNJ`, `onError: continueErrorOutput`).
6. `Guardrail & Parse Output`: kiểm tra lại giá `$` và `%` giảm giá do LLM trả ra so với catalog CRM thật; chặn mọi tin nhắn có `injectionDetected` hoặc tự bịa chiết khấu/sản phẩm ngoài danh sách; fallback an toàn nếu LLM lỗi.
7. `IF Has Contact Info`:
   - **False** → `Format Chat Reply (No Contact)` (`{ output }`).
   - **True** → `Check Duplicate Lead (CRM)` → `IF Duplicate Lead`:
     - **True** → `Format Duplicate Reply` (thông báo đã ghi nhận trước đó, không tạo trùng).
     - **False** → `Create DoubleT Lead (CRM)` (`source="Website"`, `status="NEW"`, `utm_source="ai_chat"`, `utm_medium="n8n_chat_trigger"`) → `Format Lead Created Reply`.

---

## 3. Bảng ánh xạ API & Field CRM

| Bước | Endpoint | Method | Field / Tham số |
| :--- | :--- | :---: | :--- |
| Lấy sản phẩm active | `/api/resource/DoubleT%20Product` | `GET` | `fields=["name","product_name","sku","product_kind","price","description"]`, `filters=[["is_active","=",1],["product_kind","!=","Template"]]` |
| Kiểm tra trùng Lead/Contact | `/api/method/doublet_crm.doublet_crm.doctype.doublet_lead.doublet_lead.check_duplicate_lead` | `POST` | `{"email": "...", "phone": "..."}` → `message.has_duplicates` |
| Tạo Lead mới | `/api/resource/DoubleT%20Lead` | `POST` | `first_name`, `phone`, `email`, `source: "Website"`, `status: "NEW"`, `utm_source: "ai_chat"`, `utm_medium: "n8n_chat_trigger"`, `notes` |

---

## 4. Nguyên tắc bảo mật

- Không lưu hoặc ghi API key, token hay secret thật vào `workflow_doublet_ai_chat_advisor.json` hoặc bất kỳ file `.md` nào; mọi xác thực sử dụng Credential ID sẵn có trên n8n (`pXPHjIuCX6On8409`, `34XDTzVodbfu1MNJ`).
- Bắt buộc dùng URL trực tiếp `https://platform.beeknoee.com/api/v1/chat/completions` và model `deepseek/deepseek-v4-flash-0731` trong node HTTP Request (không phụ thuộc `$env`).
