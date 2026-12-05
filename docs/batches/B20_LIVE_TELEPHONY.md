# B20 · LIVE Telephony

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Thư
- **Mốc dự kiến:** 09/12 khảo sát; LIVE dự phòng thuộc Future (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12; dòng 54 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử, không phải mốc hiện hành.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** B04 + tổng đài test được phép.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

CDR webhook, recording, quyền và link khách.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CC-09.
- ID tham chiếu/ứng viên: CC-09, CALL-01, CC-10. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-05](../workflows/WF_05_MISSED_CALL_CALLBACK.md), [WF-06](../workflows/WF_06_CALL_AI_NOTE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-07, BF-08.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — CALL-01–04, CALL-06. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.

## Thứ tự thực hiện

Provider contract → CDR → link/customer → recording access → regression.

## Acceptance gate

1. CDR vào/ra/nhỡ ghi Call Log đúng, chống trùng.
2. Link khách theo unique/ambiguous policy; popup đúng quyền.
3. Recording private phát được cho role được phép.
4. Manual cuộc gọi thật có evidence; không gọi MOCK là LIVE.

## Blocker / quyết định / evidence đầu vào

Chờ tổng đài/provider contract; Company/Deal direct link chưa chốt không tự thêm schema.

## Verification & handoff

Mốc 09/12 chỉ khảo sát FusionPBX thuộc Future SCP-12. LIVE phụ thuộc tổng đài/QA được phép và contract; không chặn MVP lõi hoặc suy ra acceptance từ khảo sát.

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.
