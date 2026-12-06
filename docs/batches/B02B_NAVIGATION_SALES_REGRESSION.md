# B02b · Navigation & Sales regression

[Batch Registry](INDEX.md) · [Quy ước nguồn và thực thi](SOURCE_POLICY.md) · [Đối chiếu đặc tả](SPEC_GAPS.md)

- **Owner:** Tuyền
- **Mốc dự kiến:** 04/12 đang làm; 05/12 review/gate; 09–10/12 hồi quy (dependency quan trọng hơn ngày)
- **Nguồn mốc hiện hành:** [Registry](INDEX.md) theo tab KẾ HOẠCH 05–10.12, owner approval 05/12; dòng 21, 23 của CHẠY THEO BATCH/KẾ HOẠCH 30.11–15.12 là nguồn ID/lịch sử.
- **Điều kiện đặc tả:** `WAIT_DEPENDENCY` (không phải trạng thái runtime).
- **Dependency / điều kiện bắt đầu:** FIX Round 3 đã được owner duyệt 05/12: cần B02 merge, đúng checkout B02b và review record/diff hiện hành. FINALIZE mới cần reviewer/manual evidence và Product Category QA migration được duyệt riêng.
- **Baseline:** xác minh main/branch/checkpoint thực tế trước làm; không dùng SHA kiểm kê OPT-01 như baseline vĩnh viễn.

## Phạm vi

Điều hướng hai chiều, Company pagination và searchable lookup Contact/Company/Lead/Deal/Product/User/Price List/Template qua server search 20–30 mục/trang, debounce, load more, stale-response guard và quyền backend. Guided Deal/Quotation/Order theo loại khách → khách/đại diện → Deal → sản phẩm/giá → kiểm tra/lưu, không ghi đè nguồn/snapshot. Regression expiry, duyệt giảm giá, variant, Order permission, lịch hẹn; chỉ sửa finding thật. Áp dụng [UI standard](../architecture/UI_DESIGN_STANDARD.md) FORM-05, LOOK-08 và các quy tắc navigation/responsive liên quan.

### B02b UI/UX finding addendum · 04/12/2026

Theo yêu cầu owner trên main `ea1832b`, phạm vi triển khai lần này gồm đúng 17 finding trong `B02_REVIEW.md` và `B01_REVIEW.md`: B02-UI-01–15, cộng B01-UI-08/09. UI-13 vẫn cần manual reproduction để xác nhận hành động từng bị khuất. Quyết định đã duyệt: Deal độc lập mặc định Primary Owner là current user, conversion giữ owner kế thừa; Product Category optional; Contact có Company ưu tiên Company context và có thể chọn Personal. Đổi DocType `DoubleT Product.category` cần backup + phê duyệt migrate riêng trên QA trước runtime acceptance. Không đổi quyền gán owner hoặc contract snapshot.

Acceptance cho addendum: (1) ba điểm vào Deal dùng chung form/prefill; (2) Owner mặc định và quyền giữ đúng; (3) Product không Category lưu được sau migrate; (4) đổi Company/Personal không giữ liên kết sai; (5) focused regression + production build, browser manual 100% theo UI standard. Evidence và trạng thái từng finding ở `docs/reviews/B02B_UI_HANDOFF.md`.

### Round 2 · Scalable lookup và guided UI/UX · 04/12/2026

Owner duyệt mở rộng phạm vi trong các form CRM/bán hàng: Contact, Company, Lead, Deal, Product, User, Price List, Quotation Template và tham chiếu liên quan. Lookup dữ liệu lớn phải tìm trên server theo tên/metadata, phân trang khoảng 20–30 kết quả, debounce khoảng 300ms, loại response cũ, giữ lựa chọn hiện tại và giữ quyền backend. Native select còn dùng cho tập giá trị nhỏ/cố định. Form Deal → Quotation → Order cần thứ tự loại khách hàng, khách hàng, Deal, sản phẩm/giá, kiểm tra/lưu; không đổi snapshot hay nghiệp vụ. Rà lại race Deal label, quyền link chứng từ, lỗi/reset Dialog và tạo Category. Không sửa Contact Center do Thư sở hữu; mọi ảnh hưởng của Controls/Link dùng chung cần ghi trong handoff.

Acceptance Round 2: (1) fixture QA cô lập ≥1.000 Contact tìm được Contact ngoài 500 đầu theo tên/email/điện thoại mà không lộ record của Sales User khác; (2) Company >200 Contact chọn đúng đại diện và Contact nguồn; (3) form phụ thuộc/context/snapshot đúng; (4) focused frontend/backend search, pagination, permission, stale response, Dialog và build PASS; (5) manual Chrome 100%, desktop/360px, keyboard/focus, ảnh trước/sau, PASS/FAIL/NOT RUN từng màn hình. Product Category migrate vẫn cần phê duyệt riêng sau backup.

**Out of scope:** Ngoài phạm vi đã ghi ở trên: không tự mở rộng sang batch khác, không tự chốt policy/schema chưa duyệt.

## Required context

