# B05 · Handoff review · 02/12/2026

Branch feat/chat-realtime từ main 7b02203. QA qa-pr42.localhost:18085, Socket.IO qa-pr42.localhost:19085. Owner Thư. Status **REVIEW PENDING**.

| Acceptance | Kết quả |
| --- | --- |
| RT-01 · Inbound MOCK live refresh | **PASS manual** tin mới và danh sách Inbox, Thư xác nhận. Record-scoped fetch/same history **PASS focused backend**. |
| RT-02 · Stable ID / duplicate | **PASS manual** không trùng. Message suite **PASS 7/7**, merge frontend focused **PASS**. |
| RT-03 · Load older và tin mới | **PASS focused component**. Vue setup của đúng bundle chạy với request load older bị giữ, rồi có refresh đang chờ. Sau release request, lịch sử giữ đủ 5 ID theo thứ tự với mỗi ID một lần. Ca bổ sung khi đổi từ hội thoại A sang B lúc HTTP lịch sử A pending cũng PASS: dữ liệu A trả về trễ và refresh đang chờ không ghi đè B. Component 2/2. [Manual RT-03](../testing/CROSS_MODULE_ACCEPTANCE.md#rt-03--manual-bổ-sung-trên-qa) riêng vẫn NOT RUN. |
| RT-04 · Reconnect và fallback | **PASS manual** cả reconnect lẫn fallback khi Socket.IO mất. Multi-page backfill và permission failure **PASS focused frontend**. |
| RT-05 · Transfer và revoke | **PASS manual** người cũ mất quyền. Backend kiểm role/record scope và event rỗng cho tổng 15/15 tests. |
| RT-06 · MOCK/LIVE | MOCK vẫn dùng nguồn và API hiện có. Provider LIVE **NOT RUN**, ngoài phạm vi. |

Backend 15/15, Node 5/5, RT-03 component 2/2, Vite build và transport handshake **PASS** trên runtime QA. Scope B05 giữ schema, identity, DocPerm và inbox/record Conversation/Message source.

Evidence, diff source, delta Socket.IO QA và lệnh tại ~/frappe-crm/handoffs/2026-12-02-b05-realtime. B05 chưa commit/push. Chờ review độc lập trước FINALIZE.

## 03/12/2026 · FIX F01–F03 · REVIEW PENDING

| Finding | Thay đổi |
| --- | --- |
| F01 | Phân loại 401/403/404 theo Frappe UI; 5xx giữ trạng thái có thể thử lại. Tạm ẩn dữ liệu chưa tái xác minh sau lỗi tải. Khi backend từ chối, bỏ cache của hội thoại, preview, thread, draft, customer details và các thao tác liên quan. |
| F02 | Refetch tuần tự, gộp tín hiệu và retry 1/2/4 giây kể cả khi socket Connected. Hủy timer khi rời màn hình; có Retry và trạng thái Connected/Reconnecting/Offline. |
| F03 | Regression Vue duy trì cho load older xen realtime, đổi A → B và 503 → 403. Giữ stable ID và vị trí đọc khi realtime cập nhật. |

Inbox và record Chat tiếp tục dùng cùng component thread, action và API permission-scoped. Kết quả manual của Thư được ghi ở mục bên dưới. B04 review lại trên main 4fd41de và QA0 main cutover có gate riêng. Evidence 02/12 ở trên thuộc revision cũ.

## Manual PASS 8/8 · Chờ review độc lập · 03/12/2026

Thư xác nhận **PASS 8/8**, RT01–RT06 và UI01–UI02, trên qa-pr42.localhost:18085 với release b05-b04-b02.TJH7UNOW. Không ghi nhận lỗi. UI desktop/mobile PASS theo phạm vi Thư đã kiểm; báo cáo không tách số đo từng viewport hoặc mức zoom.

| Mã manual QA 03/12 | Kết quả |
| --- | --- |
| RT01 · Inbound MOCK và refresh Inbox/thread | **PASS** |
| RT02 · Stable ID và dedupe | **PASS** |
| RT03 · Load older và realtime khi đổi hội thoại | **PASS** |
| RT04 · Reconnect và fallback | **PASS** |
| RT05 · Retry khi API lỗi | **PASS** |
| RT06 · Transfer và thu hồi quyền | **PASS** |
| UI01–UI02 · Desktop/mobile, Inbox và record Chat theo phạm vi kiểm | **PASS 2/2** |

Mã manual QA 03/12 là mã của lượt nghiệm thu này. Trong CROSS_MODULE_ACCEPTANCE, RT-05 là Transfer và RT-06 là trạng thái MOCK khi LIVE chưa cấu hình. Kết quả 8/8 ghi nhận đúng lượt manual do Thư xác nhận; provider LIVE chưa thử.

## Định danh bản đã kiểm

- Main B02 4fd41de6177f53ba2d966be377a9dfeef7c74cfd; worktree feat/chat-realtime tại baseline 7b02203c5e5503abf0aaec2b2ac7d6049353d80d.
- B04+B02 tree 9bc6cecb204509a3e43c29d225fdf95474b36b2e; tree source B05 trên candidate này **5ba45b8988b45ea5f7fc7a7473450488253d1681**. Cả 13 file overlay từ diff gốc khớp byte giữa Git tree, release QA và worktree B05.
- SHA-256 manifest của bundle 111 tệp **db0a19dda4dcf3e9ec0d27528b9e2a76665ce699d019a1661705a4b8bd6d95de**. Đối chiếu manifest 111/111 PASS; SHA-256 HTML entry **4e8155399af6365959c982ba24f4715f0585ea29e183a61da77b80007edb22c9**.
- Evidence runtime giữ riêng. HTTP asset 6/6, Socket.IO polling 200/upgrade 101, Guest HTTP 403 trên 5 API. Lượt manual của Thư là browser evidence. LIVE không thuộc scope.

## Regression F01–F03

| Finding | Evidence giữ theo tree đã kiểm |
| --- | --- |
| F01 · Access/revoke | Node kiểm httpStatusCode 401/403/404 và 5xx vẫn retryable; component kiểm 503 → 403 xóa history và draft. Backend conversion/transfer permission 1/1 và event 3/3. Manual QA RT06 PASS. |
| F02 · Retry | Node kiểm khi socket Connected, gộp trigger, backoff 1/2/4 giây và dọn timer/listener khi unmount. Manual QA RT05 PASS; RT04 ghi nhận reconnect/fallback. |
| F03 · Load older và stale response | Component kiểm merge theo stable ID và load older xen realtime, A trả trễ không ghi đè B. Manual RT02/RT03 PASS. |

Frontend unit/component **10/10** với Node 22 và bốn test file zaloRealtime, zaloThread, zaloRealtimeRetry, zaloIdentity. Backend tích hợp **4/4** trên qa-pr42.localhost gồm test_zalo_realtime 3/3 và converted-history permission matrix 1/1. Vite production build PASS, 2.494 modules; giữ cảnh báo chunk > 500 kB. B05 không đổi schema, theme hoặc quyền ngoài scope; giữ MOCK và Conversation/Message làm nguồn.

UI standard áp dụng NAV-06, BTN-03, ERR-01, DATA-05, RES-01–03 và A11Y-01 trong phạm vi manual. Tham chiếu Inbox và record Chat, dùng lại LayoutHeader, ZaloConversationThread, ZaloConversationActions, ZaloCustomerDetails, Button và Badge.

## FIX F04/F05 · HANDOFF

Review vòng trước đã xem phần sửa F01–F03; utility độc lập 4/4 PASS theo người review. F04/F05 chờ review revision mới.

| Finding | Thay đổi và evidence |
| --- | --- |
| F04 · Realtime trong regular fetch | Thread giữ một lượt refresh chờ trên cùng request/context; khi fetch đang chạy kết thúc, gộp các tín hiệu thành một fetch kế tiếp. Thay conversation/context hoặc mất quyền sẽ bỏ hàng đợi cũ. |
| F04 · Regression | Hai ca tái hiện fail trên code cũ. Sau sửa, zaloThread.test.mjs PASS 7/7, gồm regular fetch, 10 invalidation gộp một lượt, đổi conversation, đổi record context, load older/dedupe và 503 → 403 hủy refresh chờ. |
| F05 · Mã manual | QA 03/12 RT05 Retry khi API lỗi; RT06 Transfer và thu hồi quyền. Giữ spec CROSS_MODULE_ACCEPTANCE và trạng thái LIVE. |

Giữ evidence manual 8/8 trên preview ngày 03/12. Browser retest F04 trên revision mới đang chờ, chỉ chạy regular fetch xen invalidation, coalesce và đổi context trong Inbox/record Chat. FINALIZE và một Draft PR dự kiến theo review revision này.

## FINALIZED · ACCEPTED

Thư xác nhận review F01–F05 ACCEPTED. Manual 8/8 PASS trên preview trước sửa F04. Retest browser F04 2/2 PASS trên QA release b05-f04-fb24ec8.yKIq1MuI, source tree fb24ec8b76014ee8f474b9f18cdd36c53a14ebce. Giữ regression thread 7/7 và Vite build PASS; runtime QA checksum 112/112, HTTP assets 6/6, polling 200, WebSocket upgrade 101 và Guest 403 trên năm API đọc.

Review tree 7102c0cbf50a8ddaef2e88260a7323fe89c1114d đã đối chiếu với base dd26cd776ac34a0edf54ea397973a0be200e769f. Lượt FINALIZE chỉ bổ sung tài liệu evidence. RT05 của manual QA là Retry, RT06 là Transfer; provider LIVE và schema/quyền giữ scope hiện có. Merge và QA0 cutover có phê duyệt riêng.
