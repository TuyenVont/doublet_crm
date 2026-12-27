# DoubleT CRM — Quy chuẩn thiết kế và triển khai UI/UX

**Phiên bản:** 1.0 đề xuất · 03/12/2026
**Phạm vi:** toàn bộ frontend DoubleT CRM (Vue + Frappe UI), áp dụng cho Tuyền, Thư và coding agents.
**Vị trí đề xuất trong repo:** `docs/architecture/UI_DESIGN_STANDARD.md`.

Tài liệu này quy định cách thiết kế, tái sử dụng component và nghiệm thu giao diện để các module có cùng trải nghiệm. Căn cứ: kiểm thử B01/B02 ngày 02/12, danh sách 18 mục trong CHECKLIST, các scoped diff B01 UI/R05 và B02/R01, quy trình spec-driven hiện hành. Đây là chuẩn TO-BE, không phải xác nhận toàn bộ UI hiện tại đã đạt. Các kích thước mới bên dưới là mặc định đề xuất, cần dùng token tương ứng của theme hiện tại nếu có.

## 0. Quy tắc bắt buộc cho agent (đọc trước khi sửa UI)

- Kiểm tra branch/worktree, Batch MD, `docs/CURRENT_TASK.md`; đọc Graphify root và frontend trước khi truy source. Đối chiếu component, theme, route, API và quyền thật; Graphify không thay thế source.
- **Reuse first:** tìm component/pattern cùng chức năng trước khi viết mới. Không tự tạo giao diện thứ hai cho cùng nghiệp vụ, không copy nguyên màn hình rồi sửa riêng từng nơi.
- Dùng Vue/Frappe UI và theme DoubleT hiện có. Không sửa Frappe core, không phụ thuộc Frappe CRM/ERPNext, không thêm UI framework mới chỉ để làm một màn hình. Không tự đổi thương hiệu, font hay bảng màu toàn app.
- UI không quyết định quyền, giá, trạng thái hay quan hệ dữ liệu. Backend là nguồn sự thật; nếu quy chuẩn xung đột spec nghiệp vụ hoặc thiếu quyết định, ghi SPEC_GAP và chờ chốt, không tự đổi contract.
- Chỉ sửa phạm vi batch/ownership được giao. Ghi nhận vi phạm ngoài scope vào backlog; không tự mở lại B01 hoặc refactor toàn app. Shared component ảnh hưởng scope của người khác phải phối hợp trước.
- Cùng lượt triển khai: focused tests, kiểm tra build khi có thay đổi frontend, HANDOFF với 3–5 tiêu chí nghiệm thu và manual guide. Không tự browser, commit, push, merge, migrate hay rebuild Graphify ngoài quy trình/ủy quyền hiện hành. Không đánh PASS khi chưa có bằng chứng.

## 1. Nền tảng thiết kế (visual foundations)

Giữ ngôn ngữ giao diện hiện tại: sidebar ổn định, nền sáng trung tính, chữ rõ, viền nhẹ, nút chính tương phản cao, trạng thái dùng màu có ý nghĩa. Không dùng màu trang trí tùy tiện.

| Thuộc tính | Chuẩn đề xuất |
|---|---|
| Typography | Font stack của theme hiện tại, có fallback hỗ trợ tiếng Việt; không khai báo font riêng từng màn hình. |
| Phân cấp chữ | Page title 18–20px, section title 14–16px, nội dung 14px, metadata 12px; dùng token/class typography có sẵn. |
| Spacing | Bội số 4px: 4/8/12/16/24/32; khoảng giữa nhóm form 16–24px; padding trang 16–24px. |
| Form control và button | Chiều cao cùng nhóm thống nhất, mặc định 32–36px desktop; vùng tương tác trên thiết bị chạm nên đạt 44px. |
| Border/radius | Dùng token theme; gợi ý 6–8px cho control, 12px cho card/dialog; không mix nhiều radius tùy ý. |
| Màu | Dùng semantic token cho surface, ink, outline, primary, success, warning, danger; không hardcode HEX rải rác. |
| Tương phản | Chữ thường ≥ 4.5:1, chữ lớn ≥ 3:1; icon/viền cần thiết để nhận biết control ≥ 3:1. Link phải dễ nhận biết và đọc được. |
| Icon | Cùng hệ icon hiện có; icon thường 16–20px, icon-only button phải có accessible label và tooltip phù hợp. |

