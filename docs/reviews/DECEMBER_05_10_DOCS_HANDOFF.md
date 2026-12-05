# HANDOFF — Đồng bộ tài liệu kế hoạch 05–10/12/2026

## Owner approval 05/12 — cập nhật sau V3, chờ review tài liệu

Owner đã duyệt: B03 Tuyền Sales/Activity + tích hợp API chung, Thư Chat/Calls/Email; B16 Inbox/Incoming độc lập, email chuẩn hóa đáng tin cậy (mới tạo Lead, cũ link, mơ hồ review) và mapping EXT-22 Email Template/CC-06 Quick Reply, EXT-24 Website Lead; B08b điểm 0–100 (email 20, phone 20, nhu cầu 30, inbound 30), ngưỡng mặc định 60 cấu hình được, Task đúng owner không trùng; B21 Thư n8n/Telegram và Tuyền API CRM; R3-04 checkpoint AI Agent B21 có nhân viên duyệt trước gửi; B02b FIX Round 3 trước, Product QA migration xin duyệt riêng. Quyết định scope/policy này không phải bằng chứng implementation hoặc quyền mở LIVE.

Registry và Batch MD dùng tab KẾ HOẠCH 05–10.12 cho mốc hiện hành; dòng CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 giữ ID/lịch sử. SPEC_GAPS chỉ đóng quyết định/mapping nêu trên. Bảng KNOWN_GAPS đã được sửa để đoạn văn nằm ngoài bảng. QA4+B22 giữ 4 nhóm acceptance, thêm 32 FR/6 SM và SM-06 tử số/mẫu số valid workflow cases. B02b FIX cần đúng checkout/B02 merge/review record; FINALIZE cần review, fixture/role/manual và migration approval riêng. B12 chỉ smoke/manual sau merge #47. Sheets B16 còn điều kiện lịch sử và cần đồng bộ sau review; task này không sửa Sheets.

**Còn pending trước code/LIVE:** B03/B16 file/API list, quyền/test contract, Email History baseline, owner fallback cụ thể và mailbox QA; B08b/B21 trigger, Task lifecycle, event schema/version/idempotency/auth/scope, retry/retention, QA endpoint/credential; R3-04 provider/model/key, budget/timeout, data/retention; B02b Product migration approval, fixture/role/manual. Không tự đánh PASS hoặc mở toàn batch. Graphify NOT REQUIRED (docs-only). Runtime Codex DRY_RUN, backend/frontend, build/migrate/browser/site: NOT RUN. Static checks và SHA256 của full docs diff được báo ở HANDOFF cuối lượt; không tự ghi hash vào chính diff.

**Static routing sau approval (không chạy Codex runtime):** `Sửa B02b` → FIX, B02B_REVIEW, owner Tuyền, WAIT_DEPENDENCY; FIX đã duyệt khi đúng checkout/revision. `Trạng thái B12` → STATUS, Tuyền, RESUME / VERIFY; smoke/manual sau merge. `Triển khai B03` → IMPLEMENT/RESUME, Tuyền + Thư, WAIT_DEPENDENCY; Tuyền API chung, contract/file list trước code. `Triển khai B16` → IMPLEMENT/RESUME, Thư, BLOCKED_SPEC toàn batch; checkpoint Inbox đã duyệt nhưng shared contract/owner rule/mailbox còn gate. `Triển khai B08b` → IMPLEMENT/RESUME, Tuyền, WAIT_DEPENDENCY; scoring MVP duyệt, trigger/Task/event contract còn gate. `Triển khai B21` → IMPLEMENT/RESUME, Thư, WAIT_DEPENDENCY; n8n/Telegram/R3-04 scope duyệt, LIVE còn QA/provider gate. `Trạng thái B13` → STATUS, Tuyền, WAIT_DEPENDENCY; B13 mở rộng dự phòng, R3-04 thuộc B21. `Hướng dẫn test QA4 + B22` → MANUAL_GUIDE, Tuyền + Thư, WAIT_DEPENDENCY; 32 FR/6 SM và SM-06 tử số/mẫu số, không tự chạy test.

## Lịch sử Review V3 — sửa finding D01–D05, 05/12/2026

