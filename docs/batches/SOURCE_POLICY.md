# Source policy — một nguồn cho mỗi loại thông tin

[Registry](INDEX.md) · [Spec gaps](SPEC_GAPS.md)

| Nội dung | Nguồn có thẩm quyền |
|---|---|
| Quy tắc kiến trúc và agent | `AGENTS.md` và các file architecture |
| Mã batch, người phụ trách, dependency, mục tiêu kế hoạch | Master Checklist / CHẠY THEO BATCH; batch registry là bản ánh xạ versioned |
| Feature ID, đặc tả chức năng | `docs/tracking/FEATURE_INDEX.md` → `docs/features/` |
| Liên kết nghiệp vụ | `docs/workflows/`, `docs/architecture/BUSINESS_FLOW_CONTRACT.md` |
| Tiêu chí test | `docs/testing/` và acceptance riêng của batch |
| Hiện trạng/gap | Source hiện tại + `FEATURE_STATUS.md`, `KNOWN_GAPS.md`, `WORKFLOW_GAPS.md`; không coi target là hiện trạng |
| Checkpoint | `docs/CURRENT_TASK.md` trong đúng branch/worktree; giữ evidence trước đó |
| Quy trình agent | `.agents/skills/doublet-workflow/SKILL.md` |
| Định vị code | Graphify; không coi graph là source of truth |
| Tiến độ đã nghiệm thu | Master Checklist và evidence commit/test/manual review |

## Khi nguồn mâu thuẫn

1. Giữ nguyên ID kế hoạch, chỉ ra tên feature thực tế và ID ứng viên có căn cứ. Không đổi Checklist hoặc tạo ID mới tự động.
2. Nếu khác về nghiệp vụ, quyền, data model hoặc LIVE/MOCK: ghi blocker và xin quyết định; không tự triển khai phần mâu thuẫn. Phần độc lập đã duyệt có thể tiếp tục theo scope.
3. Source phản ánh AS-IS; spec phản ánh TO-BE. Graphify chỉ định vị. Không nâng trạng thái bằng tài liệu hoặc test tồn tại.
4. Chỉ lưu thông tin riêng của batch ở batch MD; các quy tắc dùng chung tham chiếu file gốc.

## Quy tắc thực thi (OPT-02; cần kiểm chứng sau khi áp dụng)

- Resolve mã batch chính xác qua INDEX; kiểm Git/branch/worktree/checkpoint/dependency; không ghi đè local changes. Đọc Graphify trước khi truy source. Chỉ đọc spec/contract/acceptance được tham chiếu, không nạp toàn bộ repo.
- Quy tắc tiết kiệm quota và kiểm thử chi tiết: [doublet-workflow — Context, verification and stop budget](../../.agents/skills/doublet-workflow/SKILL.md#context-verification-and-stop-budget). Manual browser mặc định; chỉ focused tests cần thiết, tái sử dụng evidence hợp lệ; HANDOFF ngay khi đủ điều kiện. Không bỏ qua kiểm thử an toàn để báo PASS.
- IMPLEMENT/RESUME: giữ checkpoint ngắn; handoff scoped diff gồm file mới và test evidence, không stage chỉ để xuất diff. Cập nhật contract ngay nếu agent khác phụ thuộc. Sau review mới đồng bộ MD đầy đủ một lần.
- Không tự commit/push/merge/deploy/rebuild Graphify; không sửa Frappe core, không phụ thuộc Frappe CRM/ERPNext, không tạo nguồn dữ liệu song song.
- Tách IMPLEMENTED / REVIEW_PENDING / MANUAL_PENDING / ACCEPTED / MERGED. Không coi tự động PASS là E2E PASS. Lệnh ngắn được định nghĩa trong AGENTS.md và skill; chỉ dùng khi các file này có mặt trong đúng checkout. Chưa coi routing là đã nghiệm thu nếu chưa thử lệnh thực tế.
