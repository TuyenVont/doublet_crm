# B18b · Contact Center Internal Notes (`@mention`) & FRT/SLA/CSAT Report · 17/12/2026

- **Batch / Checklist IDs:** `B18b` (`X-21`, `X-22`)
- **Owner:** Thư | **Branch:** `feat/b18b-cc-mention-frt-csat` | **Baseline:** `origin/main` (`a6885a5`)
- **Site kiểm thử:** `doublet.localhost` (`crm-frappe-1`)
- **Trạng thái:** `HANDOFF / READY FOR PR` (Backend **24/24 PASS**, Frontend **25/25 PASS**, `bench migrate` + `yarn build` + `clear-cache` + `clear-website-cache` **PASS**; Manual Browser QA `NOT RUN`)
- **Graphify:** `USED` + `FALLBACK`
  - Root (`graphify-out/graph.json`, `10,178 nodes`): truy vấn `notifications`, `reports`, `report_tools`, `ZaloInbox`, `EmailInbox`, `contact_center` → định vị `doublet_crm/reports.py`, `doublet_crm/report_tools.py`, `doublet_crm/zalo_inbox.py`.
  - Frontend (`frontend/graphify-out/graph.json`, `3,298 nodes`): truy vấn `Reports`, `NotificationsPanel`, `ZaloInbox` → định vị `ReportsPage.vue`, `ZaloConversationThread.vue`, `NotificationsPanel.vue`.
  - `FALLBACK` có giới hạn cho các file B16/B17 mới hơn snapshot (`contact_center.py`, `notifications.py`, `EmailInbox.vue`), đã đối chiếu trực tiếp source. Không rebuild Graphify.

---

## 1. Bảng Checklist ID & Evidence

| Checklist ID | Hạng mục | Trạng thái | Evidence lệnh & Kết quả |
|---|---|---|---|
| `X-21` | Ghi chú nội bộ & `@mention` trong Chat Contact Center (`Zalo OA` & `Email`) | **PASS** (Auto) / **NOT RUN** (Manual Browser) | `DoubleT Message` (`is_internal_note`, `mentioned_users`), `Communication` (`communication_type="Comment"` cho Email), `contact_center.list_mentionable_users`, `contact_center.save_internal_note` (anti-leak, bỏ qua khỏi FRT/Needs reply, idempotent `request_id`, chống tự nhắc & chống spam `Notification Log`), `MentionAutocomplete.vue`, lọc `All / Customer messages / Internal notes` trên `ZaloConversationThread.vue` & `EmailInbox.vue`. `test_contact_center_b18b` (`test_x21_*`): **PASS**. |
| `X-22` | Báo cáo FRT / SLA / CSAT Contact Center & Export CSV | **PASS** (Auto) / **NOT RUN** (Manual Browser) | `reports.get_contact_center_frt_csat` (tổng hội thoại, FRT TB & trung vị loại trừ `is_auto_reply`/`is_internal_note`, tỷ lệ đạt SLA, `On track / Warning / Breached`, CSAT TB 1–5★, phân bố 1–5★, tỷ lệ phản hồi CSAT, breakdown theo nhân viên), `report_tools.export_report("contact-center-frt-csat")` (UTF-8 BOM + chống CSV injection), `ContactCenterFrtCsatReport.vue`. `test_contact_center_b18b` (`test_x22_*`): **PASS**. |

---

## 2. Tổng hợp Lệnh Kiểm Thử Tự Động & Build

| Nhóm kiểm thử | Lệnh thực thi | Kết quả |
|---|---|---|
| Migrate Schema | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost migrate` | **PASS** |
| Backend Focused B18b | `docker exec -w /home/frappe/frappe-bench crm-frappe-1 bench --site doublet.localhost run-tests --app doublet_crm --module doublet_crm.test_contact_center_b18b` | **PASS 4/4** |
| Backend Regression (B17, Notifications, Reports, Boot) | `run-tests` cho `test_contact_center_b17` (**6/6**), `test_notifications` (**2/2**), `test_activity_reports` (**9/9**), `test_ui_boot` (**3/3**) | **PASS 20/20** (Tổng Backend **24/24 PASS**) |
| Frontend Focused + i18n + Regression | `node --test frontend/tests/internalNotesB18b.test.mjs frontend/tests/contactCenterB17.test.mjs frontend/tests/translation.test.mjs frontend/tests/zaloThread.test.mjs frontend/tests/notifications.test.mjs` | **PASS 25/25** |
| Frontend Build & Clear Cache | `yarn build` (2541 modules) + `clear-cache` + `clear-website-cache` | **PASS** (0 lỗi) |
| Manual Browser QA | Chrome Zoom `100%` (Desktop & `360px`) | **NOT RUN** |