- ID nguyên văn theo kế hoạch: CRM-09, CRM-10; SALE-08–09, EXT-05–09,11, ORD-04–07.
- ID tham chiếu/ứng viên: CRM-09, CRM-10, SALE-08, SALE-09, EXT-05, EXT-06, EXT-07, EXT-08, EXT-09, EXT-11, ORD-04, ORD-05, ORD-06, ORD-07. Các ứng viên chưa được duyệt không thay mã gốc. Tra [FEATURE_INDEX](../tracking/FEATURE_INDEX.md) rồi chỉ mở feature MD đúng ID và scope.
- Workflow: [WF-01](../workflows/WF_01_INDIVIDUAL_SALES.md), [WF-02](../workflows/WF_02_COMPANY_SALES.md), [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [WF-08](../workflows/WF_08_ACTIVITY_REMINDER.md), [WF-11](../workflows/WF_11_CUSTOMER_LIFECYCLE.md)
- Contract: [BUSINESS_FLOW_CONTRACT](../architecture/BUSINESS_FLOW_CONTRACT.md) — BF-03, BF-04, BF-05, BF-06.
- Acceptance: [CROSS_MODULE_ACCEPTANCE](../testing/CROSS_MODULE_ACCEPTANCE.md) — NAV-03–06, SALE-01–07. Mã scenario khác không đồng nghĩa Checklist IDs.
- [WORKFLOW_GAPS](../tracking/WORKFLOW_GAPS.md) và [PERMISSION_MODEL](../architecture/PERMISSION_MODEL.md): chỉ đọc mục liên quan.
- Review Round 2/Round 3: [B02b review record](../reviews/B02B_REVIEW.md) — R2-F01–04 còn mở; đối chiếu đúng diff/revision trước `Sửa B02b`.

## Thứ tự thực hiện

FIX R2-F01–04 trên checkout B02b theo review record → focused regression/build theo thay đổi → HANDOFF. Sau đó QA/manual/migration có phép và review cùng revision trước FINALIZE.

## Acceptance gate

1. Navigation giữ nguồn, Company list/detail đúng; Contact ngoài 500/1.000, Company trên 200 đại diện và trang 2/3 không lặp/bỏ sót; đổi query/context không trộn, Email Contact next_start đúng offset backend.
2. Guided Deal/Quotation/Order giữ đúng Contact/Company/Deal và nguồn; Quotation expiry/approval, product variants, giá/discount/snapshot/status không regression.
3. Order/appointment đúng quyền/link; Sales/Manager và backend permission không lộ hồ sơ; dialog, keyboard, Chrome 100% và 360px sử dụng được.
4. Đối chiếu 17 finding cũ và R2-F01–04; focused regression/build theo thay đổi; Product Category chỉ backup/migrate QA đúng source khi được phép, phân loại Email History trước B03.
5. Review và manual evidence cùng revision, ghi PASS/FAIL/NOT RUN; chưa FINALIZE khi gate còn thiếu.

## Blocker / quyết định / evidence đầu vào

B02 merge đã có; owner phê duyệt sửa 4 finding Round 3, không phê duyệt migrate. FIX không chờ browser/migration; FINALIZE còn fixture/role/manual, Email History baseline, review cùng revision và Product Category backup + isolated QA/source + rollback plan + approval riêng.

## Verification & handoff

Theo [SOURCE_POLICY](SOURCE_POLICY.md). Không browser automation; manual browser do người dùng thực hiện. Không tự commit/push/merge. Chỉ focused tests bị ảnh hưởng; build/migrate khi cần và QA được phép. Trạng thái nghiệm thu chỉ thay đổi khi có evidence thực tế.

## Lịch sử Round 2 — chưa thay checkpoint local

Mốc 05/12 xử lý finding/gate đang dở; 09/12 hồi quy. Hướng đã duyệt: searchable lookup Contact, Company, Lead, Deal, Product, User, Price List, Template và tham chiếu phù hợp qua server search, 20–30 mục/trang, debounce, pagination, stale-response guard, giữ selection và backend permission; guided Deal/Quotation/Order theo loại khách → khách/đại diện → Deal → sản phẩm/giá → kiểm tra/lưu. Giữ 17 finding ban đầu và regression hiện có. Handoff Round 2 trên branch `feat/b02b-ui-ux` tại baseline `ea1832b` là local REVIEW_PENDING; frontend 4/4 và build PASS được báo cáo, backend Email History/Product Category còn FAIL; fixture lớn, role, browser NOT RUN. Xem review record trên checkout gốc; bản tài liệu này không thay diff/checkpoint đó.

Round 3 cần review: R2-F01 Link/Autocomplete maxOptions/slice chặn Load more; R2-F02 Quotation Deal doanh nghiệp thiếu Contact đại diện và backend context validation; R2-F03 Email Contact cần next_start theo offset backend; R2-F04 thiếu component behavior test khi load more/query/context/response muộn. Chỉ ghi finding, không coi đã sửa.

Acceptance hiện hành nằm ở mục Acceptance gate phía trên; đoạn này chỉ lưu bối cảnh handoff Round 2, không báo finding đã sửa.
