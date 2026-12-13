# B12 — Integrations Hub and WooCommerce order manual test

Run only after the B12 schema is migrated and frontend assets are built on an approved QA site. Use test credentials and never paste the webhook secret into screenshots or logs. Browser automation is not part of this handoff.

> **Local / Demo HTTP flag (`woocommerce_allow_local_http`):** Outside approved QA sites (`qa-*`, `baseline-qa-*`, `test-*`), `Delivery Base URL`, `REST Transport Base URL` and cross-host REST transport (`host.docker.internal`) require HTTPS and matching host by default. For local/demo Docker setups on a regular site (e.g. `doublet.localhost`), explicitly set `"woocommerce_allow_local_http": 1` in `site_config.json` (or `bench --site <site> set-config woocommerce_allow_local_http 1`); keep it unset/`0` in production.

## A. Administrator / System Manager

At Chrome 100% zoom, repeat the navigation and critical actions at 1440×900, 1366×768 and 1024×768.

1. Open DoubleT CRM and select **Integrations** from the sidebar.
   - Exactly one shared Integrations entry is present; WooCommerce is not a separate sidebar item.
   - WooCommerce shows `Not configured`, while n8n and Telephony show `Planned` with no connect action.
2. Select **Configure** on WooCommerce.
   - The deep link is `/settings/integrations/woocommerce`; Back returns to the Hub.
   - Empty, loading and server-error states are distinct; critical actions remain visible without horizontal overflow.
3. Create a disabled connection using the approved local store URL and a test secret of at least 16 characters.
   - The saved secret is not displayed again. The provider status is `Disabled`, not Connected/Verified.
4. Enable the connection, save, then rotate the secret.
   - The new secret is shown once only; copy it without recording it in test evidence.
   - The status is `Enabled — awaiting verification`; it must not show Verified because no real delivery exists.
   - While Save or Rotate is running, New/select/other mutations are disabled.
5. Try to change the saved Store URL or delete the connection through Desk.
   - Store URL and connection identity cannot change; deletion is denied. Disable the old connection for a different store.

## B. User without System Manager

1. Confirm the Integrations sidebar entry is absent.
2. Open `/settings/integrations` and `/settings/integrations/woocommerce` directly.
   - Both show Access denied and no connection fields, store metadata or secret state.

## C. Configure the WooCommerce webhook

1. In CRM, set an active default owner and an active execution user with `WooCommerce Integration` plus `Sales User` or `Sales Manager`. Enable the connection and copy its displayed Webhook URL.
2. In WooCommerce Admin, open **WooCommerce → Settings → Advanced → Webhooks**, add an active webhook with topic **Order created**, paste the CRM delivery URL and enter the same secret used by the CRM connection.
3. Ensure the WordPress container can resolve and reach the private CRM QA hostname/port. Do not use `localhost` unless both services truly share that network namespace, and do not expose the QA port publicly.
4. Save the webhook. A saved configuration is still `Enabled — awaiting verification`; only a successful delivery may show Verified.

## D. Real local order and replay

1. In the existing local Woo store, place one real test order for the published $80 product with SKU `PRD-00003`. Use USD, quantity 1, no coupon, tax, shipping or fee, and a valid billing first name/email. Confirm the Woo order is not draft/cancelled/failed/refunded.
2. In CRM, verify exactly one PERSONAL Contact is created or reused by the approved identity rule, one Draft Order is created without Quotation/Lead/Deal, and its item snapshot is SKU `PRD-00003`, quantity 1, unit price $80 and total $80.
3. Open the connection log. Confirm Success links to the Contact/Order, the provider becomes Verified from that enabled connection, and no secret or raw billing payload is displayed.
4. In WooCommerce, resend the same delivery. Confirm the response succeeds as a duplicate, no second Contact/Order appears, and the additional log points to the same records.
5. Record only the Woo order ID, CRM Contact/Order IDs, log status and timestamps. Do not record the webhook secret or billing details.

## E. Negative and retry checks

1. Temporarily use a wrong secret and resend: expect HTTP 401/no Contact/Order. Restore the secret immediately.
2. Use a test order/payload with an unknown SKU or unsupported currency/charge: expect a filtered Failed/Needs Review log and no partial Contact/Order.
3. After fixing the SKU/data condition, use **Retry** as System Manager. Confirm one successful Order, retry count incremented, and retry is unavailable after success or payload expiry.