Tên token như `text-ink-gray-*`, `bg-surface-*`, `border-outline-*` đã xuất hiện trong diff. Đây là ví dụ định vị, không phải catalog đầy đủ; kiểm tra theme thật trước khi chọn class. Không ép tất cả màn hình cũ đổi kích thước trong một batch nghiệp vụ.

## 2. Layout và điều hướng

| ID | Quy tắc bắt buộc |
|---|---|
| NAV-01 | List có tiêu đề, search/filter, primary Create, bảng/list và phân trang nhất quán. Detail có breadcrumb, tên hồ sơ, action bar, nội dung/tabs và panel thông tin liên quan khi cần. |
| NAV-02 | Tạo cùng một đối tượng từ nhiều điểm vào phải dùng chung form/component và submit contract. Ví dụ Deals, Contact và Company cùng mở Create Deal; context khác nhau chỉ prefill/lock trường theo spec. |
| NAV-03 | Mở hồ sơ mới hoặc từ danh sách: Activity mặc định nếu module có Activity; Company giữ Deals nếu đó là tab mặc định đã chốt. Không nhớ tab của một hồ sơ khác rồi áp cho hồ sơ mới. |
| NAV-04 | Deep link có tab/context rõ phải được ưu tiên. Từ Inbox mở đúng Zalo OA và đúng conversation ID; từ Back to Deal/Quotation quay về hồ sơ nguồn. Không thay thế context bằng tab mặc định. |
| NAV-05 | Cancel/Back quay về nơi khởi tạo hợp lệ, bảo toàn filter khi phù hợp; reload/direct URL phải phục hồi đúng context. Nếu có dữ liệu chưa lưu, cảnh báo mất thay đổi. |
| NAV-06 | Chuyển route/context phải xóa state, lỗi và selection không còn hợp lệ; response đến muộn không được ghi đè context mới. |

Form nhỏ, ít bước nên dùng Dialog nếu pattern của module đã được chốt; form nhiều trường, nhiều dòng sản phẩm hoặc cần không gian lớn dùng full page. Với Create Deal, yêu cầu của nhóm là dùng chung form/popup; đối chiếu form hiện có và chốt presentation ở B02b, không nhân đôi validation.

## 3. Button, action bar và hộp thoại

| Loại | Chuẩn |
|---|---|
| Primary | Một hành động chính nổi bật mỗi vùng: Create, Save, Send Email, Confirm Order. |
| Secondary | Hành động hỗ trợ: Edit, Export PDF, Browse Catalog, Back to Deal. |
| Tertiary | Refresh, Close hoặc hành động nhẹ; ghost/icon phù hợp. |
| Destructive | Delete, Cancel Order hoặc thao tác mất dữ liệu: style danger, xác nhận rõ hậu quả. |
| Loading/disabled | Hiển thị tiến trình, chống double submit, giữ kích thước nút; thông báo lý do nếu thao tác tạm không khả dụng. |

- BTN-01: dùng `Button`/wrapper hiện có, đồng nhất font, height, padding, radius và hover/focus/disabled. Không tự viết CSS riêng cho cùng loại nút.
- BTN-02: nhãn theo động từ + đối tượng; không dùng label mơ hồ. Các thao tác chỉ mở dữ liệu phải khác thao tác thay đổi trạng thái. Nút bị cấm theo quyền không được đưa vào More menu như hành động hợp lệ.
- BTN-03: action bar được wrap hoặc dùng More menu khi thiếu chỗ. Nút chính và thao tác được phép luôn có thể tìm thấy, kể cả ở Chrome 100%. Không bắt zoom out.
- DLG-01: dùng Dialog CRM dùng chung; không dùng `window.alert`, `window.confirm`, `window.prompt` cho luồng nghiệp vụ mới hoặc đang sửa. Tiêu đề rõ, nội dung cụ thể, Cancel bên trái và action xác nhận bên phải trong footer.
- DLG-02: focus vào dialog, hỗ trợ Tab/Shift+Tab, đóng Esc nếu an toàn, trả focus về nút mở. Dialog dài có body scroll và footer vẫn tiếp cận được; không cắt nút bởi viewport.
- DLG-03: chỉ hỏi lý do khi nghiệp vụ cần. Accept hội thoại một click, ghi actor/time; Transfer giữ lý do theo contract; Resolve theo spec. Mark as Sent chỉ ghi nhận gửi thủ công, không giả lập gửi Email thật. Kênh/ngày/ghi chú gửi và yêu cầu lý do Cancel Order cần spec duyệt trước khi thêm dữ liệu.

## 4. Form, search, dropdown và lookup