- **D01:** bảng Registry chính nay là lịch hiện hành; bảng ngày cuối file là tóm tắt. Giữ owner, ID và gate, sửa metadata Batch MD cùng mốc; ngày là mục tiêu, không xác nhận runtime.
- **D02:** scope/dependency/thứ tự/acceptance/gap của B02b/B03/B16/B08b/B21/B13 đã đưa lên mục chính; B12 có acceptance manual/smoke hiện hành và R08 được gắn nhãn lịch sử. QA4+B22, DOC và batch dự phòng đồng bộ mốc. B04/B05b/B18/B19/B20/QA1/QA2 cập nhật mốc/giới hạn trong metadata hoặc mục chính.
- **D03:** shared contract là gate trước checkpoint; B03 Sales/Activity và B16 Inbox/Incoming, B08b CRM và B21 workflow tách phần độc lập đề xuất, tích hợp sau. Chưa mở checkpoint khi owner chưa duyệt policy/ownership/môi trường. Đề xuất R3-04 trong B21, Tuyền nghiệp vụ AI, Thư n8n; B13 mở rộng riêng.
- **D04:** [B02b review record](B02B_REVIEW.md) giữ 4 finding OPEN/NEEDS VERIFICATION, baseline/diff R2; không thay handoff gốc. EMAIL, scoring, webhook, external channels, BF-01, WF-10, acceptance và gap nối TO-BE với gate. FEATURE_INDEX và FEATURE_STATUS đã có đúng ID/trạng thái pending nên không sửa; AGENTS/skill routing đã đúng nên không sửa. UI FORM-05 nằm trong nhóm Form, LOOK-08 trong nhóm Lookup.
- **D05:** kiểm tra tĩnh Registry ↔ metadata 31 ID: owner/date/gate khớp sau khi sửa 3 gate lịch sử QA0/B01/B04 (`RESUME / VERIFY`); local links và anchor của dòng mới được kiểm; `git diff --check` PASS. Các lệnh dưới đây là **static simulation**, không gọi Codex DRY_RUN/runtime. Graphify NOT REQUIRED (docs-only); backend/frontend/build/migrate/browser/site NOT RUN.

| Lệnh giả lập | Mode → spec; owner; gate | Kết quả tiếp theo theo tài liệu |
|---|---|---|
| `Sửa B02b` | FIX → `B02B_NAVIGATION_SALES_REGRESSION.md` + `B02B_REVIEW.md`; Tuyền; WAIT_DEPENDENCY | Xác minh R2-F01–04 trên checkout B02b/revision; xử lý review, QA/manual còn pending. |
| `Trạng thái B12` | STATUS → `B12_WOOCOMMERCE_CUSTOMER_ORDER.md`; Tuyền; RESUME / VERIFY | Chỉ báo merge #47 và manual/smoke main còn thiếu; không triển khai lại. |
| `Triển khai B03` | IMPLEMENT/RESUME → `B03_CUSTOMER_HISTORY.md`; Tuyền + Thư; WAIT_DEPENDENCY | Chốt shared API/file ownership, Email History; Sales/Activity độc lập theo gate, projection Email sau contract. |
| `Triển khai B16` | IMPLEMENT/RESUME → `B16_EMAIL_INBOX_QUICK_REPLIES.md`; Thư; BLOCKED_SPEC | Chờ owner duyệt checkpoint Inbox/identity/owner/mailbox; template tiếp tục chặn. |
| `Triển khai B08b` | IMPLEMENT/RESUME → `B08B_LEAD_SCORING_TASK.md`; Tuyền; WAIT_DEPENDENCY | Chốt scoring/Task và event contract; không mặc định đợi B08. |
| `Triển khai B21` | IMPLEMENT/RESUME → `B21_N8N_TELEGRAM_WEBHOOK_MONITORING.md`; Thư; WAIT_DEPENDENCY | Chốt event/API, endpoint/credential QA; workflow rồi tích hợp B08b. |
| `Trạng thái B13` | STATUS → `B13_AI_REPORTING_DEAL_CHAT_ASSISTANCE.md`; Tuyền; WAIT_DEPENDENCY | Báo B13 mở rộng dự phòng; R3-04 checkpoint B21 chỉ là đề xuất. |
| `Hướng dẫn test QA4 + B22` | MANUAL_GUIDE → `QA4_B22_FINAL_QA.md`; Tuyền + Thư; WAIT_DEPENDENCY | Hướng dẫn regression/UI 360px/role/E2E sau freeze, không tự chạy QA. |