Browser visual checks and the real WooCommerce order remain `NOT RUN` in the automated handoff. Report viewport, role, Woo order ID and observed result for final acceptance.

## F. Review R04 metadata and status

1. In connection settings, set **Webhook delivery base URL** to the CRM origin reachable from the WordPress container. Browser `localhost` and container `localhost` are different; keep the deployment's narrow Host/site route. Copy the generated URL instead of editing the connection parameter.
2. Configure two separate Active, API v3 WooCommerce webhooks with the same generated Delivery URL and secret: **Order created** and **Order updated**. Activation ping alone must not mark the connection Verified.
3. Create one registered and one guest test order using distinct test identities. Confirm registered→guest reuse only when email is uniquely the same; a different registered customer ID must remain Needs Review.
4. Open the Contact **Orders** tab. Confirm only readable linked orders appear with CRM ID, Woo ID, source, date, total, CRM status and source status; use Load more when present.
5. Open an Order and confirm billing, shipping, payment and Woo provenance reflect the original payload. Editing the Contact later must not change the Order snapshot.
6. Change the Woo order status and observe the Order-updated delivery. Only Source Status/time may change; CRM Draft/Confirmed/Completed/Cancelled, totals and items must not change. Replaying an older update must not roll the source status back.
7. Rotate the secret and confirm Verified clears. Update both Woo webhooks, activate/deliver a signed event, then confirm Verified returns. Never place the secret in screenshots.

## G. Review R05 catalog sync

1. As System Manager, open the Woo connection. Enter the Woo **Read** consumer key and secret in the REST credential fields. They must disappear after Save and must never appear in logs, screenshots or API responses.
2. If Docker networking needs a different address, set **REST transport base URL** to the approved internal Woo origin; otherwise leave it blank to use Store URL. Choose an existing **Catalog default category**, then Save.
3. Select **Preview catalog**. Confirm the simple Product `PRD-00003`, the variable Product and Basic/Premium variations appear with exact SKUs. A missing parent/variation SKU, wrong CRM kind/parent or changed mapped SKU must show `review` and cannot be selected.
4. For each new sellable Product/Variant, enter an explicit initial USD price. Select eligible rows and use **Sync selected**. Existing CRM Products must retain their price; a new variable parent is a non-sellable Template and each variation is a sellable Variant.
5. Preview and sync again. Confirm the same durable mappings are updated with no duplicate Product/Variant and no price change. Edit allowed Woo metadata, repeat sync, and confirm only allowed metadata changes.
6. Place a Woo order for Basic or Premium. Confirm the exact Variant SKU resolves and the Order item snapshot remains unchanged after another catalog sync.

## H. Review R05 identity resolution and retry

1. Produce a test delivery whose normalized billing email matches multiple Contacts. The log must be Needs Review with **Resolve customer**, not an automatic link.
2. Open resolution, verify only permission-scoped candidates appear, enter a reason, then either **Link selected Contact** or **Keep separate and create Contact**. Retry becomes available only after the decision is saved.
3. Retry and confirm the audit records actor/time/reason, source delivery/identity, selected Contact or Keep Separate and result. Existing Contacts are not edited or merged. A registered mapping already in place cannot be replaced, and two registered IDs in one store cannot share a Contact.
4. For a failed `order.updated` received before its `order.created`, create/process the missing order and Retry. Only source status/time changes; retry must not mark the connection Verified.

Browser checks remain at Chrome 100% for 1440×900, 1366×768 and 1024×768. Confirm catalog tables scroll within their card, action buttons remain reachable and error/loading states do not expose protected payloads or credentials.

## I. Review R06 remaining manual acceptance

1. As System Manager, save the existing WooCommerce **Read** consumer key and secret through the connection UI. Reload and confirm both password fields are blank while `REST credentials configured` remains true; list/log APIs must not return either value.
2. Run **Preview catalog**, verify the local Simple Product and Variable Product with Basic/Premium variations, then sync selected rows twice. Confirm stable external mappings, exact SKU/type/parent, no duplicates and no CRM price/snapshot change.
3. After REST credentials are configured, run the one-time #28 reconciliation from the approved QA bench:
   `bench --site baseline-qa-v2.localhost execute doublet_crm.woocommerce.reconcile_order_metadata --kwargs '{"connection":"bb95e900ed5cb82bce170289f7262db1","external_order_id":28}'`
   Expected: `metadata_updated: true` on the first run; `ORD-00004` gains Woo source/store/order/billing/shipping/payment provenance while Contact, status, item SKU/quantity/unit price/discount and total stay unchanged. A repeat is idempotent and must not overwrite metadata.