| ID | Quy chuẩn |
|---|---|
| FORM-01 | Label luôn rõ, trường bắt buộc có `*` và validation tương ứng; không đánh dấu bắt buộc nếu spec không yêu cầu. Placeholder không thay label. |
| FORM-02 | Form cùng nghiệp vụ dùng cùng field definitions, default, validation và submit. Prefill từ hồ sơ nguồn chính xác; field khóa phải đọc được và có giải thích nếu cần. |
| FORM-03 | Lỗi xuất hiện sát trường hoặc vùng liên quan; giữ dữ liệu đã nhập khi save fail; focus tới lỗi đầu tiên. Không để success toast nếu API thất bại. |
| FORM-04 | Ngày dùng định dạng hiển thị thống nhất của app/locale (QA hiện dùng dd/mm/yyyy), payload theo API. Số lượng/giá/chiết khấu chấp nhận nhập hợp lệ, không để số 0 đầu gây khó sửa; backend tính tổng. |
| FORM-05 | Guided Deal/Quotation/Order trình bày thứ tự loại khách → khách/đại diện → Deal nếu phù hợp → sản phẩm/giá → kiểm tra/lưu. Trường phụ thuộc có hướng dẫn và validation theo context; đổi Company/Deal không âm thầm ghi đè Contact, nguồn hoặc snapshot. |
| LOOK-01 | **Một ô search cho một lựa chọn.** Combobox đã cho gõ tìm kiếm thì không thêm search thứ hai trong popup; nếu trigger chỉ để mở, popup có một search là đủ. |
| LOOK-02 | Dropdown lookup/search rộng theo field; khi field hẹp và nội dung cần rộng hơn, trong modal có thể mở tới khoảng **80% chiều rộng nội dung modal** (tỷ lệ 8:10), giới hạn theo viewport. Search bên trong dùng 100% chiều rộng popup. Không ép rộng 80% cho select đơn giản như Status. |
| LOOK-03 | Hiển thị tên nghiệp vụ chính, metadata phụ có ích để phân biệt. Không hiển thị hash/internal ID dưới tên Company/Contact/Lead mặc định; chỉ dùng ID nếu cần phân biệt và không có thông tin tốt hơn, hoặc vùng kỹ thuật/copy ID được phép. Mã báo giá/đơn/SKU có ý nghĩa nghiệp vụ vẫn hiển thị. |
| LOOK-04 | Product/Variant: tên sản phẩm chính, SKU/variant phụ; tìm theo cả tên và SKU. Company/Contact: tên chính, email/điện thoại/mã số thuế/công ty phụ khi hữu ích và được phép. Không lặp cùng thông tin hai lần. |
| LOOK-05 | Lookup có loading, empty, error + Retry, selected state, keyboard navigation. Search server-side khi dữ liệu lớn; debounce khoảng 250–350ms, bỏ response cũ, không giới hạn âm thầm vào trang đầu. |
| LOOK-06 | Chỉ trả hồ sơ được phép đọc. Company nhiều Contact: hiển thị đúng danh sách thuộc Company, không tự chọn ngẫu nhiên; một Contact hợp lệ: prefill theo spec. Khi đổi Company, xóa Contact không còn hợp lệ. |
| LOOK-07 | Nếu dữ liệu tham chiếu chưa có, hiển thị empty state và Create/Manage liên quan khi có quyền; ưu tiên tạo ngay hoặc quay lại giữ draft. Không ép tạo Category giả để vượt validation; việc Category optional cần nghiệp vụ duyệt. |
| LOOK-08 | Với tập lớn, server search và pagination 20–30 mục/trang; Load more phải hiển thị được trang 2/3 qua component thật, không bị maxOptions/slice cắt. Giữ selection khi tải thêm; đổi query/context hủy hoặc bỏ response cũ; cursor/next_start theo offset backend, không theo số mục sau lọc. Backend kiểm quyền ở mỗi trang. |

**Ví dụ:** chọn `Hòa Ký Comp` hiển thị tên, không cần `mskv2bqb8v` dưới tên; chọn `Tư vấn KH` hiển thị tên trước, `PRD-00003` sau. ID vẫn giữ nguyên trong model, API, route và liên kết database.

## 5. Danh sách, bảng và hồ sơ chi tiết

