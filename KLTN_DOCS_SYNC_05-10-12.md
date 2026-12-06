# KLTN — Đồng bộ đặc tả và kế hoạch DoubleT CRM

**Ngày đối chiếu:** 05/12/2026  
**Loại công việc:** DOCS ONLY · REVIEW → HANDOFF  
**Model đề xuất:** GPT-6.2 · Reasoning Medium  
**Đích:** Sau khi gói tài liệu được review và đồng bộ cho hai thành viên, chỉ cần gọi `Triển khai <ID>`, `Tiếp tục <ID>`, `Sửa <ID>`, `Trạng thái <ID>`, `Kiểm tra <ID>`, `Hướng dẫn test <ID>` hoặc `Finalize <ID>` theo AGENTS.md và doublet-workflow.

## 1. Nguồn và nguyên tắc

Đây là brief đồng bộ tài liệu, không phải lệnh triển khai các batch nghiệp vụ. Áp dụng `AGENTS.md`, `.agents/skills/doublet-workflow/SKILL.md` và `docs/batches/SOURCE_POLICY.md`.

- [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit): [Kế hoạch 05–10.12](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit?gid=5122026#gid=5122026), [Chạy theo batch](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit?gid=30112026#gid=30112026), [Checklist tổng](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit?gid=26111501#gid=26111501), [Đối chiếu BA · Nghiệm thu](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit?gid=5122027#gid=5122027).
- [Business Analysis](https://docs.google.com/document/d/1IPRLUn5CxTJ_YatFGTu7WtOP4dk3hZ8_/edit) và đề cương KLTN: giữ nguyên FR/SM, scope và mốc; không sửa tài liệu gốc. Đặc biệt BA 8.3 và các tích hợp n8n/AI.
- [Repository](https://github.com/TuyenVont/doublet_crm): đối chiếu Registry, SPEC_GAPS, Batch MD, source và evidence thật. Không dùng SHA lịch sử như baseline cố định.
- Bảng lịch ở mục 3 được đối chiếu trực tiếp tab kế hoạch A1:G24 và tab batch ngày 05/12. Các thông tin Round 2/3 ở mục 4 lấy từ handoff và review đã trao đổi, không phải kết quả runtime độc lập. Nếu không truy cập được Sheets, dùng brief này làm snapshot và ghi giới hạn; nếu có mâu thuẫn mới, báo owner, không tự sửa policy.
- Phân biệt AS-IS, TO-BE, quyết định đã duyệt, gap chưa duyệt, dependency/spec gate và trạng thái runtime. Giữ mã batch, feature ID, FR, SM; không tự map ID hoặc tạo mã mới. `MERGED` không đồng nghĩa `ACCEPTED`; MOCK không đồng nghĩa LIVE.

## 2. Bảo toàn checkout

1.  Kiểm Git status, branch, HEAD, origin/main, worktree và checkpoint. Giữ nguyên toàn bộ local changes B02b, stash backup, checkpoint B12 và evidence cũ.
2.  Đề xuất branch/worktree docs-only `docs/align-december-plan` từ main đã xác minh. Chỉ tạo nếu an toàn và được phép theo AGENTS; không switch/reset/stash/clean checkout đang dirty. Nếu không thể tách an toàn, dừng báo blocker.
3.  Không trộn diff nghiệp vụ B02b với tài liệu. Brief này là đầu vào ngoài repo, không cần commit vào gói docs.
4.  Đọc Graphify root/frontend trước khi truy source hoặc quan hệ chưa biết; dùng query thật theo skill, chỉ mở source cần thiết. Nếu graph thiếu hoặc không dùng được, ghi fallback theo quy trình. Không quét lại toàn repo.

## 3. Kế hoạch 05–10/12 (snapshot đã đối chiếu Sheets)

Dependency và acceptance ưu tiên hơn ngày. Không triển khai lại phần đã đạt. B02b đang thực hiện từ 04/12, xử lý blocker/review trước khi mở batch khác trên cùng worktree; 09–10/12 chủ yếu hồi quy.

### Tuyền — CRM, bán hàng, WooCommerce, AI

| Ngày     | Batch / luồng            | Kết quả cần đạt                                                                                      | Lệnh điều phối                                                                 |
|----------|--------------------------|------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| 05/12    | B02b đang dở; B12 manual | Bảo toàn diff, xử lý finding/gate B02b; smoke \#47 và wizard, catalog/ảnh, identity, retry, snapshot | `Trạng thái B02b`; `Sửa B02b` sau review; `Kiểm tra B12`; `Hướng dẫn test B12` |
| 05–06/12 | B03 Sales/Activity       | Contact/Company có lịch sử đúng quyền; Deal không lẫn hồ sơ; thống nhất ownership với Thư            | `Trạng thái B03`; `Triển khai B03` hoặc `Tiếp tục B03` khi đủ gate             |
| 06/12    | QA2; chuẩn bị B08b/B21   | Cài sạch/migration rehearsal trên QA có phép, backup; chốt API/scoring/Task                          | `Hướng dẫn test QA2`; `Trạng thái B08b`; `Trạng thái B21`                      |
| 07/12    | B08b phối hợp B21        | n8n scoring/giao Task; ca đạt, không đạt, lặp; log                                                   | `Trạng thái B08b`; `Triển khai B08b` khi đủ spec                               |
| 08/12    | R3-04 AI Agent n8n       | Một workflow gợi ý tư vấn có người duyệt; kiểm lỗi, quyền, provider                                  | `Trạng thái B13`; `Trạng thái B21`; chưa gọi triển khai khi chưa chốt scope    |
| 09/12    | B02b hồi quy             | Lookup dữ liệu lớn, guided form, role, responsive; migration Product nếu được duyệt                  | `Trạng thái B02b`; `Hướng dẫn test B02b`; `Sửa B02b` nếu có finding            |
| 10/12    | QA1                      | Liên thông CRM, WooCommerce, n8n/AI; ghi SHA, role, MOCK/LIVE                                        | `Hướng dẫn test QA1`                                                           |

### Thư — Email, Zalo, Contact Center, n8n

| Ngày  | Batch / luồng                      | Kết quả cần đạt                                                                      | Lệnh điều phối                                                                                          |
|-------|------------------------------------|--------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------|
| 05/12 | B16; điều kiện B19                 | Reply báo giá xuất hiện đúng một lần; rule email; xác định OA được phép              | `Trạng thái B16`; `Trạng thái B19`                                                                      |
| 06/12 | B16                                | Email Inbox, thread, nhận diện Lead, chống trùng và quyền; bàn giao contract B03     | `Triển khai B16` hoặc `Tiếp tục B16` khi đủ gate                                                        |
| 07/12 | B21                                | Workflow QA n8n/Telegram, auth, log, retry; phối hợp scoring                         | `Trạng thái B21`; `Triển khai B21` khi đủ gate                                                          |
| 08/12 | B05b; B19                          | Reconnect/quyền; OA LIVE nếu có tài khoản; nếu thiếu thì ghi BLOCKED và củng cố MOCK | `Kiểm tra B05b`; `Trạng thái B19`; `Triển khai B19` khi đủ gate                                         |
| 09/12 | UI B16/B05b/B04; B18; khảo sát B20 | Chat/Email/Calls dễ dùng, KPI/CSV đúng role, callback; điều kiện FusionPBX           | `Kiểm tra B16`; `Kiểm tra B05b`; `Kiểm tra B04`; `Kiểm tra B18`; `Hướng dẫn test B04`; `Trạng thái B20` |
| 10/12 | QA1; B21 retest                    | Email/Zalo/Calls/n8n/Telegram liên thông; quyền, log, lỗi/lặp                        | `Hướng dẫn test QA1`                                                                                    |

### Cả nhóm và mốc sau 10/12

- 10/12: UI chung, Chrome 100%/360px, ưu tiên Quotation/Order, rà 32 FR và chuẩn bị đo 6 SM; thống nhất scope demo, smoke main, danh sách PASS/FAIL/NOT RUN/BLOCKED.
- 11/12: QA3 code freeze; sau freeze không thêm feature.
- 11–20/12: QA4 + B22, kiểm thử và đo SM, sửa blocker.
- 21–26/12: DOC, hoàn thiện báo cáo, sơ đồ, hướng dẫn, demo; có thể chuẩn bị sớm.
- B06/B07/B08/B09/B10/B11/B13 mở rộng/B14/B15/B17/B18b: dự phòng theo tab batch, chỉ làm khi scope chính và UI blocker đạt, đủ spec/dependency và còn thời gian trước freeze. Không xóa backlog, không tự chuyển batch khi BLOCKED. B20 khảo sát là Future, LIVE có điều kiện.
- QA/DOC là điều phối và hướng dẫn kiểm thử, không tự chuyển thành coding batch hoặc cấp quyền mutation.

## 4. Quyết định và acceptance cần đồng bộ vào Batch MD

### B02b — Navigation & Sales regression / UI UX (Tuyền)

**Đã duyệt hướng:**

- Searchable Lookup cho Contact, Company, Lead, Deal, Product, User, Price List, Template và các tham chiếu nghiệp vụ phù hợp. Server-side search, 20–30 kết quả/trang, debounce, pagination, stale response guard, giữ selected record, kiểm quyền backend; không tải toàn bộ danh sách rồi lọc client.
- Guided Form cho Deal/Quotation/Order: loại khách → khách/đại diện → Deal nếu phù hợp → sản phẩm/giá → kiểm tra/lưu; hướng dẫn điều kiện trường phụ thuộc, không âm thầm ghi đè khách, nguồn hoặc snapshot.
- Thống nhất Button/Dialog, điều hướng, trạng thái loading/empty/error, responsive, keyboard, hiển thị tên nghiệp vụ thay ID kỹ thuật mặc định. Giữ 17 finding ban đầu và scope regression; phối hợp component chung với Thư.

**Evidence hiện tại (handoff local, chưa merge):** baseline `ea1832b`; branch `feat/b02b-ui-ux`; Round 2 full scoped diff 29 file, `/tmp/b02b-r2-full-review-final.diff`, SHA256 `7933bc1425f05e0072a72a00e3f1e69e3cc23cd0840401902118f7c55db8d103`. Frontend focused 4/4 file PASS, build PASS theo Codex; backend còn FAIL Email History và Product Category (metadata QA chưa migrate). Fixture lớn, role QA, browser NOT RUN. Không nâng quá IMPLEMENTED / REVIEW_PENDING. Giữ `docs/reviews/B02B_UI_HANDOFF.md` và `docs/CURRENT_TASK.md` ở checkout gốc; nếu không truy cập được local evidence, ghi là báo cáo chưa xác minh tại worktree tài liệu.

**Round 3 findings đã review (chỉ ghi vào review/MD, không sửa code trong task này):**

- R2-F01 P1: `Link.vue`/`Autocomplete.vue` giới hạn maxOptions/slice làm Load more không hiển thị các trang tiếp theo.
- R2-F02 P1: Quotation lookup Deal doanh nghiệp thiếu điều kiện Contact đại diện, có thể ghi đè Contact; validate context backend trước áp dụng Deal.
- R2-F03 P2: Email Contact pagination cần cursor/next_start theo offset backend, không tính theo số kết quả sau lọc email.
- R2-F04 P2: cần test hành vi component thật (Load more, đổi query/context, response đến muộn), không chỉ helper.

**Acceptance (5 nhóm):**

1.  Tìm Contact ngoài 500/1.000 bản ghi, Company \>200 đại diện; Load more trang 2/3, không lặp/bỏ sót, đổi query/context không trộn dữ liệu; Email Contact pagination đúng.
2.  Deal/Quotation/Order giữ đúng Contact/Company/Deal, không ghi đè nguồn; guided form rõ thứ tự; giá, discount, snapshot và trạng thái không regression.
3.  Role Sales/Manager và quyền backend đúng; không lộ hồ sơ; điều hướng, dialog, lỗi, keyboard, Chrome 100% và 360px sử dụng được.
4.  17 findings + R2/R3 được đối chiếu; focused regression tests và build PASS; Product Category optional phải backup/migrate QA đúng source có phép rồi chạy Product backend test. Phân loại Email History bằng baseline trước khi chuyển B03.
5.  Có review và manual evidence trên cùng revision; chỉ FINALIZE khi đủ gate hoặc owner duyệt hoãn mục không chặn; không đánh PASS cho ca chưa chạy.

**Còn mở:** migration approval riêng, fixture/role/browser, review R3, phân loại lỗi Email History. Không tự migrate hay sửa B03 trong task tài liệu.

### B12 — WooCommerce Customer & Order (Tuyền)

Đã merge \#47 → main `ea1832b` (head `e3ffb589`); theo handoff R08 backend 75/75, frontend 19/19, QA migrate/build PASS. Chưa xác nhận smoke main hoặc toàn bộ manual R08. Không triển khai lại từ đầu.

Acceptance còn cần: (1) wizard/Verified delivery/rotation; (2) catalog Apply/lặp, SKU/variant, ảnh đại diện, giữ giá; (3) identity Link/Keep Separate, owner và quyền; (4) đơn đúng khách, nguồn/status/snapshot, retry chống trùng; (5) smoke main và evidence manual. Giữ policy B12 đã duyệt 03/12 và mapping R2-05/R2-06 theo spec; đối chiếu R2-07/FR-13–16 theo BA, không tự đổi ID.

### B03 — Customer History (Tuyền + Thư)

**Đã duyệt:** Contact/Company là lịch sử tổng thể theo quyền; Deal chỉ dữ liệu thuộc Deal tương ứng. Tuyền Sales/Activity; Thư Chat/Calls/Email. Dùng projection từ source records, không nhân bản. Chat/Calls đã merge \#46, manual 6/6 và backend 4/4 theo handoff; review độc lập bản sửa cuối được owner miễn, không ghi REVIEW PASS. Sales/Activity/shared API còn gate riêng.

Acceptance: (1) Contact/Company hiện Deal/Quotation/Order/Activity đúng quyền và mở đúng nguồn; (2) Chat/Calls/Email trước/sau conversion liên tục, không trùng; (3) hai Deal cùng Lead không lẫn lịch sử; (4) list/detail/attachment dùng cùng permission population, thiếu dữ liệu không coi là zero; (5) kiểm Email History projection và E2E/role theo contract đã thống nhất.

**Còn mở:** file ownership cụ thể, shared API contract, người tích hợp; xác minh baseline lỗi Email History. Không sửa cùng file song song.

### B16 — Email Inbox & Quick Replies (Thư)

**Đã duyệt:** khách mới đủ định danh tạo Lead nguồn Email; khách cũ liên kết hồ sơ hiện có; mơ hồ/trùng đưa vào hàng chờ xác nhận; loại spam/bounce/auto-reply. Dùng Communication, giữ thread, chống trùng; ưu tiên Inbox/Incoming trước template. Reply QUO-00002 đã tới Gmail nhưng chưa vào Communication QA theo evidence 03/12; root cause chưa xác định.

Acceptance: (1) Reply QUO-00002 xuất hiện đúng một lần, đúng thread/hồ sơ; (2) email chủ động khách mới tạo một Lead, khách cũ link đúng, retry/concurrent không trùng; (3) ambiguous/spam/bounce/auto-reply không tự tạo/gắn sai; (4) role, recipient, mailbox QA và thread đúng; (5) template/quick reply chỉ khi mapping/policy được duyệt.

**Còn mở:** default owner/fallback, rule identity chi tiết, mailbox test được phép, B03 dependency và điều kiện tách Inbox độc lập; EXT-24/EXT-22/CC-06 mapping chưa duyệt. Không tự mở toàn bộ BLOCKED_SPEC.

### B08b — Lead Scoring → Task (Tuyền)

**Đã duyệt:** scoring theo thông tin và tương tác Lead, ngưỡng cấu hình, Task đúng owner và chống trùng. Phối hợp B21 để có workflow n8n thật theo R3-02/SM-06; scoring nội bộ không thay thế n8n. Không buộc multi-pipeline nếu không có dependency thực tế.

Acceptance: (1) input hợp lệ và rule đã duyệt cho kết quả scoring đúng; (2) đạt ngưỡng tạo Task đúng owner/reference, không đạt không tạo; (3) retry/cập nhật không trùng Task; (4) quyền, validation, log và workflow n8n QA có evidence.

**Còn mở:** weights, threshold, trigger, owner fallback, Task/API contract, dependency B08 nếu thực sự cần. Không hard-code hoặc tự chọn tham số.

### B21 — n8n, Telegram & Webhook monitoring (Thư; phối hợp Tuyền)

**Đã duyệt hướng:** ba luồng ưu tiên scoring, tạo/giao Task, Telegram. Tuyền phụ trách nghiệp vụ scoring/Task; Thư phụ trách tích hợp workflow n8n/Telegram. Signed webhook, scoped API, event schema/version, idempotency, execution log, retry, loop guard, bảo vệ credential. Đồng bộ WF-10 và contract liên quan; không sửa Frappe core.

Acceptance: (1) event Lead đúng schema, auth và idempotency; (2) workflow scoring/Task/Telegram chạy đúng ca QA được phép; (3) log attempt/status, retry không tạo lặp/loop; (4) quyền API tối thiểu, secret không lộ, không gửi dữ liệu ngoài scope; (5) evidence workflow và ca lỗi/lặp, phân biệt MOCK/LIVE.

**Còn mở:** event/API contract, file ownership, retry/retention, endpoint được phép, credential và môi trường QA. Không tự sinh contract hoặc mở LIVE gate.

### R3-04 — AI Agent qua n8n (Tuyền; B13/B21 cần chốt phạm vi)

**Đã duyệt hướng:** một AI Agent tối thiểu qua n8n hỗ trợ tư vấn khách hàng; gợi ý để nhân viên duyệt trước khi gửi. Không dùng Call AI Summary hoặc AI Reporting nội bộ thay thế. B13 hiện là AI Reporting/Deal/Chat mở rộng, chưa đủ scope n8n; đề xuất checkpoint riêng trong batch phù hợp, không tự tạo ID hay gọi triển khai B13 thay R3-04.

Acceptance dự kiến để owner duyệt: (1) workflow n8n có input thử và gợi ý đúng context; (2) người dùng duyệt trước khi gửi, không tự gửi; (3) dữ liệu đúng quyền, không lộ secret; (4) provider lỗi/timeout/budget có xử lý và log; (5) evidence workflow và giới hạn.

**Còn mở:** batch/checkpoint ownership, model/provider, key được phép, budget, timeout, dữ liệu gửi, retention, tiêu chí cụ thể. Giữ gate chưa đủ spec.

### Contact Center UI và các tích hợp khác

- Thư chuẩn hóa UI Chat/Email/Calls/Reports theo UI_DESIGN_STANDARD; dùng batch gốc B04/B05b/B16/B18 theo finding thực tế. Kiểm filter, queue/status, action/transfer, lỗi, role, viewport hẹp. Phối hợp Tuyền nếu sửa lookup/dialog chung; không mở B17 chỉ để chỉnh UI.
- B19: OA LIVE chỉ khi B05b scope cần thiết đạt và có OA được phép. Thiếu tài khoản thì BLOCKED, giữ MOCK riêng.
- B20: FusionPBX thuộc Future SCP-12, khảo sát 09/12, LIVE nếu đủ điều kiện; không chặn MVP lõi.
- B18: đối chiếu báo cáo/KPI/CSV và drill-down theo role; chỉ triển khai phần spec khi data ổn. SLA/CSAT mở rộng giữ gate B17/B18b.

## 5. Phạm vi cập nhật tài liệu

| File / nhóm file                                                                                                      | Việc cần làm                                                                                                                                             |
|-----------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| `docs/batches/INDEX.md`                                                                                               | Cập nhật nguồn, lịch, owner, dependency, gate; phân biệt lịch dự phòng và chính. Giữ mã gốc.                                                             |
| `docs/batches/SPEC_GAPS.md`                                                                                           | Ghi quyết định đã duyệt, phần còn mở, evidence và điều kiện đóng từng gap; không tự đổi mapping.                                                         |
| Batch MD theo INDEX                                                                                                   | Đồng bộ mốc/nguồn/scope/acceptance của batch bị ảnh hưởng, đặc biệt B02b, B12, B03, B16, B08b, B21, B13, B04/B05b/B18/B19/B20, QA/DOC và batch dự phòng. |
| `docs/batches/TEAM_ROLLOUT.md`                                                                                        | Đồng bộ phân công, worktree, review/merge và lệnh ngắn; không ghi đè checkpoint local.                                                                   |
| `docs/architecture/UI_DESIGN_STANDARD.md`                                                                             | Bổ sung chuẩn lookup dữ liệu lớn và guided form, kiểm quyền, keyboard/responsive; không coi toàn UI đã đạt.                                              |
| `docs/workflows/WF_10_N8N_AUTOMATION.md`                                                                              | Ghi scope scoring/Task/Telegram và AI Agent n8n theo quyết định; tách contract còn mở.                                                                   |
| Feature MD, FEATURE_INDEX, FEATURE_STATUS, KNOWN_GAPS, WORKFLOW_GAPS, BUSINESS_FLOW_CONTRACT, CROSS_MODULE_ACCEPTANCE | Chỉ sửa mục có liên quan, giữ ID và nguồn chuẩn; không nâng status thiếu evidence.                                                                       |
| `AGENTS.md`, `.agents/skills/doublet-workflow/SKILL.md`                                                               | Rà routing, gate, UI compliance, Graphify và ownership; chỉ sửa nếu có mâu thuẫn thực tế.                                                                |

Tái sử dụng file chuẩn, tham chiếu thay vì lặp cùng rule. Không tự thêm feature, schema, API, migration, workflow chạy thật hay chỉnh BA/đề cương/Sheets trong task docs-only này. Nếu cần ghi review Round 3 vào repo, dùng review record đúng batch/revision và không ghi đè handoff/checkpoint local.

## 6. Kiểm tra và HANDOFF

**Acceptance của gói tài liệu:**

1.  Registry, Batch MD, SPEC_GAPS, kế hoạch 05–10/12 thống nhất scope, owner, mốc và dependency; không đổi mã FR/SM/feature/batch.
2.  Mỗi batch nghiệp vụ bị ảnh hưởng có 3–5 nhóm acceptance cụ thể, đủ để triển khai và focused test cùng lượt khi gate đã đạt.
3.  Không tự đóng gap thiếu policy/credential/evidence; giữ trạng thái REVIEW_PENDING/MANUAL_PENDING/ACCEPTED/MERGED theo evidence riêng.
4.  Kiểm tra tĩnh link MD, batch ID, mapping, routing của B02b/B03/B16/B08b/B21/B13; mô phỏng read-only lệnh ngắn nếu phù hợp. Phân biệt static check và Codex runtime; không ghi PASS cho lệnh chưa chạy.
5.  Scoped diff chỉ gồm tài liệu, không làm mất working changes, checkpoint và stash B02b.

**Output HANDOFF:** danh sách MD đã sửa; bảng batch/owner/dependency/gate/lệnh ngắn; quyết định còn cần owner duyệt (gom một lượt, kèm phương án đề xuất); mâu thuẫn đã xử lý và blocker; kết quả kiểm tra PASS/FAIL/NOT RUN; full docs-only diff gồm file mới và SHA256; branch/HEAD và xác nhận checkout B02b không bị thay đổi (hoặc ghi chưa xác minh được).

**Stop:** không sửa code nghiệp vụ, không build, migrate, browser, rebuild Graphify, commit, push, merge, deploy hay FINALIZE. Dừng tại HANDOFF để owner review. Sau khi docs được duyệt/merge, hai thành viên đồng bộ an toàn vào đúng checkout rồi mới tiếp tục batch đang dở; không merge trực tiếp vào branch dirty.
