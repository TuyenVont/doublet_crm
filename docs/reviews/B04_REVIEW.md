# B04 — Review T02a Recovery

- Phạm vi được duyệt là đổi một nhãn trong [Calls & Activities](../batches/B04_CALLS_ACTIVITIES.md). Owner và người xác nhận review/manual là Thư, ngày 02/12/2026.
- Baseline GitHub main `9efacf4ec4b656d659ec5756b17149807849b92b`, branch `fix/call-customer-context`. Diff nghiệp vụ chỉ gồm `frontend/src/components/Calls/CallLogDetails.vue`.
- Component blob `36ce053b6e3a1599b32cebe4abb4241668cf3e25`. SHA-256 của `git diff --no-ext-diff --binary HEAD -- frontend/src/components/Calls/CallLogDetails.vue` là `0361dd83649cd8b4fc4764bcb54d779c9ef465bafee3f7488d9897d8c6df825b`.

| Hạng mục | Kết quả |
| --- | --- |
| Review thay đổi | **ACCEPTED**. Thư duyệt diff đổi `Customer type` thành `Linked record type`. |
| Tự động | **PASS**. Kiểm source một dòng và hai shared route, 9/9 focused frontend, production build Vite, kiểm chunk và preview HTTP. |
| Browser manual | **PASS 4/4**, do Thư xác nhận trên preview QA `127.0.0.1:18084` với fixture tổng hợp. Calls × Lead, Calls × Contact, Call Logs × Lead, Call Logs × Contact. |
| Frappe runtime mới, role matrix, LIVE | **NOT RUN** trong lần Recovery. T02a lịch sử và QA0 có bằng chứng riêng theo từng revision. |

Thay đổi được chốt trong phạm vi nhãn UI. Điều kiện `log.can_link`, hai lựa chọn Lead/Contact, schema và quyền giữ theo baseline. Các acceptance rộng hơn của B04, quyền Sales lưu Notes và Company/Deal theo các gate riêng. Bản phục vụ site chính vẫn theo evidence QA0.