**Owner cần duyệt (đề xuất):** (1) B03 shared API/file list/người tích hợp và Email History baseline; (2) B16 Inbox checkpoint riêng, identity/owner/mailbox và EXT-24 mapping; (3) B08b/B21 shared event/Task contract, file ownership, người tích hợp, QA/credential/retry và xác nhận B08 dependency nếu có; (4) R3-04 checkpoint B21 với Tuyền nghiệp vụ AI/Thư workflow, provider/budget/data/retention/acceptance; (5) B02b review Round 3 và approval QA migration/manual. Chỉ owner duyệt mới mở gate. Nguồn Sheets/BA trực tiếp chưa đọc; dùng snapshot brief, không suy diễn policy. Full docs diff V3 và SHA256 báo trong final HANDOFF; mọi file nguồn B02b/stash/checkpoint được giữ nguyên. Không FINALIZE/commit/merge.

- Mode: DOCS ONLY · REVIEW → HANDOFF. Checkout `/tmp/doublet-docs-align-0510`, branch `docs/align-december-plan`, baseline `ea1832bed921cf22b18750c9bbba6fc8d75ea13a` (local main = origin/main khi tạo worktree). B02b ở checkout gốc `feat/b02b-ui-ux` được giữ nguyên; không sửa source, site hoặc checkpoint của nó.
- Nguồn: brief `KLTN_DOCS_SYNC_05-10-12.md` tìm thấy tại `.agents/skills/doublet-workflow/` trong checkout gốc; đường dẫn `~/frappe-crm/KLTN_DOCS_SYNC_05-10-12.md` không tồn tại. Dùng snapshot Sheets trong brief; chưa mở Sheets/BA trực tiếp trong lượt này. Phần Round 2/3 là báo cáo handoff/review, không phải kết quả runtime độc lập.
- Graphify: NOT REQUIRED cho docs-only; không điều tra source hay dependency code mới. Build/migrate/backend/frontend/browser: NOT RUN.

## Phạm vi đã đồng bộ

Registry ghi lịch 05–10, freeze và QA4 + B22; SPEC_GAPS ghi hướng đã duyệt, evidence được báo cáo và gap còn mở. B02b/B03/B12/B16/B08b/B21/B13 có acceptance và gate bổ sung. B04/B05b/B18/B19/B20/QA1/QA2 ghi mốc kiểm tra và giới hạn LIVE/QA. UI_DESIGN_STANDARD bổ sung LOOK-08/FORM-05; WF-10 phân định scoring/Task/Telegram và R3-04; TEAM_ROLLOUT phân công giao nhau.

| Batch | Owner | Dependency/gate và lệnh kế tiếp |
|---|---|---|
| B02b | Tuyền | Review R3, QA migration riêng, fixture/role/manual; `Sửa B02b` sau review |
| B12 | Tuyền | Merge #47, manual/smoke main còn thiếu; `Hướng dẫn test B12` |
| B03 | Tuyền + Thư | Chốt ownership/shared API/Email History; `Trạng thái B03` |
| B16 | Thư | Mailbox/identity/policy template; `Trạng thái B16` |
| B08b | Tuyền | Scoring/Task contract, phối hợp B21; `Trạng thái B08b` |
| B21 | Thư | n8n/Telegram endpoint, auth, retry, QA; `Trạng thái B21` |
| B13/R3-04 | Tuyền + Thư phối hợp | Owner chốt checkpoint n8n AI Agent trước triển khai; `Trạng thái B13` |

## Lịch sử: quyết định xin owner duyệt trước approval 05/12

1. B03: danh sách file/API chung, người tích hợp và phân loại Email History baseline.
2. B16: default owner/fallback, identity rule, mailbox QA và mapping EXT-24/EXT-22/CC-06.
3. B08b/B21: weights, threshold, trigger, Task/event schema, auth, retry/retention, endpoint và credential QA; xác nhận B08 có là dependency thật không.
4. R3-04: đặt checkpoint trong B13 hay B21, provider/model, budget, timeout, dữ liệu gửi/retention và acceptance.
5. B02b: review Round 3, cho phép backup/migrate Product Category trên isolated QA, fixture/role/manual; B19/B20 chỉ mở LIVE khi môi trường/provider được phép.

Đoạn trên là checkpoint cũ trước owner approval, không phải danh sách gate hiện hành. Diff V2 lịch sử ở `/tmp/doublet-docs-align-0510-review-v2.diff`; artifact cuối của lượt mới được báo riêng. Không nâng B02b/B12 thành ACCEPTED, không FINALIZE/commit/merge.