- LIST-01: click toàn bộ vùng không tương tác của dòng để mở detail (Contacts, Companies, Leads, Deals nếu phù hợp); tên hồ sơ vẫn là link có thể focus bằng bàn phím. Checkbox, menu, Edit/Delete và link riêng không được kích hoạt row navigation. Có hover/focus rõ.
- LIST-02: cột tên nghiệp vụ ưu tiên bên trái; số và tiền căn phải; header, dữ liệu và trạng thái thống nhất. Truncate tên dài có cách xem đầy đủ; không dùng internal hash làm tiêu đề.
- LIST-03: search/filter có empty state phù hợp, giữ tiêu chí khi Back, reset trang khi filter đổi. Count phải phản ánh dữ liệu thực tế có quyền; không hiển thị 0 khi request lỗi.
- LIST-04: bảng nhiều cột có thể scroll trong vùng bảng, không làm toàn trang tràn ngang. Cột hoặc action quan trọng phải tiếp cận được; không lấp bởi sidebar.
- DETAIL-01: related panel hiển thị đúng tên và link được phép tới Contact/Company/Deal/Quotation/Order. Link Source Quotation đủ tương phản; ưu tiên tên Deal thay ID. Không tạo liên kết đến record ngoài quyền.
- DETAIL-02: trường read-only và trạng thái cuối phải rõ; không hiển thị Edit/Save/Confirm nếu không hợp lệ. Mở lại/chuyển tab/reload không mất lịch sử hoặc nhầm hồ sơ.

## 6. Loading, empty, error, permission và phản hồi

| Tình huống | UI phải làm |
|---|---|
| Đang tải | Skeleton/spinner phù hợp; chặn thao tác phụ thuộc dữ liệu chưa sẵn sàng. |
| Không có dữ liệu | Thông điệp cụ thể, CTA phù hợp nếu có quyền; phân biệt chưa có dữ liệu và không có kết quả tìm kiếm. |
| 403 / ngoài quyền | Access denied + thông điệp ngắn + Back to list; không lộ dữ liệu hồ sơ, HTML, traceback hoặc toast kỹ thuật trùng. |
| 404 / không tồn tại | Thông báo an toàn theo policy backend, không tiết lộ sự tồn tại hồ sơ bị hạn chế. |
| Network/server failure | Thông báo dễ hiểu + Retry nếu an toàn, không giả empty/0. |
| Thành công | Toast ngắn, dữ liệu/trạng thái thực được cập nhật hoặc refresh. |
| Thiếu cấu hình | Nêu cấu hình cần thiết và hướng xử lý đúng role; không giả success, không yêu cầu hiển thị credentials. |

ERR-01: ưu tiên `frontend/src/components/RecordLoadError.vue` và `frontend/src/utils/recordErrors.js` đã có trong B01 diff; xác minh bản hiện tại trước khi tái sử dụng. Bắt lỗi API đúng cấu trúc, HTTP method và quyền; không che lỗi bằng fallback 0. Không tắt toàn bộ toast chung chỉ để loại toast trùng của một trường hợp.

## 7. Trạng thái, dữ liệu và nghiệp vụ liên module

- DATA-01: status badge có chữ rõ, dùng semantic color; không dùng màu là tín hiệu duy nhất. Trường trạng thái read-only phải hiển thị giá trị thật (ví dụ CONVERTED), không blank hoặc cho chọn transition trái phép.
- DATA-02: form context từ Contact/Company/Deal chỉ prefill dữ liệu hợp lệ; không tự ghi đè customer khác, không mở quyền mới để lookup chạy. Primary Owner, technical owner và assignee là khái niệm khác nhau; mặc định theo contract, không tự đổi owner khi chuyển hội thoại.
- DATA-03: báo giá/đơn đã lưu giữ snapshot khách hàng, sản phẩm, giá, số lượng, discount và total theo contract. Giá catalog/Price List hiện tại không tự thay đổi chứng từ cũ. Show rõ nguồn giá; PDF và email attachment phải phản ánh đúng dữ liệu được lưu, gồm Terms & Conditions khi đã nhập.
- DATA-04: action status thực thi đúng state machine và quyền backend; Create Order chỉ xuất hiện khi hợp lệ, Open Order mở đúng đơn đã tạo. Không coi Mark as Sent là SMTP delivery; không coi Accepted Quotation là Completed Order.
- DATA-05: một hội thoại có cùng trạng thái và lịch sử ở Inbox/Lead/Contact/Company/Deal trong phạm vi được phép. Dùng chung action component/API; kiểm tra quyền sau Transfer/Resolve; phân biệt MOCK với LIVE.
- DATA-06: đề xuất mới về Contact thuộc Company (ưu tiên Company hay Personal), owner mặc định, Category optional, metadata Mark as Sent là **quyết định nghiệp vụ**, cần cập nhật spec trước khi code. UI standard không tự phê duyệt schema/migration hoặc thay đổi chính sách quyền.

