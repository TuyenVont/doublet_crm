# DoubleT CRM — Chốt gói MD V3 sau owner approval (05/12/2026)

Model đề xuất: GPT-6.2 · Reasoning Medium. Áp dụng AGENTS.md và `$doublet-workflow`.

## Căn cứ và phạm vi

- Branch `docs/align-december-plan`, worktree `/tmp/doublet-docs-align-0510`, baseline `ea1832b`.
- Diff V3: 43 Markdown, 1.051 dòng, SHA256 `9270544743265cbe278d21d8e31c02be39fcc976fb2ef1c75d4ad84a7089b53a` (đã đối chiếu file upload).
- Review đối chiếu brief 05–10/12, review D01–D05, hai tab Sheets `KẾ HOẠCH 05–10.12` và `CHẠY THEO BATCH` đọc 05/12, Business Analysis.docx (SCP-07/08/09/12/13, SM-06, mục 8.3). Chưa kiểm lại PDF đề cương hoặc runtime Codex. Không coi static simulation là nghiệm thu runtime.
- D01–D03 đã xử lý nội dung chính; D04 còn lỗi Markdown, D05 đạt ở mức static simulation theo handoff. Không audit lại toàn bộ repo, không viết lại 43 MD.

## Chỉnh nốt trước khi lưu tài liệu

1. `docs/tracking/KNOWN_GAPS.md`: đoạn “Mốc 05/12 cho dòng Email…” đang chen giữa các hàng bảng (sau Email Contact Center Inbox, trước Zalo LIVE). Di chuyển đoạn ra sau toàn bộ bảng để không làm vỡ bảng.
2. `docs/batches/INDEX.md` và Batch MD có lịch mới: phân biệt nguồn lịch hiện hành `KẾ HOẠCH 05–10.12` với nguồn lịch sử `KẾ HOẠCH 30.11–15.12`; dẫn nguồn hiện hành bằng link tab hoặc tham chiếu Registry, không thay ID/dòng lịch sử. `DECEMBER_05_10_DOCS_HANDOFF.md` cuối file còn trỏ diff v2; ghi rõ lịch sử hoặc bỏ tham chiếu v2 như artifact hiện hành, không tự ghi SHA của diff chứa chính nó.
3. `QA4_B22_FINAL_QA.md`: acceptance ghi rõ rà 32 FR, đo 6 SM theo tab ĐỐI CHIẾU BA · NGHIỆM THU; SM-06 là 100% valid test cases workflow automation theo BA, ghi tử số/mẫu số, không báo PASS nếu chưa chạy. Giữ 3–5 nhóm acceptance, không thêm feature sau freeze.
4. B02b: phân biệt gate bắt đầu FIX (đúng checkout, review record, B02 merge) với gate FINALIZE (review, migration có phép, fixture/role/manual). Không chặn việc sửa Round 3 chỉ vì browser/migration chưa chạy. B12 đã merge, dùng smoke/manual; không yêu cầu FINALIZE lại PR đã merge.
5. Sheets còn dòng B16 cột điều kiện “B03 ổn; có Email test” theo lịch sử. Owner đã duyệt checkpoint độc lập; cập nhật điều kiện trong MD, ghi rõ thay đổi tương ứng cần đồng bộ Sheets (task này không tự sửa Sheets). Mapping EXT-22/CC-06 đã duyệt; chỉ đóng gap mapping, giữ các gate khác nếu còn thiếu. B03/B16, B08b/B21 không chờ toàn batch đối tác ACCEPTED nếu checkpoint độc lập đã được duyệt và shared contract đủ.

## Owner approval — 05/12/2026

Owner đã xác nhận đồng ý toàn bộ mục 3 của review V3 (bao gồm phương án Lead Scoring). Cập nhật các quyết định dưới đây vào đặc tả hiện hành, Registry và SPEC_GAPS; không để chúng ở trạng thái đề xuất nữa.

| Phạm vi | Quyết định đã duyệt |
| --- | --- |
| B03 | Tuyền Sales/Activity và tích hợp API chung; Thư Chat/Calls/Email. |
| B16 | Email Inbox độc lập, không đợi toàn bộ B03; vẫn cần shared contract và mailbox QA phù hợp. |
| Email identity | Khớp email đáng tin cậy; mới tạo Lead, cũ link, mơ hồ review. |
| Email mapping | EXT-22 cho Email Template, CC-06 cho Quick Reply; EXT-24 giữ Website Lead. |
| B08b | Scoring 0–100: email 20, phone 20, nhu cầu 30, inbound interaction 30; ngưỡng mặc định 60, cấu hình được, Task đúng owner và không trùng. |
| B21 | Thư n8n/Telegram, Tuyền API nghiệp vụ CRM. |
| R3-04 | Checkpoint AI Agent tối thiểu trong B21, không phụ thuộc B13 mở rộng; nhân viên duyệt trước khi gửi. |
| B02b | Sửa Round 3 trước; migration Product QA phải được duyệt riêng. |

