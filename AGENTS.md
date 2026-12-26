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

## Lệnh batch (spec-driven)

- Khi người dùng gọi mã batch, tự áp dụng [doublet-workflow](.agents/skills/doublet-workflow/SKILL.md), kể cả không ghi `$doublet-workflow`. Nguồn scope: [Batch Registry](docs/batches/INDEX.md) → Batch MD; [Source policy](docs/batches/SOURCE_POLICY.md) và [Spec gaps](docs/batches/SPEC_GAPS.md) quy định cách xử lý thiếu/mâu thuẫn. Không yêu cầu user viết lại prompt đầy đủ.
- `Triển khai <ID>` = IMPLEMENT hoặc RESUME nếu checkpoint cùng batch còn hợp lệ → HANDOFF. `Tiếp tục <ID>` = RESUME → HANDOFF. `Sửa <ID>` = FIX theo review MD → HANDOFF. `Finalize <ID>` = FINALIZE sau review/manual evidence. `Trạng thái <ID>` = STATUS chỉ đọc; `Kiểm tra <ID>` = VERIFY (không sửa code); `Hướng dẫn test <ID>` = MANUAL_GUIDE (không chạy browser); `Dừng <ID>` = PAUSE và lưu checkpoint. Mode người dùng nêu rõ có hiệu lực trong giới hạn an toàn và acceptance gates.
- Resolve chính xác ID trong Registry (không phân biệt hoa/thường, không đoán alias/ID gần giống). Không có ID, chưa rõ owner/scope, trùng active batch, thiếu spec/dependency/approval hoặc `BLOCKED_SPEC`: báo blocker; không tự chọn việc khác. `WAIT_DEPENDENCY`/`RESUME / VERIFY` là gate, không phải runtime status. Xác minh bằng chứng tại thời điểm chạy. QA/DOC không tự chuyển thành coding batch.
- `Mô phỏng <lệnh batch>` = DRY_RUN chỉ đọc, có ưu tiên hơn mode của lệnh bên trong; không sửa file/checkpoint, chạy test/build/migrate/browser hay đổi branch.
- STATUS và MANUAL_GUIDE không bị chặn chỉ vì dependency/spec gate chưa đạt: báo đúng gate và thông tin còn thiếu, không chạy/ghi dữ liệu. Không dùng checkpoint batch khác làm evidence. Nếu checkout không đúng batch, chỉ báo thông tin xác minh được và yêu cầu đúng worktree.
- Điều phối hai người và rollout quy tắc: [Team rollout](docs/batches/TEAM_ROLLOUT.md). Mọi batch chung phải thống nhất owner theo phạm vi file/contract; không tự nhận quyền sở hữu hoặc tích hợp branch khác.
- Không tự browser automation/Playwright. Manual browser do người dùng; ghi NOT RUN khi chưa có evidence. Chỉ dùng browser automation khi người dùng yêu cầu riêng và môi trường được phép.

## Batch workflow (mặc định)

