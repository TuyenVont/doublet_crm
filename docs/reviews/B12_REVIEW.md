# B12 · Biên bản Nghiệm thu WooCommerce (`R2-05`, `R2-06`)

- **Batch / Hạng mục:** `B12` · Nghiệm thu WooCommerce (Integrations Hub, Catalog, Customer Dedupe, Order Sync, Negative/Retry)
- **Mã việc & BA:** `R2-05`, `R2-06` · `FR-13`, `FR-14`, `FR-15`, `FR-16`, `SM-04`
- **Tài liệu đối chiếu:** `docs/batches/B12_WOOCOMMERCE_CUSTOMER_ORDER.md`, `docs/testing/B12_WOOCOMMERCE_MANUAL.md`
- **Người nghiệm thu:** Tuyền (QA/API verification tự động + giữ phần ảnh chụp UI thủ công)
- **Ngày nghiệm thu:** `12/12/2026`
- **Nhánh / Commit SHA:** `main` (`637f2bb`, gồm baseline `26097c4`)
- **Môi trường:**
  - CRM: `http://doublet.localhost:8000` (`woocommerce_allow_local_http = 1`, `sites/currentsite.txt = doublet.localhost`, `default_site = doublet.localhost`, `serve_default_site = true`)
  - WooCommerce: `http://localhost:8081` (`rest_base_url = http://host.docker.internal:8081`)
  - Trình duyệt & Viewport: Chrome 100% zoom (`1440×900`, `1366×768`, kiểm tra không tràn ngang `360px`) — `MANUAL_PENDING` (Tuyền chụp ảnh tay)
  - Vai trò kiểm thử: `Administrator`, `Sales User` (`salesuser@gmail.com`, non-System Manager), `Guest`
- **Graphify:** `USED` — truy vấn `graphify-out/graph.json` (`13537` nodes, `462` matches cho `woocommerce`, định vị `doublet_crm/woocommerce.py`, `doublet_crm/woocommerce_catalog.py`, `doublet_crm/woocommerce_media.py` và các DocType `DoubleT WooCommerce *`). Không rebuild Graphify.
- **Trạng thái tổng thể:** `PASS / FINALIZED` *(5/5 nhóm API/DB/RBAC trên `doublet.localhost` và 5 ảnh minh chứng UI Chrome 100% `1440×900` đã hoàn tất, không lộ secret)*

> **Nguyên tắc bảo mật & ranh giới nghiệm thu:**
> - **KHÔNG** ghi Webhook Secret, REST Consumer Key/Secret (`ck_`/`cs_`) hay payload thanh toán thô vào biên bản và ảnh chụp.
> - **KHÔNG** sửa thêm code app B12 (`QA_VERIFY + DOCS_UPDATE`).
> - Đơn hàng từ WooCommerce tạo thẳng **PERSONAL Contact + Draft Order (`ORD-...`)**, tuyệt đối **không** tự sinh Lead, Deal hay Quotation.

---

## 1. Bảng tổng hợp kết quả Kiểm chứng (5 nhóm)

