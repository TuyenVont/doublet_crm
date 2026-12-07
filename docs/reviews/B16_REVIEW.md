# FINALIZE · B16 Email Inbox và B19 Zalo OA LIVE

Ngày kiểm tra 2026-12-07 · Owner Thư · Worktree `/tmp/doublet-b16-worktree`

## Scope và trạng thái

- **B16 `CC-01`, `SCP-07`, tương thích `R2-04`** — Inbox/Incoming, nhận diện Email → Lead, exact CRM reference, Needs Review, chống trùng, thread, reply, phân quyền và shared projection B03. Code, focused QA và docs sync sẵn sàng cho PR review. Review của Thư và manual E2E còn pending.
- **B19 `R2-01–03`, `SCP-05`** — kiểm tra điều kiện môi trường QA. **LIVE BLOCKED**. Xem kết quả theo site và bằng chứng MOCK riêng trong [B19](../batches/B19_ZALO_OA_LIVE.md).
- Email UI nhúng B03, Template/Quick Reply và xử lý lỗi Quotation share permission thuộc các hạng mục riêng. Quyết định cần review là fallback Administrator khi cả owner mailbox và owner mặc định không hợp lệ. Đề xuất 05/12 đặt thư thiếu owner vào review. [B16 batch](../batches/B16_EMAIL_INBOX_QUICK_REPLIES.md) · [Contract cấu hình](../features/contact-center/EMAIL_INBOX_CONTRACT.md#bật-email-inbox-trên-site)

## Code và Git

| Hạng mục | Evidence |
| --- | --- |
| Branch / baseline | `feat/b16-email-inbox`. Fast-forward `7b02203c5e5503abf0aaec2b2ac7d6049353d80d` → `ecbb84bb7e277998266e672b5c91682d0d4ed295`, cùng SHA với `upstream/main` đã fetch. B02 #44, B03 #46 và B21 #50 đều nằm trong ancestry. |
| Tương thích | Thử ghép ba chiều và autostash áp dụng sạch cho `doublet_crm/hooks.py` và `frontend/src/router.js`. Hook n8n cho Lead và các route Deal/integration từ upstream cùng tồn tại với hook/email tab B16. Worktree B03 và checkout đang làm dở giữ nguyên. |
| Backend và schema | `email_inbound.py`, `email_inbox.py`, `email_inbox_schema.py`, hook Communication và suite `test_email_inbox.py`. Communication là nguồn lưu thư, có 4 Custom Field projection và Lead Source `Email`. |
| Frontend | `ContactCenterInbox.vue`, `components/Email/EmailInbox.vue` và router. Màn hình tham chiếu Inbox Zalo OA, tái sử dụng LayoutHeader, Button, Badge, EmailContent và AttachmentItem. |
| SHA-256 của diff code | `76a7959b80ef4293b2f5bf6ce6ccab5981a3099ef88d3a4954f14cb46d741a45`, `B16_CODE.diff`, 8 tệp so với `ecbb84b`. Full diff gồm code và docs có tệp SHA-256 riêng ngoài repo. |
| Trạng thái Git | Thay đổi code/docs ở worktree B16, chờ Thư review và commit. Nhánh `main`, B03, build assets, cache, log, cấu hình QA và secrets nằm ngoài diff B16. |

## Tests, database và browser

| Kiểm tra | Kết quả |
| --- | --- |
| Focused backend trên `ecbb84b` + diff code B16 | **PASS 8/8** trên Docker `qa-b16-inbox.localhost`. `bench --site qa-b16-inbox.localhost run-tests --app doublet_crm --skip-test-records --skip-before-tests --module doublet_crm.doublet_crm.doctype.doublet_lead.test_email_inbox`. Có ca Administrator, Sales owner, Sales khác owner, Sales thuộc mailbox, Sales Manager và Guest. |
| Production build sau sync | **PASS** `yarn build` với Yarn 1.22.22, 2.504 modules, Vite build 2m03s. Còn cảnh báo chunk lớn. Build dùng bản sao frontend, deps hiện có, asset nằm ngoài diff. |
| Database sau sync | **PASS** `bench --site qa-b16-inbox.localhost migrate` trong Docker cô lập, gồm schema sync và after-migrate hook B16. Migration tạo hoặc cập nhật 4 Custom Field và seed Email Lead Source. Migration chỉ chạy trên site B16 QA. |
| Redis, concurrency và HTTP trên lượt B16 trước sync | **PASS HISTORICAL** trên QA B16 tại baseline `7b02203` + diff B16. Job xuất hiện sau commit và worker `short` xử lý Lead. Hai kết nối đồng thời giữ đúng một Communication cho Message-ID trùng và một Lead cho hai thư khác nhau cùng người gửi. HTTP thực cho Guest trả 403 ở list/detail/reply. Các smoke test độc lập này **NOT RUN** lại sau sync. |
| Quotation Email share permission | **FAIL HISTORICAL** — 7/8 tại baseline `7b02203` và B16 trước sync, cùng fail `test_record_histories_follow_saved_links_and_isolate_same_customer_deals` ở scope User chỉ được share. Lượt này **NOT RUN** lại suite Quotation Email, giữ issue riêng. |
| Desktop/mobile và Email projection nhúng B03 | **NOT TESTED**. Chờ manual trên đúng revision và theo role matrix. |
| IMAP/SMTP và QUO-00002 trên mailbox thử | **NOT RUN**. Fixture MIME kiểm parser và Email Queue trên QA cô lập. Cần mailbox được phép để xác minh provider delivery và vòng nhận reply. |
| Zalo OA LIVE | **BLOCKED** vì thiếu App ID/Secret/OA token trong các nguồn cấu hình QA đã kiểm tra. Provider/webhook/refresh/send/receive **NOT RUN**. |
| Graphify query | **NOT RUN** — checkout có graph và môi trường thiếu executable `graphify`. So sánh Git và đọc source ở các file liên quan. |

## Checklist evidence

| ID | Evidence và điều kiện còn chờ |
| --- | --- |
| `CC-01`, `SCP-07` | Suite B16 8/8 xác minh nhận diện, tạo/link Lead, Deal/Contact, review, replay, lọc thư, threading, MIME reply và quyền. Browser và mailbox thật chờ manual. |
| `R2-04` | B16 dùng chung Communication và giữ exact references. [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md) ghi bước kiểm QUO-00002, còn NOT RUN. |
| `R2-01`, `R2-02`, `R2-03`, `SCP-05` | Bằng chứng MOCK lịch sử ở review B03/T01. LIVE BLOCKED vì chưa có credential/OA được phép. [B19](../batches/B19_ZALO_OA_LIVE.md) |
| `HIST-01/02/05` | API có evidence exact scope và permission. B03 tích hợp Email projection và chạy browser/attachment E2E theo [Cross-module acceptance](../testing/CROSS_MODULE_ACCEPTANCE.md#customer-history-continuity). |

## Documents và việc cuối trước PR

- Điểm vào [Email feature](../features/contact-center/EMAIL.md) và [contract kỹ thuật](../features/contact-center/EMAIL_INBOX_CONTRACT.md). Đồng bộ [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [BF-01](../architecture/BUSINESS_FLOW_CONTRACT.md), [B03 handoff](../batches/B03_CUSTOMER_HISTORY.md), [Feature Status](../tracking/FEATURE_STATUS.md) và [CURRENT_TASK](../CURRENT_TASK.md).
- Thư review full diff và quyết định fallback Administrator. Trên desktop và màn hình hẹp, dùng Sales owner, Sales khác owner và Sales Manager để thử filter All/Linked/Needs Review, mở chuỗi, mở hồ sơ, quay lại Inbox, xem tài liệu đính kèm đúng quyền và reply. Kiểm tab Zalo OA và deep link cũ.
- Dùng mailbox QA được phép gửi mới, pull lại, reply từ Gmail/Outlook và kiểm `In-Reply-To`/`References`, một Communication và một Lead khi thích hợp, cùng hồ sơ/thread qua hai lượt. Xác minh lại QUO-00002. Ghi kết quả hoặc quyết định hoãn trước khi đánh dấu ACCEPTED.
- Sau review, Thư commit các tệp trong full diff ngay ở worktree B16, push `feat/b16-email-inbox` và mở PR vào `main`. Đính kèm SHA-256 của full diff. B19 tiếp tục BLOCKED cho đến khi OA LIVE được phép và credential sẵn sàng.
