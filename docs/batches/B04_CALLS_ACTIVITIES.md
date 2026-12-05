# B04 · Calls & Activities

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 30/11–01/12 (dependency quan trọng hơn ngày)
- **Nguồn kế hoạch:** [Master Checklist](https://docs.google.com/spreadsheets/d/1AUoShXeEPWlCWDEuDI5dPzPZUmnzmdzSPkT8NIzlVt4/edit), tab CHẠY THEO BATCH và KẾ HOẠCH 30.11–15.12, dòng 43, 44.
- **Điều kiện đặc tả:** `RESUME / VERIFY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** QA0 smoke main; không sửa Inbox chung.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Call Logs, loại khách vs linked record, callback, AI Note, quyền; không thêm Company/Deal schema hoặc LIVE khi chưa chốt.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt. Không SIP/PBX LIVE hoặc sửa Inbox chung.

## Required context

- ID nguyên văn theo kế hoạch: CALL-01, CALL-02, CC-10.
- ID tham chiếu/ứng viên: CALL-01, CALL-02, CC-10. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-05](../workflows/WF_05_MISSED_CALL_CALLBACK.md), [WF-06](../workflows/WF_06_CALL_AI_NOTE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-07, BF-08.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — CALL-01–07. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Call context → callback/relink → AI Note → role regression → handoff.

## Acceptance gate

1. Phân biệt customer type và linked record type; không tự đổi schema.
2. Unique/ambiguous phone match, relink và callback không trùng.
3. AI DEMO summary được review trước lưu Note đúng provenance, đúng quyền.
4. Manual role matrix và review sau tích hợp main; không tuyên bố SIP/PBX LIVE.

## Blocker / quyết định / evidence đầu vào

T02a QA giới hạn được báo PASS; branch fix/call-customer-context @ f5caa6c chưa push/PR theo sheet. Sales lưu Notes chờ chốt quyền; xác minh runtime mới.

## Verification & handoff

Mốc 09/12: Thư kiểm UI Calls/Activities, callback, role và viewport hẹp theo [UI standard](../architecture/UI_DESIGN_STANDARD.md); giữ gate SIP/PBX LIVE riêng. Finding thực tế mới sửa trong B04, không mở batch UI khác.

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