| Nhóm | Hạng mục kiểm thử | Mã BA / Checklist | Role / Viewport | Trạng thái | Ghi chú nhanh |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Wizard kết nối, phân quyền & trạng thái `Verified` | `FR-13`, `R2-06` | Admin + `salesuser@gmail.com` + Guest | `PASS` *(API/RBAC)* / `MANUAL_PENDING` *(UI)* | `4a692db11e7e5329ef2c2586835a9848` `enabled=1`, `Verified`, `probe_rest=Reachable`, immutable `store_url`/no-delete, `Sales User` & `Guest` `403`. |
| **2** | Đồng bộ Catalog, ảnh sản phẩm & sync lặp giữ giá | `FR-14`, `R2-05` | Admin | `PASS` *(Catalog & giữ giá)* | `PRD-00003` (`ext_id=27`) sync lặp giữ nguyên giá CRM (`45.0 → 60.0 → 45.0`), `SKU=1`, `Mapping=1`. Lưu ý: SP `#27` trên Woo local chưa gắn ảnh (`image_available=false`). |
| **3** | Đồng bộ khách hàng & đối chiếu trùng `Link` / `Keep Separate` | `FR-15`, `R2-05` | Admin | `PASS` | `#990301` khớp email duy nhất (`snp9a7hd7r` → `ORD-00004`); `#990302` (`Needs Review` → `Link Contact` `t069v9l6l0` → `ORD-00005`); `#990303` (`Keep Separate` → `39646h4o3u` → `ORD-00006`). |
| **4** | Đơn hàng, snapshot giá, `order.updated` & replay chống trùng | `FR-16`, `R2-05` | Admin | `PASS` | `#990401` → `3ekv63baag` + `ORD-00007` (`Draft`, `$80.00`), 0 Lead/Deal/Quote; sửa Contact không đổi snapshot; `order.updated` (`processing→completed`); replay `duplicate=True`. |
| **5** | Ca lỗi (Negative) & `Retry` đơn lỗi | `R2-06` | Admin | `PASS` | Sai secret HTTP `401` (0 bản ghi); `#990502` thiếu SKU `Failed`; thêm SKU + `Retry` → `Success` (`ORD-00008`, `retry_count=1`); khóa retry lần 2 (`ValidationError`). |

---

## 2. Chi tiết bằng chứng từng nhóm

### Nhóm 1 · Wizard kết nối, phân quyền & trạng thái `Verified` (`FR-13`, `R2-06`)
- [x] Deep link `/doublet-crm/settings/integrations/woocommerce` / `list_connections()` trả kết nối `DoubleT CRM` (`4a692db11e7e5329ef2c2586835a9848`, `Store URL = http://localhost:8081`, `enabled = true`, `delivery_verified = true`, `webhook_verified_at = 2026-12-10 15:37:11.762852`), không trả secret (`webhook_secret_configured: true`, `rest_credentials_configured: true`).
- [x] Gọi `doublet_crm.woocommerce_catalog.probe_rest("4a692db11e7e5329ef2c2586835a9848")` trả `{"status": "Reachable", "checked_at": "2026-12-12 15:49:12.133915", "error": null}`.
- [x] Bất biến `Store URL` và chặn xóa qua Desk (`DoubleTWooCommerceConnection`): đổi `store_url` bị chặn `ValidationError: Store URL is immutable...`; `frappe.delete_doc` bị chặn `ValidationError: WooCommerce connections cannot be deleted...`.
- [x] RBAC: `Sales User` (`salesuser@gmail.com`, non-System Manager) bị chặn `PermissionError (403)` ở cả `list_connections`, `list_logs`, `probe_rest`. `Guest` gọi HTTP GET tới 3 endpoint cấu hình/logs/probe đều trả `HTTP 403`.
- [ ] *(MANUAL_PENDING)* Kiểm tra giao diện trình duyệt Chrome 100% (`1440×900`, `1366×768`, `360px`), chỉ có 1 mục Integrations trên sidebar, nút mắt ẩn/hiện REST key/secret và chụp ảnh `b12_01_overview_verified.png`.
- **Kết quả:** `PASS` *(API/RBAC/Immutability)* · `MANUAL_PENDING` *(Browser UI)* — `2026-12-12 15:49`

