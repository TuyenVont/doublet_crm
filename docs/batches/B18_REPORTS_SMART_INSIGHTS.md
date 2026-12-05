# B18 · Reports & Smart Insights

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 09/12 (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 51 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** Sales và Contact Center data ổn.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Dashboard/12 báo cáo, forecast, stage aging, Smart Insights, CSV; kiểm số liệu.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: REP-01–12, EXT-14/15/33.
- ID tham chiếu/ứng viên: REP-01, REP-02, REP-03, REP-04, REP-05, REP-06, REP-07, REP-08, REP-09, REP-10, REP-11, REP-12, EXT-14, EXT-15, EXT-33. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-09](../workflows/WF_09_SMART_INSIGHTS_FOLLOW_UP.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-09.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — REP-01–04. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Dashboard/filters → report dataset → drill-down/forecast/aging → Smart Insights → CSV.

## Acceptance gate

1. KPI/time/employee filter khớp permission-scoped dataset.
2. Forecast/aging/Smart Insights mở đúng source; unknown không ép 0.
3. Drill-down và CSV khớp aggregate; Task follow-up chống trùng.
4. Manual so sánh số liệu theo Sales/Manager và mốc dữ liệu.

## Blocker / quyết định / evidence đầu vào

Chờ dependency; ưu tiên nghiệm thu source hiện có, không tự thêm REP-13 AI.

## Verification & handoff

Mốc 09/12: Thư đối chiếu KPI, CSV, drill-down và role trên cùng permission-scoped dataset; callback thuộc batch nguồn. SLA/CSAT mở rộng vẫn theo gate B17/B18b, không coi dữ liệu thiếu là zero.

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