- Một batch = một mục tiêu nghiệp vụ có phạm vi, checklist IDs, baseline và 3–5 acceptance rõ ràng; một branch/worktree. Không mở rộng sang batch khác. Các task con là checkpoint, không phải các lượt finalize riêng.
- Đầu batch: kiểm tra Git, Registry, Batch MD và [CURRENT_TASK.md](docs/CURRENT_TASK.md) của đúng branch/worktree; giữ checkpoint đang dở. Tra Graphify trước khi điều tra source, dùng [INDEX](docs/INDEX.md) và các tham chiếu trong Batch MD để đọc đúng feature/BF/WF/acceptance/quyền. Đối chiếu source thực tế; ghi nhận AS-IS/TO-BE/GAP. Không audit toàn repo.
- **IMPLEMENT** (mặc định): tự chọn cách triển khai tối thiểu; làm tuần tự các task con được giao, tái sử dụng context/source và chạy focused tests trong cùng lượt. Kiểm thử sớm các rủi ro identity/transaction/quyền/schema; không hoãn test cần thiết vì quota. Sau mỗi task con đạt, cập nhật checkpoint ngắn: baseline/branch, việc xong, evidence, blocker và bước kế. Ghi `NOT RUN` nếu chưa kiểm thử.
- **RESUME**: đọc checkpoint và working diff có liên quan; xác minh baseline, file thay đổi và test evidence; chỉ đọc lại context stale/thiếu. Không làm lại phần đã đạt nếu không có thay đổi ảnh hưởng. Dừng an toàn nếu blocker chặn luồng phụ thuộc; tiếp tục phần độc lập trong scope nếu được phép.
- **FIX**: đọc [review records](docs/reviews/README.md) đúng batch/revision; xác minh từng finding trên source/diff hiện tại, sửa lỗi còn tồn tại và focused test. Không coi finding lịch sử là lỗi đã tái hiện hoặc đã đóng.
- **FINALIZE**: chỉ sau review và manual evidence cần thiết hoặc quyết định hoãn được ghi rõ. Kiểm tra evidence còn áp dụng; chạy regression/migrate/build bổ sung khi thật sự cần trên QA được phép. Không tự browser. Đồng bộ một lần feature spec, workflow/contract, [FEATURE_STATUS](docs/tracking/FEATURE_STATUS.md), gaps và evidence bị ảnh hưởng; giữ lịch sử. Nếu contract thay đổi trong IMPLEMENT/FIX, ghi ngay checkpoint và cập nhật MD tối thiểu nếu agent khác phụ thuộc. Không nâng trạng thái trước evidence.
- Handoff: báo cáo ngắn gọn file thay đổi, PASS/FAIL/NOT RUN, schema/migration impact, compatibility risk, blocker. Xuất diff toàn bộ thay đổi trong scope so với baseline (cả file mới); loại generated frontend assets, Graphify, log/cache, secret và thay đổi có sẵn ngoài scope. Liệt kê riêng phần loại trừ; không làm mất file, không stage hoặc sửa Git index chỉ để xuất diff. Review và merge chỉ khi được yêu cầu.
- IMPLEMENT/RESUME/FIX mặc định dừng ở HANDOFF chờ review; không tự FINALIZE đầy đủ trước review. Trước khi báo `HANDOFF` cho mọi đợt `IMPLEMENT`/`FIX`, tự build frontend + đồng bộ bundle/`.py`/`vi.csv` vào container `crm-frappe-1` + `clear-cache`/`clear-website-cache` (và `docker restart crm-frappe-1` nếu có sửa `.py`) để sẵn sàng `Ctrl + Shift + R` trên `http://doublet.localhost:8000/doublet-crm` (vẫn không commit/push/merge, không commit `public/frontend/**` hay `www/doublet_crm.html`). Nếu người dùng yêu cầu FINALIZE nhưng thiếu gate, báo phần còn thiếu và giữ trạng thái pending. Không bắt buộc một batch hoàn thành trong một prompt. Không tự chọn feature tiếp theo.

## Graphify và quota-saving