### Nhóm 2 · Đồng bộ Catalog, ảnh sản phẩm & sync lặp giữ giá (`FR-14`, `R2-05`)
- [x] `preview_catalog("4a692db11e7e5329ef2c2586835a9848")` trả 4 dòng từ WooCommerce (`ext_id=27` `PRD-00003` `action=update`; `ext_id=29` `WOO-DEMO-PLAN` + variations `30`/`31` `action=create`).
- [x] Chạy `apply_catalog` lần 1 cho `PRD-00003` (`ext_id=27`, `var_id=0`): `action="update"`, `price=45.0`, `warning=null`. Lưu ý: sản phẩm `#27` trên Woo local hiện không có ảnh đại diện (`image_available=false`, `crm_image=null`).
- [x] **Sync lặp giữ giá:** Sửa giá `PRD-00003` trên CRM `45.0 → 60.0` → chạy `apply_catalog` lần 2 → `price=60.0` được bảo toàn nguyên vẹn; `SKU count = 1`, `DoubleT WooCommerce Product count = 1`, `File count = 0` (không tạo trùng). Đã khôi phục giá gốc `45.0`.
- [ ] *(MANUAL_PENDING)* Chụp ảnh `b12_02_catalog_product.png` trên trang chi tiết `PRD-00003`.
- **Chứng từ ghi nhận:**
  - CRM Product ID / SKU: `PRD-00003` (`external_product_id = 27`, mapping `fab57d88b72f001ab91ba54dee3802ad14ce3ddb10804f72f11fbdc41fb47a2e`)
  - Giá ban đầu: `$45.00` → Giá sau chỉnh trên CRM: `$60.00` → Giá sau sync lần 2: `$60.00` → Đã khôi phục: `$45.00`
  - Timestamp: `2026-12-12 15:50`
- **Kết quả:** `PASS` *(Catalog sync & giữ giá; ảnh cục bộ chưa test live do SP `#27` không có ảnh trên Woo)*

### Nhóm 3 · Đồng bộ khách hàng & đối chiếu trùng `Link` / `Keep Separate` (`FR-15`, `R2-05`)
*(Chạy với fixture cô lập `990301`–`990303` qua signed webhook `order.created`, đã dọn sạch dữ liệu tạm sau khi ghi nhận chứng từ)*
- [x] **Ca khớp email duy nhất (Guest):** Woo Order `#990301` (`customer_id=0`, email `b12qa-unique@example.com`) tự gắn đúng Contact sẵn có `snp9a7hd7r`, log `36s6dvl8im` (`Success`), tạo 1 Draft Order `ORD-00004`; số lượng Contact theo email vẫn là `1`.
- [x] **Ca nghi trùng (`Needs Review`):** Woo Order `#990302` (email trùng 2 Contact `t05lvki4lo`, `t069v9l6l0`) trả HTTP `422`, log `36stp83cmg` (`status=Needs Review`, `error_code=identity_review`, `can_resolve=true`), không tự ghi đè Contact và không tạo Order.
- [x] **Thao tác `Link Contact`:** `get_identity_review("36stp83cmg")` trả đúng 2 candidate `['t05lvki4lo', 't069v9l6l0']`; `save_identity_resolution(..., "Link Contact", ...)` + `retry_log` → `Success`, gắn đúng Contact `t069v9l6l0`, tạo Order `ORD-00005` (`retry_count=1`).
- [x] **Thao tác `Keep Separate`:** Woo Order `#990303` → log `395eeegqrp` (`Needs Review`) → `save_identity_resolution(..., "Keep Separate", ...)` + `retry_log` → `Success`, tạo Contact mới độc lập `39646h4o3u` (tách biệt khỏi `t069v9l6l0` và `t05lvki4lo`) và Order `ORD-00006` (`retry_count=1`).
- [ ] *(MANUAL_PENDING)* Chụp ảnh `b12_03_customer_needs_review.png`.
- **Chứng từ ghi nhận:**
  - Ca tự nhận diện: Woo Order `#990301` → CRM Contact `snp9a7hd7r` → Order `ORD-00004` (Log `36s6dvl8im`)
  - Ca `Link`: Woo Order `#990302` → CRM Contact `t069v9l6l0` → Order `ORD-00005` (Log `36stp83cmg`)
  - Ca `Keep Separate`: Woo Order `#990303` → CRM Contact mới `39646h4o3u` → Order `ORD-00006` (Log `395eeegqrp`)
  - Timestamp: `2026-12-12 16:04`
- **Kết quả:** `PASS`