## 8. Responsive và accessibility — gate trước khi bàn giao UI

Chrome zoom 100% là điều kiện nghiệm thu bắt buộc, không chỉ chụp màn hình sau khi zoom nhỏ.

| Viewport CSS đề xuất | Cần kiểm tra |
|---|---|
| 1440×900 | Desktop tiêu chuẩn, sidebar mở, list/detail/form đầy đủ. |
| 1366×768 | Laptop, dialog dài, footer và action bar không mất. |
| 1024×768 | Chiều ngang hạn chế: wrap/reflow, panel và bảng không che nút. |
| 390×844 | Smoke layout hẹp: form một cột, dialog và action tiếp cận được; nếu full mobile chưa trong scope thì ghi hạn chế thay vì tuyên bố mobile PASS. |

- RES-01: layout co giãn bằng flex/grid, `min-width: 0`, max-width và overflow đúng container. Không dùng fixed width lớn hơn vùng nội dung. Popover không vượt viewport, có flip/shift hoặc scroll phù hợp.
- RES-02: dialog dài phải cuộn được đến cuối; action/footer luôn tiếp cận bằng chuột và bàn phím. Sidebar hoặc Related panel không đè action bar. Test cả trường hợp dữ liệu dài và nhiều dòng sản phẩm.
- RES-03: không mất action khi role được phép. So sánh cùng role, cùng status, cùng dữ liệu ở viewport khác nhau để phân biệt lỗi layout với ẩn đúng quyền.
- A11Y-01: label gắn đúng input, focus visible, keyboard operable, thông báo lỗi có accessible text; không chỉ dựa màu hoặc hover. Kiểm tra text zoom 200% cho màn hình được sửa, ghi rõ hạn chế còn lại; bảng dữ liệu phức tạp có thể scroll riêng.
- A11Y-02: dùng cơ chế dịch `__()`/i18n hiện hành cho label và message mới, theo ngôn ngữ module hiện tại; kiểm tra tên tiếng Việt, chuỗi dài và định dạng ngày/tiền. Không tự đổi toàn bộ app sang tiếng Việt trong batch khác.
- **GLB-01 (Lookup & Dropdown sạch — `UI-27`, `UI-30`, `UI-32`):** Mọi khung tìm kiếm / popover gợi ý (`Link.vue`, `Autocomplete`, `[role="listbox"]`, `[role="menu"]`) khóa chiều rộng theo ô bấm (`max-w-[calc(100vw-2rem)]`), bo góc `rounded-lg`, **đổ bóng nhẹ (`shadow-md`)**, **viền mảnh `border-t border-outline-gray-1`** phía trên `× Bỏ chọn`, **cấm thanh cuộn ngang** (`overflow-x-hidden`). Chuẩn 2 dòng cho lookup: **Dòng 1** = Tên đầy đủ; **Dòng 2** (`min-w-0 truncate`) = tối đa 2 trường định danh ngăn bằng `·` — **TUYỆT ĐỐI cấm lộ hash ID nội bộ (`kqs...`, `en0...`, `epl...`)**. Mọi `User` lookup phải chuẩn hóa filter dict cho Frappe `search_widget` (0 lỗi 500, 0 danh sách rỗng).
- **GLB-02 (List footer count — always visible):** Mọi trang danh sách (`ListView` lẫn `<table>`) bắt buộc dùng `ListFooterBar.vue` trong container single-root `flex h-full min-h-0 flex-col` để luôn hiện `Đã hiển thị X/Y <đối tượng>` và không bị `overflow-hidden` cắt (`rect.bottom <= window.innerHeight`).
- **GLB-03 (Resizable columns):** Mọi bảng dữ liệu chính (`DealsListView`, `FrappeLeadsListView` qua `useListViewColumnResize`, và bảng `<table>` qua `useResizableColumns`) phải kéo giãn cột thật bằng chuột, lưu `localStorage` theo `dt_col_widths_<viewKey>`.
- **GLB-04 (Uniform chevron `∨` ↔ `^`):** Mọi select, dropdown, accordion và mục thu gọn dùng chevron xuống `∨` khi đóng và xoay `rotate-180` lên `^` khi mở (không dùng tam giác `▶`).
- **GLB-05 (Tab bar horizontal scrollbar):** Mọi thanh tab ngang có nhiều tab phải hiển thị thanh trượt ngang mảnh, dễ kéo (Light/Dark Mode), không ẩn scrollbar (`h-0`).
- **GLB-06 (Translated stage/status display):** Mọi tên stage mặc định và enum trạng thái phải bọc `__(...)` khi hiển thị (giữ nguyên key gốc trong DB/API); 0 token tiếng Anh lọt khi giao diện ở chế độ `vi`.
- **GLB-07 (Single-layer popover & Clear label):** Cấm lồng 2 popover vào nhau (`AssignToBody.vue` gom thành 1 card trắng `320px` có danh sách inline); nút/toggle phải đủ tương phản chữ/nền; thống nhất nút bỏ chọn là `Bỏ chọn` (`Clear Selection`).
- **GLB-08 (Unified Date/Time & User Preferences — `UI-28`):** Mặc định toàn hệ thống hiển thị ngày `DD/MM/YYYY` và ngày giờ `DD/MM/YYYY HH:mm` (cấm lộ `00:00:00`, micro-giây `.xxxxxx` hay ISO thô). Đọc từ `useDatePreferences` (`localStorage`) cho phép user tự chọn kiểu ngày (`DD/MM/YYYY`, `YYYY-MM-DD`, `MM/DD/YYYY`) và kiểu giờ (`24h`/`12h`). Mọi `<th>` bắt buộc `white-space: nowrap`.
- **GLB-09 (Standard DatePicker + Keyboard Entry — `UI-35`):** 100% ô chọn ngày/giờ toàn hệ thống dùng `DoubleTDatePicker.vue` (cấm `<input type="date">` / `datetime-local` native); bắt buộc cho phép **gõ trực tiếp từ bàn phím** theo định dạng đang chọn (parse & emit ISO khi gõ/blur/Enter) song song với chọn chuột trên popup lịch. Ẩn spinner native trên mọi ô nhập tiền tệ (`.dt-currency-input`).
- **GLB-10 (Actionable error/warning badges):** Mọi badge/pill bắt buộc `whitespace-nowrap shrink-0`; mọi badge báo lỗi/cảnh báo (*Cần chú ý*, `AI / n8n: Thất bại`...) dùng `StatusDetailPopover.vue` cho phép bấm xem chi tiết lý do và nút hành động xử lý ngay tại chỗ.
- **GLB-11 (Timeline Pills & No Duplicate Status — `UI-26`):** Pill lọc kênh active trên `CustomerTimelinePanel.vue` nổi bật rõ (`--dt-royal-soft` / `--dt-royal`), có số đếm đồng bộ mọi kênh (gồm `Ghi chú`). Trên trang chi tiết Deal/Entity cấm hiện lặp 2 nhãn trùng nghĩa (`LOST · LOST` hoặc `LOST` + `THẤT BẠI`); bọc `__(...)` 100%.
- **GLB-12 (Unified 360° Layout, Modal Create & Single Footer — `UI-29`, `UI-31`, `UI-34`):** Mọi trang chi tiết (`Lead`, `Deal`, `Contact`, `Company`) thống nhất đặt cột **Thông tin hồ sơ & Nhãn** ở **bên PHẢI**, vùng Tab/Timeline ở **bên TRÁI**; email/URL dài không bẻ cụt xấu. Nút `+ Thêm mới` ở trang danh sách (gồm `/notes`) mở **Popup (Modal)**, preview nội dung không lộ HTML thô (`<p>...</p>`). Mỗi trang danh sách chỉ hiển thị **đúng 1 dòng** `Đã hiển thị X/Y...`.
- **GLB-13 (No Native Browser Dialogs):** Cấm tuyệt đối `window.alert`, `window.confirm`, `window.prompt` trên toàn hệ thống. Mọi thao tác xác nhận hoặc nhập nhanh bắt buộc dùng `useAppDialog` (`appConfirm`, `appPrompt`) + `DoubleTDialogHost.vue` (popup/modal chuẩn DoubleT CRM).
- **GLB-14 (Horizontal Tab Auto-Scroll, Chevron State & User Full Name Everywhere):** Thanh tab cuộn ngang khi chọn tab gần mép phải tự động `scrollIntoView({ inline: 'center' })` để hiện trọn vẹn tab đang chọn và hé tab kế tiếp. Mọi hộp chọn khi mở phải xoay chevron hướng lên (`^`, `rotate-180`), đóng hướng xuống (`v`). Mọi bảng, thẻ thông tin và báo cáo (`Người phụ trách`, `Người thực hiện`, `Nhân viên`) bắt buộc hiển thị `full_name`, không lộ email thô lẫn lộn với tên.
- **GLB-15 (Scroll Position Restore & Crisp Control Borders):** Khi rời trang Báo cáo để mở hồ sơ liên kết (Deal/Lead/Contact/Quotation/Order/Task) rồi quay lại (bằng nút Quay lại trên giao diện hoặc Back trình duyệt), trang Báo cáo phải **khôi phục đúng vị trí cuộn cũ** và giữ nguyên bộ lọc đang chọn. Mọi ô nhập liệu & hộp chọn ở trạng thái bình thường bắt buộc có **viền mảnh rõ nét** (`1px solid var(--dt-border-strong)` Light / `rgba(148,163,184,0.35)` Dark), không để tình trạng chưa focus thì mất viền.