- **Graphify-first bắt buộc** cho IMPLEMENT, RESUME, FIX, VERIFY và mọi điều tra source khác khi cần định vị code mới hoặc dependency chưa biết. Đọc spec/checkpoint/review diff trước là hợp lệ; sau đó thực hiện truy vấn Graphify có scope trước khi tìm kiếm source chưa xác định. Dùng `graphify-out/` (root) và `frontend/graphify-out/` (frontend) theo phạm vi; UI hoặc luồng xuyên module cần xét cả hai khi liên quan. Ưu tiên graph query/path/explain và `graphify-out/wiki/index.md` nếu có. Quy trình cụ thể: mục **Mandatory Graphify-first protocol** trong skill.
- Kiểm tra đúng checkout/worktree và khả năng truy vấn snapshot; chỉ kiểm tra file tồn tại, đọc report hoặc liệt kê node không tính là đã query. Không đọc toàn bộ `graph.json` vào context. Không dùng `rg`/`grep`/`find` diện rộng thay cho Graphify đang khả dụng; tìm kiếm hẹp trong file/thư mục đã định vị vẫn hợp lệ.
- Graphify chỉ dùng định vị, không thay source thực tế. Nếu thiếu/không truy vấn được/stale ở phạm vi liên quan, ghi nguyên nhân và bằng chứng, rồi fallback tìm source có giới hạn. Không tự kết luận stale chỉ vì snapshot không chứa HEAD mới nhất; đối chiếu diff liên quan. Được reuse kết quả query còn hợp lệ hoặc đọc thẳng file đã xác định từ checkpoint/review diff; không query lại máy móc.
- Mỗi HANDOFF hoặc checkpoint có điều tra code ghi `Graphify: USED / REUSED / FALLBACK / NOT REQUIRED` (theo từng phạm vi nếu khác nhau), snapshot/worktree, query thật hoặc tham chiếu evidence tái sử dụng, path định vị và lý do fallback/không cần. Không tuyên bố USED nếu chưa thực hiện truy vấn.
- Không tự update/rebuild Graphify hoặc chạy post-update query.
- Không quét lại repository, đọc toàn bộ tài liệu, gọi subagent, build hoặc chạy broad test nếu task hẹp không cần. Dùng lệnh/script có sẵn đã xác minh; chỉ đọc phần log cần chẩn đoán và lưu evidence đầy đủ ngoài context. Không tạo thêm script/skill trong task nghiệp vụ nếu không được giao.
- Quy trình tiết kiệm quota chi tiết nằm tại mục **Context, verification and stop budget** của [doublet-workflow](.agents/skills/doublet-workflow/SKILL.md). Không lặp đọc/tìm kiếm/test/build khi evidence vẫn hợp lệ; khi đã đủ acceptance tự động, HANDOFF ngay, không tự mở thêm vòng audit hoặc FINALIZE.
- Quota chỉ lấy từ thông tin người dùng cung cấp; không suy đoán số % còn lại. Khi người dùng yêu cầu dừng hoặc báo gần hết quota, ưu tiên checkpoint an toàn và bàn giao phần còn thiếu; không bỏ qua test bắt buộc rồi báo PASS.
- Documentation-only: chỉ sửa Markdown được yêu cầu; không migration, build, runtime test, generated assets, database hoặc dependency install.

## Quy chuẩn UI/UX (bắt buộc với task frontend)

- Trước khi thiết kế hoặc sửa UI, đọc [UI Design Standard](docs/architecture/UI_DESIGN_STANDARD.md), ít nhất mục 0 và các mục áp dụng cho task. Nếu thiếu file hoặc xung đột spec nghiệp vụ, ghi blocker/SPEC_GAP; không tự đặt quy tắc nghiệp vụ mới.
- Reuse component/form/route/theme hiện có; không tạo UI song song cho cùng nghiệp vụ. Áp dụng quy chuẩn điều hướng, search/select, list/detail, dialog, action, error/empty/loading states, quyền hiển thị và responsive theo phạm vi liên quan.
- Tiêu chí UI bị ảnh hưởng phải được đưa vào acceptance/verification và manual guide; kiểm tra khả năng thao tác ở Chrome zoom 100% và các kích thước quy chuẩn liên quan. Không tự chạy browser khi chưa được phép, không báo browser PASS từ build hoặc static review.
- Handoff ghi mục quy chuẩn áp dụng, evidence và ngoại lệ/chỗ chưa đạt. Ghi backlog cho vấn đề ngoài scope; không refactor toàn hệ thống hoặc thay contract chỉ để đồng bộ UI.

## Branch, test và review

- Một bounded work package trên một branch/worktree; không trộn parked/dirty worktree khác.
- Tái sử dụng route/component/API/DocType hiện có; search trước khi tạo mới.
- Focused tests trong cùng pass nếu được phép; DB-mutating test dùng isolated site và cần phê duyệt.
- Nghiệm thu quyền tối thiểu cân nhắc Administrator, Sales Manager, hai Sales User khác owner/assignee và Guest/API principal phù hợp.
- Report aggregate, export và drill-down phải dùng cùng permission-scoped dataset; unknown không phải 0.
- Quotation/Order giữ snapshot; Pricing phân biệt giá `0` với missing; không silently reprice lịch sử.
- Handoff gồm file thay đổi, verification, migration/schema impact, compatibility risk và nội dung chưa kiểm.
- Mọi thay đổi entry point, route, prefill, conversion hoặc create-from-record phải cập nhật contract Source → Trigger → Destination → Context → Validation → Persistence và scenario trong [Cross-module Acceptance](docs/testing/CROSS_MODULE_ACCEPTANCE.md) chậm nhất ở FINALIZE; cập nhật sớm nếu thay đổi ảnh hưởng agent khác.