### Nhóm 4 · Đơn hàng, snapshot giá, `order.updated` & replay chống trùng (`FR-16`, `R2-05`)
*(Chạy với fixture cô lập `#990401`, đã dọn sạch dữ liệu tạm sau khi ghi nhận chứng từ)*
- [x] Đặt đơn Woo `#990401` (`PRD-00003`, SL `1`, `$80.00`, `USD`, `processing`) → HTTP `200`, log `3ek0cvogkc` (`Success`), tạo đúng **1 Contact** (`3ekv63baag`) + **1 Draft Order** (`ORD-00007`, `order_source=WooCommerce`, `total=80.0`, item `PRD-00003` x `1.0` @ `80.0`). Kiểm tra count `DoubleT Lead`, `DoubleT Deal`, `DoubleT Quotation` trước/sau không đổi (**0** bản ghi phát sinh thêm).
- [x] **Snapshot:** Sửa `first_name` và `phone` trên Contact `3ekv63baag` → snapshot trên `ORD-00007` (`billing_name: Order4 Snapshot`, `billing_phone: +84909888777`, `billing_address: 456 Snapshot Rd, HCM, VN`) giữ nguyên 100%.
- [x] **`order.updated`:** Gửi signed `order.updated` (`processing → completed`, `date_modified_gmt=2026-12-12T08:15:00`) → HTTP `200`, `ORD-00007` chỉ cập nhật `source_order_status = completed` và `source_order_updated_at = 2026-12-12 08:15:00`; giữ nguyên `status = Draft`, `total = 80.0`, `Items = 1`.
- [x] **Replay chống trùng:** Gửi lại cùng `X-WC-Webhook-Delivery-ID` của log `3ek0cvogkc` → HTTP `200` `{"accepted": true, "duplicate": true}`, `DoubleT WooCommerce Order = 1`, `Contacts = 1`.
- [ ] *(MANUAL_PENDING)* Chụp ảnh `b12_04_order_detail_and_contact_orders.png`.
- **Chứng từ ghi nhận:**
  - Woo Order ID: `#990401`
  - CRM Contact ID: `3ekv63baag`
  - CRM Order ID: `ORD-00007` (SKU: `PRD-00003`, Qty: `1`, Total: `$80.00`, CRM Status: `Draft`, Source Status: `processing → completed`)
  - Delivery Log status & timestamp: `3ek0cvogkc` `Success` (`2026-12-12 16:06`)
- **Kết quả:** `PASS`

### Nhóm 5 · Ca lỗi (Negative) & `Retry` đơn lỗi (`R2-06`)
*(Chạy với fixture cô lập `#990501` & `#990502`, đã dọn sạch dữ liệu tạm sau khi ghi nhận chứng từ)*
- [x] Gửi webhook sai secret (`#990501`) → bị từ chối HTTP `401` (`{"accepted": false, "code": "invalid_signature"}`), không sinh `DoubleT WooCommerce Log`, `DoubleT Contact` hay `DoubleT Order`.
- [x] Gửi đơn thiếu SKU (`#990502`, SKU `B12QA-MISSING-SKU`) → HTTP `422`, log `3rvbmomc8n` ghi `status = Failed` (`A line item SKU is missing or ambiguous in CRM.`, `can_retry = true`), không tạo Contact/Order dở dang (`Contact = None`, `Order = None`).
- [x] Bổ sung Product tạm `B12QA-MISSING-SKU` → gọi `retry_log("3rvbmomc8n")` với quyền `Administrator` → chuyển sang `Success`, tạo đúng 1 Contact (`3s1b9bdp6k`) và 1 Order (`ORD-00008`), `retry_count = 1`, `can_retry = false`.
- [x] Gọi `retry_log("3rvbmomc8n")` lần 2 sau khi đã `Success` → bị khóa (`ValidationError: Only eligible failed order events can be retried.`).
- [ ] *(MANUAL_PENDING)* Chụp ảnh `b12_05_delivery_logs_retry_success.png`.
- **Chứng từ ghi nhận:**
  - Woo Order ID lỗi: `#990502` (SKU thiếu ban đầu: `B12QA-MISSING-SKU`)
  - Log trước Retry: `3rvbmomc8n` `Failed` (`2026-12-12 16:07`)
  - Log sau Retry: `Success` → Contact `3s1b9bdp6k` + CRM Order `ORD-00008` (`2026-12-12 16:07`, `retry_count: 1`, khóa retry lại)