## 9. Component reuse — bản đồ định vị ban đầu

| Nhu cầu | Điểm bắt đầu tìm trong source |
|---|---|
| Button, Dialog, FormControl | `frappe-ui` và wrapper/theme đã có trong frontend. |
| Lookup | Component `Link` được dùng trong `DealCreateView.vue`; xác minh import, props và wrapper thật trước khi sửa. |
| Create Deal | `frontend/src/pages/DealCreateView.vue`, `DealsView.vue`, `ContactDetailView.vue`, `DoubleTEntityDetail.vue`, `frontend/src/utils/dealContext.js`. |
| Record error | `frontend/src/components/RecordLoadError.vue`, `frontend/src/utils/recordErrors.js`, `frontend/src/data/document.js`. |
| Zalo actions | `frontend/src/components/Zalo/ZaloConversationActions.vue`, `ZaloRecordChat.vue`, `ZaloCustomerDetails.vue`. |

Các đường dẫn trên xuất hiện trong diff B01/B02 đã cung cấp. Không phải inventory toàn repo. Trước khi sửa component chung, kiểm tra callers bằng Graphify và source, tránh tác động ngoài batch. Nếu chưa có shared component phù hợp, đề xuất wrapper nhỏ trong app, không fork framework.

## 10. Acceptance checklist và handoff

