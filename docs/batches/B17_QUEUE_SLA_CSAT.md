# B17 · Queue, SLA & CSAT

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** Dự phòng trước freeze; chỉ khi lõi/UI blocker và spec gate đạt
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 49, 50 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `BLOCKED_SPEC` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B05+B16 ổn.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Queue, auto-assignment, mention, handover, SLA, CSAT và quyền.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CC-04, CC-07; EXT-20, CC-02, CC-05, CC-06.
- ID tham chiếu/ứng viên: CC-04, CC-02, CC-05, EXT-20; CC-07, CC-08, EXT-21 (đối chiếu SLA/CSAT). Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-04](../workflows/WF_04_ZALO_CARE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-01, BF-RT-01.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — RT-05, HIST-05. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Chốt policy → queue/assignment/handover → mention → SLA/CSAT → permission regression.

## Acceptance gate

1. Hội thoại tự gán đúng nhân viên theo policy được duyệt; handover ghi log.
2. @mention thông báo đúng người được phép theo contract đã chốt.
3. SLA tính đúng thời gian; cảnh báo ngưỡng và CSAT gắn phiên.
4. Role queue/read/write nhất quán và không lộ thread.

## Blocker / quyết định / evidence đầu vào

BLOCKED_SPEC phần @mention chưa có ID/contract được xác nhận; CC-06 là Quick Reply, không phải CSAT; SLA/CSAT candidate CC-07/08. Chốt rule assignment và SLA trước mở rộng.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