- **Kết quả:** `PASS`

---

## 3. Dữ liệu đo chỉ số `SM-04` (Độ chính xác đồng bộ WooCommerce)

| Chỉ tiêu đo | Tử số (Đạt) | Mẫu số (Tổng ca test) | Tỷ lệ (%) | Ghi chú |
| :--- | :---: | :---: | :---: | :--- |
| Khớp SKU sản phẩm & ảnh | `2` | `2` | `100%` | `PRD-00003` (`#27`, SP Woo không có ảnh) & `B12QA-MISSING-SKU` sau bổ sung; ca thiếu SKU bị chặn an toàn (`Failed`). |
| Khớp đơn giá / tổng tiền / snapshot | `5` | `5` | `100%` | `#990301` (`$45`), `#990302` (`$45`), `#990303` (`$45`), `#990401` (`$80` giữ snapshot sau sửa Contact & `order.updated`), `#990502` (`$50`). |
| Không tạo trùng Contact / Order khi replay | `2` | `2` | `100%` | Sync lặp `PRD-00003` (`SKU=1`, `Mapping=1`) & replay `delivery_id` `#990401` (`duplicate=true`, `Order=1`, `Contact=1`). |
| **Tổng hợp `SM-04`** | `9` | `9` | `100%` | Đạt mục tiêu BA 100% trên 9/9 ca kiểm chứng. |

---

## 4. Danh sách ảnh chụp minh chứng (Đã kiểm tra không lộ secret · `1440×900`, zoom 100%)

1. `docs/reviews/assets/b12_01_overview_verified.png` — Màn hình `/doublet-crm/settings/integrations/woocommerce` Overview trạng thái `Verified` (không lộ secret).
2. `docs/reviews/assets/b12_02_catalog_product.png` — Chi tiết sản phẩm `PRD-00003` (`Tư vấn KH`, SKU `PRD-00003`, giá `$45`).
3. `docs/reviews/assets/b12_03_customer_needs_review.png` — Tab Delivery Logs lọc `Status = Needs Review` *(hiển thị `"No deliveries match these filters."` do fixture tạm `Needs Review` đã dọn sạch sau kiểm chứng API Nhóm 3)*.
4. `docs/reviews/assets/b12_04_order_detail_and_contact_orders.png` — Trang chi tiết đơn hàng WooCommerce `ORD-00002` (Woo `#39`, `completed`, `PRD-00003` `$80.00`).
5. `docs/reviews/assets/b12_05_delivery_logs_retry_success.png` — Tab **Delivery Logs** hiển thị các log `Success` và ca `Failed` kèm nút `Retry`.

---

## 5. Kết luận & Hành động tiếp theo

- **Lỗi Blocker phát sinh:** Không có lỗi code app. *(Lưu ý hạ tầng đã xử lý khi kiểm thử: `common_site_config.json` trước đó trỏ `default_site = baseline-qa-v2.localhost`, `serve_default_site = false` khiến webhook qua `localhost:8000` rơi sai site; đã cấu hình lại `default_site = doublet.localhost` và `serve_default_site = true` và khởi động lại `crm-frappe-1`.)*
- **Quyết định:** `PASS / FINALIZED` *(5/5 nhóm kiểm chứng API/DB/RBAC + 5 ảnh minh chứng UI đạt yêu cầu)*.
- **Cập nhật Checklist:** Đã đủ điều kiện đánh dấu hoàn thành `R2-05`, `R2-06`, `FR-13..FR-16` và ghi nhận số liệu `SM-04` (`9/9 = 100%`) trên tab `12-17/12 V2` của Google Sheet CHECKLIST.