Mỗi batch sửa UI chọn 3–5 tiêu chí cụ thể dưới đây, gắn test/evidence thực tế, không chạy audit toàn app mặc định.

- [ ] UI-A01 — Reuse: form/button/dialog/lookup cùng nghiệp vụ dùng component thống nhất; không thêm duplicate implementation; các điểm vào prefill đúng context.
- [ ] UI-A02 — Interaction: list row, breadcrumb, back, tab mặc định/deep link, cancel, search, keyboard và state chuyển đúng trong phần bị ảnh hưởng.
- [ ] UI-A03 — Data & permission: backend validation giữ nguyên; user đúng quyền thao tác được, ngoài quyền bị chặn; loading/empty/error phân biệt; snapshot/state đúng nếu liên quan.
- [ ] UI-A04 — Responsive: màn hình và action đã sửa hoạt động ở 1440×900 và 1366×768 tại Chrome 100%; kiểm 1024/hẹp nếu ảnh hưởng; không có nút bị cắt, dropdown tràn hoặc dialog không cuộn được; contrast/focus đạt.
- [ ] UI-A05 — Evidence: focused tests và build nếu cần; ghi baseline, branch, test command/result, site, role, viewport, record QA hoặc screenshot đã khử dữ liệu nhạy cảm; browser NOT RUN cho phần chưa có evidence.

Mẫu handoff ngắn:

```text
UI standard: v1.0 / rule IDs áp dụng
Batch / branch / worktree / baseline / diff identity:
Shared components reused / callers affected:
Acceptance UI-Axx: PASS | FAIL | NOT RUN | BLOCKED_ENV — evidence
Manual retest: URL, role, viewport/zoom, thao tác, expected result
Ngoài scope / SPEC_GAP / rủi ro / bước tiếp:
```

Không xem build PASS là UI PASS. Browser manual do người dùng theo workflow hiện tại; tự động test chỉ chứng minh phần đã chạy. P1 (chặn thao tác hợp lệ, sai dữ liệu, sai quyền) phải được review trước merge; P2 (nhất quán, tiện dụng) có thể defer có lý do. Chỉ cập nhật Checklist dựa trên kết quả thật.

## 11. Liên hệ các lỗi đã ghi nhận (không tự triển khai backlog)