4. Confirm #35 and #36 each show one Order and successful create/update logs. Confirm #34 remains Needs Review with no mapping or Order. Send an older signed update for a mapped test Order and verify source status does not regress.
5. Complete the R05 browser identity/RBAC/Verified matrix: Link Contact and Keep Separate as System Manager, direct-route denial as a non-manager, rotate secret resets Verified, and the next valid signed business delivery restores it. Do not include credentials or customer PII in evidence.

## J. Review R07 final manual gates

1. REST OAuth Preview and #28 reconciliation are already complete on QA. Do not rerun #28 to create evidence; a repeat is idempotent but unnecessary. Do not rotate either credential.
2. As System Manager, open the existing Preview result. Expected rows include `PRD-00003` as an exact match, `WOO-DEMO-PLAN` as a Template, and `WOO-DEMO-BASIC` / `WOO-DEMO-PREMIUM` as Variants. The separate product without SKU must remain `review` and unselectable.
3. Choose the Template before its Variants and enter explicit approved USD initial prices for Basic/Premium. Use **Sync selected** only after confirming those prices. Repeat Preview/Sync once; expect the same mappings, no duplicates and no CRM price change. This is a catalog write and remains user-controlled.
4. Place one local Woo order for Basic or Premium. Confirm exact external product/variation mapping, SKU, Variant parent, quantity/price snapshot and one CRM Order. A mismatched external ID/SKU/parent must become Needs Review and must not fall back to another mapped Product.
5. Complete Link Contact and Keep Separate using test identities, then verify System Manager versus non-manager access. Rotate the webhook secret only as a deliberate manual test, update both Woo webhooks, and confirm Verified clears then returns after a valid signed business delivery.
6. Record only row counts, SKUs, CRM/Woo IDs and PASS/FAIL. Never capture REST keys, webhook secret, Authorization header, OAuth query/signature, signed URL, raw response or customer PII.


## K. R08 — user-controlled acceptance (2026-12-04)

Build and focused tests do not constitute browser acceptance. QA: `baseline-qa-v2.localhost:8000/doublet-crm/settings/integrations/woocommerce`. Use a System Manager for integration management, a CRM manager allowed to edit Contacts, and two different Sales User sessions. Do not capture credentials, raw payloads, email addresses or customer PII.