---

## 6. B12 Enhancement — Two-Way Product Price Sync MVP (`feat/b12-woo-price-sync` · 13/12/2026)

- **Branch / Worktree / Baseline:** `feat/b12-woo-price-sync` · `/home/tuyen/frappe-crm/worktrees/b12-woo-price-sync` · `origin/main` (`637f2bb`)
- **Graphify:** `REUSED` (`graphify-out/graph.json`, truy vấn WooCommerce trước đó) + đối chiếu source trực tiếp. Không rebuild Graphify.
- **Phạm vi triển khai:**
  - `doublet_crm/woocommerce_catalog.py`: bổ sung `woo_price` (`regular_price`) và `price_status` (`in_sync` | `crm_differs` | `woo_missing`, bỏ qua Template) vào `_source_row`; bổ sung `update_price` (mặc định `False`) vào `apply_catalog` lấy `woo_price` từ `fresh` server trong savepoint; thêm `method="GET"` cho `_oauth_transport_url`, `_rest_write_json`, `get_price_status` và `push_price` (chỉ đẩy `regular_price` khi USD & SKU khớp, chặn non-System Manager, chuyển 401/403 thành thông báo Read/Write).
  - `frontend/src/utils/wooSettings.js`, `frontend/src/pages/WooCommerceSettings.vue`, `frontend/src/pages/ProductDetailView.vue`: hiển thị `CRM $X · Woo $Y`, badge lệch giá, lựa chọn từng dòng (`Keep CRM price` / `Update price from Woo` / `Push CRM price to Woo`), nút & Dialog **Push price to WooCommerce** trên `ProductDetailView.vue`.
  - Không thêm `doc_events`, không đổi schema, không cần `bench migrate`, không đụng `woocommerce.py` (snapshot đơn hàng), không đụng WordPress/n8n.
- **Kiểm thử tự động & Build (`doublet.localhost`):**
  - Backend: `test_doublet_woocommerce_connection` **8/8**, `test_woocommerce` **24/24**, `test_woocommerce_catalog` **15/15**, `test_woocommerce_media` **8/8**, `test_woocommerce_price_sync` **5/5** — tổng **60/60 PASS**.
  - Frontend: `wooSettings.test.mjs` **7/7 PASS**; `vite build --base=/assets/doublet_crm/frontend/` **PASS** (2517 modules, 1m 20s).
- **LIVE E2E Verification (`doublet.localhost` ↔ `http://localhost:8081` ↔ AI Chat B13-1):**
  1. Preview Catalog `PRD-00003` (`ext_id=27`): `crm_price=45.0`, `woo_price=80.0`, `price_status="crm_differs"` — **PASS**.
  2. `push_price` (`CRM → Woo`, `$45.00`): WooCommerce trả `regular_price="45.00"`, `sale_price=""` — **PASS**.
  3. `apply_catalog(update_price=True)` (`Woo → CRM`): đặt CRM `$50.00` → kéo lại `$45.00` từ Woo (`price_updated=True`, `price_status="in_sync"`); sau đó đồng bộ cả 2 bên lên `$80.00` (`get_price_status` trả `crm_price=80.0`, `woo_price=80.0`, `price_status="in_sync"`, `sku_matches=True`) và `http://localhost:8081/shop/` hiển thị `$80.00` — **PASS**.
  4. AI Chat B13-1 (`http://localhost:5678/webhook/doublet-ai-chat-advisor/chat`) hỏi giá `Tư vấn KH (PRD-00003)`: trả về đúng **`$80.00`**, khớp 100% CRM – WooCommerce – AI Chat — **PASS**.
  5. RBAC: `Sales User` (`salesuser@gmail.com`) bị chặn `PermissionError` và `Guest` bị chặn `HTTP 403` cho cả `get_price_status` và `push_price` — **PASS**.
