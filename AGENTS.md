# DoubleT CRM — Agent working agreement

## Product boundary

- DoubleT CRM là standalone Frappe application dùng Vue 3, Vite và frappe-ui.
- Không sửa Frappe core; không copy source Frappe CRM.
- Không tạo dependency bắt buộc vào Frappe CRM hoặc ERPNext. Tái sử dụng Frappe infrastructure: ORM, permission, User/Role, Communication, File, queue, scheduler và Notification.
- Phân biệt module nghiệp vụ trong app với một Frappe app/repository độc lập; không tự tách app vật lý.
- Backend là security boundary. Frontend gating không thay DocPerm, record/field permission hoặc API checks.
- Không hard-code business configuration, secret, provider endpoint hoặc rule có thể cấu hình.
- Không tạo nguồn dữ liệu song song khi đã có source of truth; xem [Data Ownership](docs/architecture/DATA_OWNERSHIP.md).
- Không phá feature đang hoạt động; giữ field/status/API route và snapshot contract nếu scope không yêu cầu đổi.

## Safe working rules

1. Kiểm tra `git status --short`, branch, HEAD và remote baseline trước khi làm.
2. Giữ nguyên local changes của người dùng; không reset/restore/clean/overwrite.
3. Dùng branch hoặc worktree tách biệt dựa trên baseline đã xác minh; không sửa deploy branch.
4. Đọc diff trước review. Không commit, push, merge, tạo PR hoặc deploy nếu chưa được yêu cầu.
5. Chỉ chạy test/build/migration/browser/database write khi scope và quyền cho phép. Ghi chính xác command, commit/site/role và PASS/FAIL/NOT TESTED.
6. Không coi test file tồn tại, source tồn tại hoặc evidence trước merge là acceptance PASS.
7. Bảo vệ secret, credentials và dữ liệu cá nhân trong log/evidence.

## Batch workflow (mặc định)

- Một batch = một mục tiêu nghiệp vụ có phạm vi, checklist IDs, baseline và 3–5 acceptance rõ ràng; một branch/worktree. Không mở rộng sang batch khác. Các task con là checkpoint, không phải các lượt finalize riêng.
- Đầu batch: kiểm tra Git và [CURRENT_TASK.md](docs/CURRENT_TASK.md); tra Graphify trước, dùng [INDEX](docs/INDEX.md) để mở đúng feature MD, BF/WF, acceptance và quyền liên quan. Đối chiếu source thực tế; ghi nhận mâu thuẫn AS-IS/TO-BE/GAP. Không audit toàn repo.
- **IMPLEMENT** (mặc định): tự chọn cách triển khai tối thiểu; làm tuần tự các task con được giao, tái sử dụng context/source và chạy focused tests trong cùng lượt. Kiểm thử sớm các rủi ro identity/transaction/quyền/schema; không hoãn test cần thiết vì quota. Sau mỗi task con đạt, cập nhật checkpoint ngắn: baseline/branch, việc xong, evidence, blocker và bước kế. Ghi `NOT RUN` nếu chưa kiểm thử.
- **RESUME**: đọc checkpoint và working diff có liên quan; xác minh baseline, file thay đổi và test evidence; chỉ đọc lại context stale/thiếu. Không làm lại phần đã đạt nếu không có thay đổi ảnh hưởng. Dừng an toàn nếu blocker chặn luồng phụ thuộc; tiếp tục phần độc lập trong scope nếu được phép.
- **FINALIZE**: khi các task con đã sẵn sàng, chạy regression, migration/build/browser E2E phù hợp trên QA được phép; đối chiếu từng acceptance. Cập nhật một lần feature spec, workflow/contract, [FEATURE_STATUS](docs/tracking/FEATURE_STATUS.md), gaps và evidence thực sự bị ảnh hưởng; bảo toàn bằng chứng lịch sử. Nếu contract thay đổi trong IMPLEMENT, ghi lại ngay trong checkpoint và cập nhật MD tối thiểu nếu agent khác phụ thuộc. Không nâng trạng thái trước evidence.
- Handoff: báo cáo ngắn gọn file thay đổi, PASS/FAIL/NOT RUN, schema/migration impact, compatibility risk, blocker. Xuất diff toàn bộ thay đổi trong scope so với baseline (cả file mới); loại generated frontend assets, Graphify, log/cache, secret và thay đổi có sẵn ngoài scope. Liệt kê riêng phần loại trừ; không làm mất file, không stage hoặc sửa Git index chỉ để xuất diff. Review và merge chỉ khi được yêu cầu.
- Có thể IMPLEMENT và FINALIZE cùng một lượt nếu đủ điều kiện. Không bắt buộc một batch hoàn thành trong một prompt. Không tự chọn feature tiếp theo.

## Graphify và quota-saving

- Graphify-first khi điều tra code: ưu tiên graph query/path/explain và `graphify-out/wiki/index.md` nếu có.
- Graphify có thể stale; dùng nó để định vị rồi xác minh source liên quan.
- Không tự update/rebuild Graphify hoặc chạy post-update query.
- Không quét lại repository, đọc toàn bộ tài liệu, gọi subagent, build hoặc chạy broad test nếu task hẹp không cần. Dùng lệnh/script có sẵn đã xác minh; chỉ đọc phần log cần chẩn đoán và lưu evidence đầy đủ ngoài context. Không tạo thêm script/skill trong task nghiệp vụ nếu không được giao.
- Documentation-only: chỉ sửa Markdown được yêu cầu; không migration, build, runtime test, generated assets, database hoặc dependency install.

## Branch, test và review

- Một bounded work package trên một branch/worktree; không trộn parked/dirty worktree khác.
- Tái sử dụng route/component/API/DocType hiện có; search trước khi tạo mới.
- Focused tests trong cùng pass nếu được phép; DB-mutating test dùng isolated site và cần phê duyệt.
- Nghiệm thu quyền tối thiểu cân nhắc Administrator, Sales Manager, hai Sales User khác owner/assignee và Guest/API principal phù hợp.
- Report aggregate, export và drill-down phải dùng cùng permission-scoped dataset; unknown không phải 0.
- Quotation/Order giữ snapshot; Pricing phân biệt giá `0` với missing; không silently reprice lịch sử.
- Handoff gồm file thay đổi, verification, migration/schema impact, compatibility risk và nội dung chưa kiểm.
- Mọi thay đổi entry point, route, prefill, conversion hoặc create-from-record phải cập nhật contract Source → Trigger → Destination → Context → Validation → Persistence và scenario trong [Cross-module Acceptance](docs/testing/CROSS_MODULE_ACCEPTANCE.md) chậm nhất ở FINALIZE; cập nhật sớm nếu thay đổi ảnh hưởng agent khác.