1. **Owner / #38 first:** leave the saved Link audit intact. Open its selected Contact as the permitted CRM manager. Primary Owner lookup now uses active assignable CRM users and server search by name/email; search for the configured integration execution account. Choose an allowed owner or use the existing explicit share workflow so the execution account can read the Contact. Do not grant System Manager to the execution account. Save, return to Delivery Logs, then deliberately Retry #38 before its original deadline. Expect the original decision/audit/deadline, one Contact mapping and one Order. If the deadline expired, do not restore payload or extend it; use a fresh test delivery. If choosing a different identity decision is required, stop: audit supersession is BLOCKED_SPEC with the current immutable resolution model.
2. **Identity fixture matrix:** use fresh duplicate-email fixtures for Link and Keep Separate independently. Candidates must be readable by both reviewer and execution account. With no candidate, the page explains owner/share repair and offers Keep Separate only if the execution account can create Contacts. Revoke access/change email after saving a decision: Retry must fail closed, preserve audit/retention and create no partial mapping/Order. Restore valid access and Retry before expiry. A second resolution must be rejected. Non-managers cannot use resolution/owner assignment APIs. The original #38 is not an automated fixture.
3. **Catalog:** Catalog tab → Refresh preview (read-only). Missing SKU stays Needs review and unselectable; add SKU in Woo Product data AND each variation, save and refresh. Select a new simple Product, Template and two Variants with distinct/parent-fallback images. Enter explicit USD prices for new sellable rows (zero valid); missing/negative/more than 2 decimals must mark the specific row before any Apply. Errors keep input/selection. Choose an existing category in Settings only when creating Products. Template displays —, existing Product displays its preserved CRM price. Sync selected and inspect actual Created/Linked/Updated/image-warning counts. Product failure must show no partial-success summary.
4. **Images/repeat/snapshot:** inspect the local attached representative File for simple/Template, own Variant image and Template fallback. Existing CRM images (including manual ones) must stay intact; unsafe/unavailable images produce row warnings without losing valid Products/mappings. Repeat Preview + selected Sync once; expect stable identities/parent, no new Product or duplicate attachment for the same Product, unchanged CRM prices. Compare #37/ORD-00013 and a fresh Variant Order before/after sync: customer/item/quantity/price/discount/total snapshots stay unchanged. #34 remains negative. No unattended image sync was performed in this implementation.
5. **Wizard / existing connection:** create a distinct test store connection using Store URL + Read key/secret, or leave both credentials blank for webhook-only. Advanced asks for missing public delivery URL/eligible owner/execution account; no Admin default or auto-grant. Step 1 saves a disabled draft and performs a real bounded REST probe when configured. Failed probe remains visibly Failed with safe category. Step 2 offers separate URL/one-time secret copy and manual API v3 Order created/updated instructions. Step 3 explicitly enables only when desired. Back/Close/Resume must preserve saved identity, credentials and mappings; blank password on Save keeps the saved value. Do not create a duplicate store connection.
6. **Status / roles:** Overview separates REST Not configured/Not checked/Reachable/Failed + actual probe time, webhook verification and last delivery error. Old logs are not used to invent a verification timestamp after the additive migration. Only a fresh signed successful business event records Verified. REST probe, ping and Retry do not. A later business Needs Review shows its error while preserving the prior successful verification timestamp. Explicit secret rotation asks for confirmation, clears verification and rejects the old signature; update both Woo webhooks before delivering the new signed event. Disable/delivery-base change also clear verification. Existing user secrets were not rotated by R08.
7. **UI:** at Chrome 100%, test 1440×900, 1366×768 and 1024×768 with sidebar open. Verify all four tabs/deep links, long names/errors, server log filters/Previous/Next, keyboard focus, rotation Dialog, Copy actions, loading/empty/error and access-denied states. Scroll tables inside cards; Retry/Resolve remain in the sticky right action column. Smoke 390×844 and text zoom 200%; record any limitation explicitly. Browser/visual acceptance remains NOT RUN until evidence is supplied.

Runtime verification in R08 used HTTP-only read probes for built assets and Guest denial; it did not drive a browser. Historical Owner dropdown failure was not reproduced under Administrator (generic and new CRM search both find the account); the original actor/session/browser still needs this manual retest. Do not mark that historical root cause resolved solely from the lookup replacement.

## L. Two-Way Product Price Sync MVP (`feat/b12-woo-price-sync` · 13/12/2026)

1. **WooCommerce REST Key:** Dùng quyền **Read** nếu chỉ kéo Catalog về CRM, hoặc cấp quyền **Read/Write** trong **WooCommerce → Settings → Advanced → REST API** nếu cần đẩy giá CRM sang WooCommerce. Không ghi key/secret vào tài liệu hoặc ảnh chụp.
2. **Catalog Preview & Pull (`Woo → CRM`):** Mở `/doublet-crm/settings/integrations/woocommerce?tab=catalog` → **Refresh preview**. Các dòng đã mapping hiển thị `CRM $X · Woo $Y` kèm trạng thái (`In sync`, `Price mismatch`, `Missing Woo price`). Mặc định giữ nguyên giá CRM (`Keep CRM price`); khi lệch giá, chọn **Update price from Woo** rồi **Sync selected** để kéo `regular_price` từ Woo về CRM.
3. **Explicit Price Push (`CRM → Woo`):** Có thể chọn **Push CRM price to Woo** ngay trong tab Catalog, hoặc mở chi tiết sản phẩm (`/doublet-crm/products/<sku>`) với tài khoản `System Manager` để bấm **Push price to WooCommerce** và xác nhận hộp thoại `CRM $X → Woo $Y`. Hệ thống chỉ gửi `regular_price` (USD, kiểm tra khớp SKU và tiền tệ USD trước khi `PUT`); `sale_price`, tên, mô tả, ảnh và tồn kho bên Woo được giữ nguyên.
4. **RBAC:** `Sales User` không thấy nút **Push price to WooCommerce** và bị chặn (`403 / PermissionError`) khi gọi API `get_price_status` / `push_price`.