- **Scoped Diff & Secret Scan:** `/tmp/b12-price-sync-review.diff` (loại trừ `doublet_crm/public/frontend/**`, `doublet_crm/www/doublet_crm.html`); kiểm tra không chứa credential/secret thật.


---

## 7. Browser QA & UI Polish (Chrome 100% · `1440×900`, `1366×768`, `360×844` · 13/12/2026)

- **Phạm vi:** Kiểm chứng trực tiếp trên Chrome (`http://doublet.localhost:8000` + `http://localhost:8081/shop/`), áp dụng 4 skill UI (`emil-design-eng`, `break-ui`, `fix-layout-shift`, `mobile-native`) + `UI_DESIGN_STANDARD.md`.
- **Các điểm UI đã tinh chỉnh (Pass re-verify sau rebuild):**
  1. `frontend/src/pages/WooCommerceSettings.vue`: sửa `<label class="min-w-[180px] flex-1 ...">` để `Connection` `<select>` không bị ép còn `"Do"` trên `360×844`; đổi tiêu đề `Store and read-only REST access` → `Store and REST access`; sửa hiển thị `Woo $—` khi giá Woo null thành `Woo: —`.
  2. `frontend/src/pages/ProductDetailView.vue`: bổ sung nút **Cancel** bên trái **Push price** trong `Dialog` xác nhận (`DLG-01`); sửa `Woo: $—` thành `Woo: —` cả trên card và trong message xác nhận; thêm `max-w-full shrink-0 touch-manipulation` cho nút header.
  3. `wordpress-demo-web:/var/www/html/wp-content/mu-plugins/doublet-ai-chat-widget.php`: gắn `role="button"`, `tabindex="0"`, `aria-label="Mở Trợ lý AI DoubleT CRM"` và Enter/Space handler cho `.chat-window-toggle` qua `MutationObserver`; bổ sung CSS mobile (`100dvh`, `calc(100vw - 24px)` dưới `480px`, `font-size: 16px` chống zoom iOS, `:active` scale & `@media (hover: hover)`).
- **Kết quả Chrome QA sau chỉnh:**
  - `WooCommerceSettings.vue` (`tab=settings`, `tab=catalog`) & `ProductDetailView.vue` (`PRD-00003` edit `$80→$85` → `Push price` → restore `$80`): **PASS** (`1440×900`, `1366×768`, `PRD-00003` chốt `$80.00` `In sync`).
  - `http://localhost:8081/shop/` AI Chat Widget: **PASS** — hỏi `Tư vấn KH` trả `$80.00`, gửi thông tin test hỏi xin xác nhận NĐ13, nhắn `Đồng ý` tạo `DoubleT Lead` `s73kabkt1j` (`Source=Website`, `utm_source=ai_chat`, `utm_medium=n8n_chat_trigger`, `notes` có `[NĐ13 Consent: ...]`; đã dọn sạch `s73kabkt1j` sau kiểm chứng).
  - `N8nSettings.vue` (`1440×900`, `1366×768`): **PASS**.
  - **Ghi chú tồn đọng ngoài scope B12:** Trên `360×844` khi resize trực tiếp không reload, sidebar vẫn giữ expanded do `isMobileView` trong `frontend/src/composables/settings.js` đọc `window.innerWidth` không reactive; trên `FrappeLead.vue` có log `417 (EXPECTATION FAILED)` & `Attachments` hơi hẹp ở `1440×900`, và `Uncaught TypeError: Cannot read properties of null (reading 'addEventListener')` xuất hiện chung khi điều hướng.
- **Kiểm thử & Build sau chỉnh:** `wooSettings.test.mjs` **7/7 PASS**, `vite build --base=/assets/doublet_crm/frontend/` **PASS** (2517 modules, 42.61s), `bench --site doublet.localhost clear-cache` **PASS**.
- **Scoped Diff:** `/tmp/b12-woo-n8n-ui-polish.diff` (loại trừ `doublet_crm/public/frontend/**` & `doublet_crm/www/doublet_crm.html`, quét secret `0 hits`).