Các chi tiết kỹ thuật dưới đây là hướng triển khai và điều kiện cần xác minh, không phải bằng chứng đã triển khai hoặc nghiệm thu. Những tham số chưa nằm trong quyết định đã duyệt (default owner cụ thể, schema/event trigger chi tiết, QA credential, retention, AI provider/model/budget/timeout, quyền migration) vẫn giữ pending nếu chưa có căn cứ hoặc xác nhận riêng. Không mở gate toàn batch chỉ vì một mapping hoặc checkpoint đã được duyệt.

## Chi tiết áp dụng

- B03: Tuyền Sales/Activity và tích hợp shared API; Thư Chat/Calls/Email. Hai người xác minh danh sách file/API, quyền và test contract trước khi code; không tự đoán file. Phân loại Email History baseline; B16 xử lý incoming/reply, B03 xử lý projection.
- B16: duyệt checkpoint Inbox/Incoming độc lập. Exact email đã chuẩn hóa và có căn cứ đáng tin cậy; không suy từ tên/domain. Một hồ sơ hợp lệ và được phép thì link, nhiều hồ sơ hoặc thiếu căn cứ thì review, khách mới đủ điều kiện tạo một Lead. Reply giữ thread; spam/bounce/auto-reply không tự tạo Lead. Đề xuất owner fallback: ưu tiên người phụ trách hồ sơ hiện có, khách mới dùng default Sales owner cấu hình được; thiếu owner thì review, không auto-grant. Xác nhận rule cụ thể trước code. Mailbox QA riêng được phép, không dùng credential thật trong repo. EXT-24 là website Lead; EXT-22/CC-06 đã được owner duyệt tương ứng Email Template/Quick Reply; cập nhật mapping và giữ các điều kiện triển khai còn thiếu.
- B08b/B21: Tuyền CRM scoring/Task, Thư workflow n8n/Telegram; Tuyền tích hợp API CRM, Thư tích hợp workflow. Scoring MVP đã duyệt 0–100: email hợp lệ 20, phone hợp lệ 20, có nhu cầu rõ đã ghi nhận 30, tương tác inbound hợp lệ 30; ngưỡng 60, cấu hình được. Đây là quyết định thiết kế MVP của owner, không phải công thức do BA quy định. Đề xuất trigger theo thay đổi evidence liên quan; chỉ tạo một Task follow-up đang mở cho Lead/rule, retry không lặp; owner lấy business owner hợp lệ, thiếu owner đưa review. Xác nhận trigger, lifecycle Task và fallback trong contract trước code. Chốt schema/version, idempotency, signed auth, scope, retry/retention và QA endpoint trước code; không hard-code credential. Không mặc định phụ thuộc B08 pipeline.
- R3-04: checkpoint trong B21 (Tuyền nghiệp vụ AI, Thư workflow), B13 mở rộng riêng. Một kịch bản tư vấn dựa trên dữ liệu CRM được phép và tối thiểu cần thiết, nhân viên duyệt trước gửi. Chốt provider/model/key, budget, timeout và retention trước LIVE; nếu thiếu key chỉ kiểm mock/error, không nhận là AI LIVE. BA SCP-13 In Scope R3 nhưng ưu tiên thấp/optional; không chặn lõi nếu chưa đủ điều kiện.
- B02b: phê duyệt sửa 4 finding Round 3 không đồng nghĩa phê duyệt migrate. Backup, đúng isolated QA và source, plan rollback, xin duyệt riêng trước migrate Product Category; fixture lớn/role/manual theo handoff.

## Acceptance và HANDOFF

- Chỉ sửa tài liệu có liên quan trực tiếp đến các điểm trên. Ghi owner approval ngày 05/12 cho tám quyết định; đóng đúng gap đã giải quyết, giữ đề xuất/pending cho phần chưa duyệt. Không tự mở gate.
- Kiểm `git diff --check`, Markdown table, link/anchor và các lệnh bị ảnh hưởng; không audit lại toàn repo. Ghi rõ static vs runtime.
- Bảo toàn checkout, stash, working diff và checkpoint B02b. Không build/migrate/browser/Graphify rebuild hoặc tự commit/push/merge. Xuất diff tài liệu cuối, SHA256 và danh sách quyết định còn mở. Dừng HANDOFF; sau owner review mới commit/push một PR docs riêng.