[Bằng chứng và lệnh xác minh](../testing/T02A_ACCEPTANCE_EVIDENCE.md#b04-recovery) · [QA0](../batches/QA0_BASELINE_QA.md)

## Handoff sau PR #42 · 02/12/2026

- Baseline `7b02203c5e5503abf0aaec2b2ac7d6049353d80d`, branch `fix/call-customer-context`. Diff component vẫn khớp SHA-256 đã duyệt ở trên. Phạm vi mới chờ review gồm hai file test, `test_contact_center_calls.py` và `test_doublet_call_ai_summary.py`. Implementation diff SHA-256 `bbb4eed54449beab1b11bf0711a303c507c2ef901c3064fde97720a0a7743e70`.
- PR #42 thêm DocPerm Sales cho Lead và scope owner/share/Conversation cho CRM. Test phản ánh quyền Sales Manager đọc Lead, fixture Contact đã được cấp quyền, transfer callback từ chối khi hồ sơ ngoài quyền rồi giữ đúng Task sau khi được phép. Test AI Note xác minh Sales đọc được Contact trước khi API từ chối quyền Notes. B04 giữ chính sách Notes, schema và API hiện có.
- **PASS** so hash diff Recovery, `git diff --check`, compile hai file test trong bản sao và `npm run build` trên `7b02203` + B04. Build có nhãn trong chunk `CallLogDetails-Cf3Fl8cc.js`; hash chunk `1a9d1484b38401c4ec31e02242e250bd8ed3bdb01f54f03060b82dee56a7a196`. Evidence 9/9 và 4/4 dùng lại cho nhãn Recovery. **NOT RUN** focused backend, manual role/callback/AI save sau tích hợp, LIVE. Các volume DB QA cũ còn hiện diện nhưng thiếu bench/site config và files tương ứng để chạy kiểm thử.
- Chờ review/manual của Thư và phê duyệt QA. Handoff tại `~/frappe-crm/handoffs/2026-12-02-b04-qa0`. Bản build tham chiếu Calls và Call Logs, sử dụng component `CallLogDetails.vue` và `FormControl` hiện có.

## Runtime QA sau PR #42 · 02/12/2026

- QA qa-pr42.localhost:18085 đã restore/migrate, Frappe 2e9ecdc. Baseline 7b02203. Candidate + scoped test B04 **PASS 7/7 Calls**, **PASS 4/4 AI Note** với Frappe bench_helper, allow_tests trên QA, --skip-test-records và --skip-before-tests. Các case actual gồm callback idempotency, transfer khi assignee không có permission, relink, quyền đọc Lead/Contact, demo-only và Note provenance/write scope.
- Hai fixture AI trước đó dùng tên manifest giống file DEMO restore. QA dùng backup khôi phục manifest đúng byte. Diff thêm cách đặt tên theo từng test. Lượt kiểm AI cuối không thay đổi tệp fixture cũ. Snapshot QA sau test khớp 13 bảng và hai bộ tệp với trước test. Implementation SHA-256 b460783d487444a5504533448dcc5f16a14d541a89fbd9d16f5ae2fe7e5e999d.
- Diff CallLogDetails.vue vẫn khớp hash Recovery. Frontend đã build và PASS 9/9, manual nhãn **PASS 4/4** dùng lại. Runtime manual browser theo role, callback, AI Note **NOT RUN**. Chờ Thư review diff và xác nhận bằng chứng manual mới. Không đổi quyền hoặc schema. Lệnh, log và checklist manual tại ~/frappe-crm/handoffs/2026-12-02-b04-qa0.

## Manual evidence và scoped review cuối · 02/12/2026

- Thư xác nhận trên qa-pr42.localhost:18085 rằng selector hiển thị Lead/Contact, mở lại đúng Callback Task cùng thông tin khách hàng/người phụ trách, và các phiên Administrator, Sales Manager, Sales 1, Sales 2 đều PASS. Sales 1 đọc được dữ liệu được giao, Sales 2 bị từ chối cùng dữ liệu.
- Asset Calls đang phục vụ trên main 7b02203 vẫn mang Customer type. Xác nhận mới áp dụng cho lựa chọn Lead/Contact. Nhãn Linked record type có manual Recovery PASS 4/4 trên bundle B04, checksum và hash component diff cũ vẫn khớp. Hai kết quả giữ theo đúng build.
- Evidence Callback Task focused PASS 7/7 và AI Note PASS 4/4 backend giữ hiệu lực. Báo cáo mới chưa nêu riêng manual phát WAV hoặc lưu/deny Note. Implementation SHA-256 b460783d487444a5504533448dcc5f16a14d541a89fbd9d16f5ae2fe7e5e999d.
- REVIEW PENDING cho scoped diff cuối b04-pr42-manual-review.diff trong ~/frappe-crm/handoffs/2026-12-02-b04-qa0. FINALIZE, commit và Draft PR theo phê duyệt tiếp theo.

## Preview và handoff review độc lập · 02/12/2026

- Candidate tích hợp trên qa-pr42.localhost:18085 là main 7b02203 + implementation SHA-256 b460783d487444a5504533448dcc5f16a14d541a89fbd9d16f5ae2fe7e5e999d. Bundle khớp checksum và 63 tệp. Hash HTTP entrypoint assets và CallLogDetails-Cf3Fl8cc.js đạt, nhãn hiện diện trong chunk. Backend chỉ đọc xác nhận selector khả dụng và Administrator có thể lưu Note DEMO hiện có.
- Manual nhãn tích hợp, WAV và lưu/mở lại đúng Note **NOT RUN** cho đến khi Thư xác nhận. Backend Calls 7/7, AI Note 4/4, role 4/4 và Console 6/6 đã xác nhận trong phạm vi trước, được giữ theo từng bộ evidence.
- REVIEW PENDING. Diff b04-pr42-preview-review.diff và hướng dẫn B04_FINAL_MANUAL.md nằm ở ~/frappe-crm/handoffs/2026-12-02-b04-qa0. Sales Note policy và schema giữ nguyên. Commit/push/Draft PR sau review/manual và phê duyệt.

## Manual tích hợp PASS · Handoff review cuối · 02/12/2026

- **MANUAL PASS 3/3**, Thư xác nhận trực tiếp trên qa-pr42.localhost:18085 với Administrator và bundle b04-7b02203: Linked record type, phát WAV DEMO, lưu/mở lại đúng Note. Kiểm chỉ đọc sau manual cho thấy cả Incoming và Outgoing đều có một Note theo source_call_log và khớp hồ sơ liên kết.
- **PASS giữ nguyên**: Calls 7/7, AI Note 4/4, frontend 9/9, manual Recovery 4/4, Callback Task và bốn role manual. B04 chỉ thay nhãn và fixture test, quyền Sales Notes và schema giữ nguyên.
- **REVIEW PENDING**: implementation SHA-256 b460783d487444a5504533448dcc5f16a14d541a89fbd9d16f5ae2fe7e5e999d. Scoped diff cuối b04-pr42-final-review.diff gồm source/test và evidence. Generated assets nằm ở bundle có checksum. Chờ reviewer chấp thuận trước FINALIZE, commit/push/Draft PR.

## FINALIZE / ACCEPTED · 02/12/2026

Thư đã review, duyệt scoped diff cuối SHA-256 5180481793630e30f3431d9516fa2ba6911556dde1ba0458b05dc49ab7d8a3fd và phê duyệt đưa B04 vào Draft PR. Implementation SHA-256 b460783d487444a5504533448dcc5f16a14d541a89fbd9d16f5ae2fe7e5e999d giữ nguyên trên baseline 7b02203. Đồng bộ tài liệu nghiệm thu tách khỏi thay đổi nghiệp vụ.

| Gate | Evidence được chấp nhận |
| --- | --- |
| Linked record type | Recover 4/4 và manual bundle B04 **PASS** trên QA :18085. |
| Callback và relink | Calls backend **PASS 7/7**, mở lại đúng Callback Task và thông tin assignee/customer **PASS** manual. |
| AI DEMO và Note | Backend **PASS 4/4**, Administrator phát WAV, review Next Steps, lưu và mở lại đúng Note **PASS** manual. Kiểm lại provenance chỉ đọc **PASS**. |
| Quyền | Bốn role **PASS 4/4** manual. Vẫn áp dụng Note DocPerm hiện tại. |

SIP/PBX và provider LIVE **NOT RUN**, thuộc phạm vi nghiệm thu riêng. Production cutover chờ phê duyệt riêng.

## B04 + B02 · Manual PASS 4/4 · 03/12/2026

Thư xác nhận **PASS 4/4** trên qa-pr42.localhost:18085, release b04-b02-9bc6cec.I3JrUGhL. Tree được nghiệm thu 9bc6cecb204509a3e43c29d225fdf95474b36b2e. Main 4fd41de6177f53ba2d966be377a9dfeef7c74cfd, HEAD PR #43 fc0714ddcf407bd53fb226b248a765621a90f608.

| Case | Kết quả Thư xác nhận |
| --- | --- |
| B04-01 · Linked record type | **PASS** |
| B04-02 · Callback Task | **PASS** |
| B04-03 · AI Call Assistant | **PASS** |
| B04-04 · Tương thích B02 | **PASS** |

Thư không ghi nhận lỗi trong lượt manual. Scoped diff đã test khớp SHA-256 f2914d662e5c66d2f55df225091fff096c0f7ad41305c10ae1ed48e40da5020e. Áp diff lên main tái tạo chính xác tree 9bc6cec. Đối chiếu 509 blob thuộc backend, frontend source/tests và cấu hình build với release QA đều đạt. Các asset sinh từ build có evidence hash riêng.

Giữ Calls 7/7, conversion/transfer permission 1/1, frontend 3/3 file, Vite build và HTTP asset 3/3 trên candidate. AI Note 4/4, frontend B04 9/9, role matrix và manual 3/3 ngày 02/12 giữ theo revision cũ. Review diff tích hợp và cập nhật PR #43 chờ phê duyệt theo revision. Gate QA0 cutover theo dõi riêng.