| Finding | Quy tắc phòng ngừa |
|---|---|
| B01 UI-01/02/03/04/05/06/07 | DATA-01, LIST-03, LOOK-03, ERR-01, NAV-03/04, DLG-03, DATA-05. Tên Deal phân biệt bằng tên Company/Contact khi spec yêu cầu. |
| B01 UI-08/09 | LOOK-02/03 — dropdown rộng và ẩn technical ID mặc định. |
| B02 UI-01/02/03 | NAV-02/03, FORM-02, DATA-02/06. |
| B02 UI-04/05/06 | BTN-02, LOOK-07, DATA-06. |
| B02 UI-07/15 | BTN-01/02/03, DLG-01/02/03, DATA-04. |
| B02 UI-08/09/10 | DETAIL-01, NAV-04/05, contrast. |
| B02 UI-11/12 | DATA-02/06, LIST-01. |
| B02 UI-13 | BTN-03, RES-01/02/03 — tái hiện trước khi kết luận lỗi. |
| B02 UI-14 | LOOK-01/02/04 — một search, tên trước SKU. |
| B02 R02-01 | DATA-03 — PDF thiếu Terms & Conditions; lỗi cần sửa theo review. |

Email gửi thật trên QA còn BLOCKED_ENV tại đợt test B02; lỗi projection lịch sử Email đã được ghi nhận chuyển B03. Hai việc này không tự trở thành yêu cầu refactor UI.

## 12. Kích hoạt quy chuẩn trong workflow hiện có

Sau khi nhóm duyệt file, lưu tại `docs/architecture/UI_DESIGN_STANDARD.md`. Thêm **một mục ngắn** vào `AGENTS.md` (không ghi đè nội dung hiện có):

```md
## Quy chuẩn UI/UX (bắt buộc)
- Mọi task sửa hoặc tạo frontend/UI, kể cả lệnh batch ngắn, phải đọc `docs/architecture/UI_DESIGN_STANDARD.md` sau bước xác định scope và đọc Graphify, trước khi sửa source.
- Reuse component/theme hiện có; không tạo pattern trùng. Áp dụng các rule ID liên quan, chọn 3–5 acceptance cụ thể, focused tests và handoff bằng chứng. Manual browser do người dùng theo workflow hiện tại; không nâng acceptance khi chưa có evidence.
- Không tự refactor ngoài scope hay thay đổi nghiệp vụ/quyền; ghi SPEC_GAP/backlog nếu cần.
```

Thêm link vào `docs/INDEX.md` trong nhóm Architecture/Frontend phù hợp; nếu có skill `.agents/skills/doublet-workflow/SKILL.md`, thêm một tham chiếu bắt buộc đọc chuẩn này cho task frontend. Không nhân bản toàn tài liệu vào AGENTS, skill, từng batch MD hoặc prompt. Reviewer dùng cùng rule IDs khi ghi finding; cập nhật chuẩn ở đúng một nguồn.

Việc thêm file và tham chiếu là thay đổi docs-only, có thể review riêng rồi dùng trên các branch đang phát triển theo quy trình Git an toàn. Không cần tự merge/push hoặc làm lại các test nghiệp vụ chỉ vì bổ sung quy chuẩn. Quy chuẩn có hiệu lực thực tế khi đã được đưa vào checkout mà agent dùng, được agent đọc và được kiểm tra trong review; file đứng riêng không tự ngăn mọi lỗi UI.


### GLB-16 — Hộp chọn chuẩn bo tròn & đổ bóng nhẹ toàn hệ thống
- Toàn bộ hộp chọn, dropdown và bộ lọc trên mọi màn hình (kể cả trang Cài đặt, Tích hợp, Báo cáo và Hộp thoại) dùng chuẩn giao diện thống nhất: bo tròn góc `rounded-lg` (`0.5rem`), viền mảnh rõ nét (`#C5CFE8` ở Light Mode, `rgba(148,163,184,0.38)` ở Dark Mode), đổ bóng nhẹ (`shadow-sm` cho trigger, `shadow-md` cho danh sách thả xuống).
- Không dùng hộp chọn góc vuông thô mặc định của trình duyệt. Khi bấm mở, danh sách thả xuống nổi ở lớp trên cùng (`z-[60]`), căn khớp ô bấm, không đẩy nhảy các ô liền kề, và mũi tên chevron xoay lên `^`.
- Nút `Quay lại Tích hợp` và thanh tab ngang trên các trang tích hợp (`WooCommerce`, `n8n`, `Webhooks`) phải đồng bộ cùng một kiểu nút pill viền mảnh và tab gạch chân.
