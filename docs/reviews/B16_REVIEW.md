# B16 · FINALIZED · Email Inbox & Quotation Reply · 13/12/2026

**Trạng thái: `FINALIZED`** | **Owner:** Thư | **Baseline:** `d01c4bc` (`origin/main`) | **Branch:** `docs/b16-b05b-finalize`  
**Checklist IDs:** `CC-01`, `R2-04`, `SALE-07` | **BA:** `FR-03`, `FR-07`, `FR-08`, `FR-19`  
**Runtime:** container `crm-frappe-1`, site `doublet.localhost` (`http://doublet.localhost:8000/doublet-crm`)

## Kết quả nghiệm thu Checklist

| Checklist ID | BA | Trạng thái | Bằng chứng nghiệm thu |
|---|---|---|---|
| `CC-01` | `FR-03`, `FR-07`, `FR-08`, `FR-19` | **PASS / Đã xong** | Nút `Test Connection` trong `EmailActionDialog` hiển thị `Incoming · Connected / Outgoing · Connected` sau hard reload trên baseline `d01c4bc`. Xác nhận nhận/gửi LIVE trên `doublet.localhost` (`jp5ie7pqu5`, `579bvtskst`, `31mgiku2s9`) cùng manual browser QA (desktop & 360 px, search/filter, read/unread, reload) và backend suite `test_email_inbox` (16/16) ở lượt review trước. |
| `R2-04` | `FR-08`, `FR-19` | **PASS / Đã xong** | Email gửi PDF báo giá `QUO-00001` (`er42vfa19g`, queue `erhf2cmoum` Sent, file PDF `995ec13d1c`) & reply của khách (`p8u3nhrgbj`) gắn đúng 1 thread trong DB. Kết hợp xác nhận nhận/gửi LIVE trên `doublet.localhost` (`jp5ie7pqu5`, `579bvtskst`, `31mgiku2s9`). |
| `SALE-07` | `FR-08`, `FR-19` | **PASS / Đã xong** | Luồng gửi báo giá PDF `QUO-00001` (`er42vfa19g`) & reply khách (`p8u3nhrgbj`) gắn đúng 1 thread trong DB, xác nhận nhận/gửi LIVE trên `doublet.localhost` (`jp5ie7pqu5`, `579bvtskst`, `31mgiku2s9`), cùng focused backend suite `test_quotation_email` (10/10) và `test_doublet_quotation` (25/25) trên baseline đã review. |
| `EXT-22` | — | **Deferred (Hoãn)** | Email Template — giữ nguyên trạng thái hoãn, chờ policy và lượt triển khai riêng. |
| `CC-06` | — | **Deferred (Hoãn)** | Quick Reply — giữ nguyên trạng thái hoãn, chờ policy và lượt triển khai riêng. |

- **Phạm vi cập nhật:** Documentation-only trên `docs/reviews/B16_REVIEW.md` tại nhánh `docs/b16-b05b-finalize` (từ `main` `d01c4bc`), không sửa code Python/Vue.
- **Graphify:** `NOT REQUIRED` (documentation-only FINALIZE update dựa trên baseline `d01c4bc` và bằng chứng runtime/manual đã xác nhận; không điều tra source mới và không rebuild `graphify-out/`).

---

# B16 · Kiểm chứng LIVE và Manual Browser QA · 09/12/2026

**Owner Thư. Có thể mở draft PR. Gate FINALIZE đang chờ đối chiếu thư reply báo giá.** Site `qa-b16-completion.localhost:18080`, Email Account `DoubleT QA Mail`. Kiểm DB bằng transaction `START TRANSACTION READ ONLY` trên `doublet-b16-live-bench-1`. Thời điểm bên dưới theo giờ site (UTC+7). Thư đã báo PASS cả hai luồng LIVE và các thao tác browser được liệt kê.

| Checklist ID | Kết quả | Evidence | Phần còn thiếu |
|---|---|---|---|
| SCP-07 LIVE | PASS | 22:43:45 nhận `[B16-QA] New Lead 01`. DB có đúng một Lead theo địa chỉ QA, `a09qir0ah5`, nguồn Email, trạng thái NEW, lead_owner Administrator. Communication Received `9vbbvosc1p` là root, Linked vào Lead. Đếm theo Message-ID bằng 1. Thư xác nhận đã pull hai lần. | Đủ cho ca đã chạy. |
| R2-04 LIVE · gửi và PDF | PASS | `QUO-00001`, Draft, 25 USD. 22:52:03 thư gửi `er42vfa19g` liên kết trực tiếp báo giá, queue `erhf2cmoum` Sent. File `995ec13d1c` là PDF private 21.103 byte gắn với Communication. Thư xác nhận nhận và mở được PDF. | Đủ cho chiều gửi. |
| R2-04 LIVE · reply báo giá | FAIL khi đối chiếu DB | Thư báo PASS trên UI. DB có đúng một Communication trên thread `er42vfa19g`, là thư Sent. Đếm Received theo reference báo giá, thread, parent hoặc subject chứa QUO-00001 đều bằng 0. Thư reply `bg42msclld` lúc 22:46:21 là thư CRM gửi cho khách trên thread Lead, trước khi gửi báo giá. | Đối chiếu Message-ID của reply từ khách, In-Reply-To/References tại mailbox CRM và nhãn B16-QA. Sau pull, đếm đúng một Received với cùng thread và reference QUO-00001, rồi pull lại và kiểm cùng ID. |
| CC-01 · Manual Browser | PASS theo Thư | Desktop và 360 px, search/filter, read/unread, reload. | Role của phiên browser chưa được ghi. Bằng chứng HTTP theo role ở phần 08/12. |
| CC-01 · nút Test connection | PASS backend và component | Administrator gọi đúng `doublet_crm.email_inbox.check_connection("DoubleT QA Mail")` trả incoming Connected, outgoing Connected. UI cũ chỉ đổi nội dung badge và vô hiệu hóa nút. UI sửa hiển thị tiến trình và kết quả cho đúng account ngay dưới nút. Kiểm thử click trên component Vue đã mount, với kết quả thành công, lỗi một chiều, phản hồi rỗng và lỗi request. | Thư reload Email Settings và xác nhận phản hồi trên browser bản mới. |
| EXT-22 / CC-06 | BLOCKED | Thư duyệt hoãn Template và Quick Replies. | Chờ policy và lượt triển khai riêng. |

### Đối chiếu Message-ID

Mỗi Message-ID bên dưới xuất hiện đúng một lần trong Communication. Cột parent dùng tên Communication của Frappe.

| Communication | Chiều | Message-ID | Parent | Root |
|---|---|---|---|---|
| `9vbbvosc1p` | Received | `CANWgZBjOyXU-DGhWFY6EjjDCFkRkkGga_JYzex0_7z4QH+Z4tw@mail.gmail.com` | — | `9vbbvosc1p` |
| `bg42msclld` | Sent | `doublet-email-3157edaeeaa6f964e69590ed34e93435@qa-b16-completion.localhost` | `9vbbvosc1p` | `9vbbvosc1p` |
| `er42vfa19g` | Sent | `179683152359.8.7353810313473003961@qa-b16-completion.localhost` | — | `er42vfa19g` |

Trong DB có 3 Communication Email lúc kiểm. Truy vấn lần hai lúc 23:05:07 cũng trả 0 Received của báo giá. Email Account bật IMAP và SMTP, thư mục IMAP B16-QA append vào Communication, sync option UNSEEN. Có 0 Unhandled Email thuộc mailbox. Dữ liệu hiện tại chưa xác định thư reply dừng ở provider, bộ lọc hay bước pull.

Truy vấn chỉ đọc để tái kiểm sau khi có Message-ID của reply:

```sql
SELECT name, sent_or_received, message_id, in_reply_to, custom_doublet_email_thread,
       reference_doctype, reference_name
FROM tabCommunication
WHERE communication_medium = 'Email'
  AND (custom_doublet_email_thread = 'er42vfa19g' OR in_reply_to = 'er42vfa19g'
       OR (reference_doctype = 'DoubleT Quotation' AND reference_name = 'QUO-00001')
       OR subject LIKE '%QUO-00001%')
ORDER BY creation;
```

### Bản dùng để review

- Branch `feat/b16-email-inbox-completion`, HEAD `34c19090c8fc9015bda159db49a81df075097f50`. `B16_CODE.diff` sau sửa UI có SHA-256 `1516aba87a7dab5bdebdffb590aeb85898aab2dad2d5a5c6a047bc708f4d0010`. Kết quả backend 51/51 ngày 08/12 tiếp tục áp dụng. Lượt 09/12 chỉ sửa `frontend/src/components/Email/EmailActionDialog.vue` và tài liệu bàn giao, schema delta bằng 0.
- Trên bản sửa UI, `node /tmp/b16-connection-check.cjs` (Vue mounted, transport giả lập) và `npm run build` PASS, 2.506 module. Đã triển khai lên site QA. HTTP 200 cho login, entry `index-BfcbOVnZ.js` và chunk Inbox `ContactCenterInbox-DS-zu51S.js` chứa phản hồi mới. Lần kiểm này chưa xác nhận click bằng browser thật.
- Sau `git fetch --no-tags origin main`, main ở `5ea8acf2ecff1cd80a58ab8086f3ac78264dd5cf`, tiến 10 commit. Kiểm ba chiều bằng `git merge-file --stdout` trên bốn tệp trùng scope cho thấy conflict ở `docs/CURRENT_TASK.md`. Hooks, quotation_email.py và QuotationForm.vue ghép sạch về văn bản. Sau tích hợp cần review hành vi gửi báo giá và giữ checkpoint của cả hai nhánh.
- Graphify FALLBACK ở root và frontend vì CLI không có trong môi trường. Đã đối chiếu component, API, source của frappe-ui và nút kiểm kết nối ở màn hình Settings hiện có. Các mục bên dưới là evidence lịch sử tại thời điểm bàn giao từng bản.

---

# B16 · Email End-to-End · HANDOFF 08/12/2026

**Owner Thư. Chờ review diff và manual acceptance.** Baseline `origin/main` đã đối chiếu remote tại `34c19090c8fc9015bda159db49a81df075097f50`. PR #51 có head `84fc219397c26fc284912288ff9b30bc483826d5`, merge `9b93dce`, nằm trong ancestry. Worktree bàn giao `/home/thu/frappe-crm/b16-email-completion`, branch `feat/b16-email-inbox-completion`, HEAD vẫn bằng baseline. Diff chưa commit.

## Checklist

| Checklist ID | Kết quả | Evidence trên bản bàn giao | Phần còn thiếu |
|---|---|---|---|
| SCP-07, CC-01 · nhận thư, identity, retry | PASS | Suite Inbox 16/16. MIME mới tạo đúng một Lead nguồn Email. Kiểm link Lead, Contact, Deal, loại spam/bounce/auto-reply, nhiều hồ sơ, From/Reply-To khác nhau và fallback thiếu owner. Hai kết nối MariaDB pull cùng Message-ID được một Communication. Hai worker xử lý hai thư cùng sender được một Lead. Redis nhận job sau commit và worker short thực xử lý. | Provider IMAP/POP trên mailbox được phép. |
| CC-01 · soạn mới, reply, review, trạng thái | PASS | API kiểm mailbox và quyền hồ sơ. Compose đồng thời cùng UUID được một Email Queue và một Communication. Kiểm Sent trước khi có reply, header MIME dài, read/unread riêng theo user, link cả thread và giữ reference sau retry. Kiểm lỗi kết nối hai chiều bằng giả lập lỗi, chưa phát sinh delivery. | Thao tác browser và SMTP thật. |
| R2-04, SALE-07 · WF-03 | PASS | Quotation Email 10/10, hồi quy Quotation 25/25. Test tạo PDF thật, File private, Email Queue, nhận MIME reply hai lần, đối chiếu Inbox và lịch sử Quotation rồi reply từ Quotation. Lỗi share-only tái hiện 8/9 trước sửa. Sau sửa kiểm quyền từng Deal/Quotation và giữ tách hai Deal cùng khách. | Reply lịch sử QUO-00002 trên mailbox đích, xác nhận PDF đã nhận và mở được. |
| HIST-01/02/05 · quyền và lịch sử | PASS | Exact record/thread, review queue theo mailbox, Sales owner/khác scope, Sales Manager, Administrator và Guest. HTTP trong container QA trả 200 cho owner/manager, 403 cho Sales ngoài scope và Guest khi mở cùng thread. Guest bị chặn cả list, read, link, reply, compose, test connection. | Browser theo role, URL File private và B03 aggregate Contact/Company do Tuyền tích hợp. |
| CC-01, R2-04 · browser | NOT RUN | Production build và asset entrypoint đạt. Tham chiếu Inbox Zalo OA, Quotation Emails, dùng LayoutHeader, Button, Badge, Dialog, FormControl, Link phân trang, EmailContent và AttachmentItem. | Manual Chrome 100%, desktop và 360 px theo NAV/BTN/RES. |
| SCP-07, R2-04 · mailbox LIVE | BLOCKED | Site lịch sử qa-b16-inbox.localhost không có trong bench/volume B16 hiện thấy. qa-pr42.localhost có 0 mailbox B16 trong cấu hình, DB dừng và query đếm Email Account / kiểm QUO-00002 trả OperationalError. Site test mới cô lập, mute email, không có provider. | Site QA LIVE truy cập được, tên Email Account và địa chỉ gửi/nhận thử được phép. Kiểm alias/BCC/địa chỉ nhận phụ trước gửi. |
| EXT-22, CC-06 | BLOCKED | Mapping đã duyệt. | Inbox đạt gate và owner duyệt policy nội dung/phân quyền Template, Quick Replies. |

## Lệnh và môi trường

Docker `doublet-b16-dec08-bench-1`, Frappe 15.126.1, site `qa-b16-completion.localhost`, MariaDB và Redis riêng, mạng internal, không publish port. Có dữ liệu thử QA phục vụ suite và kiểm concurrency. Hai suite dùng test database thực và MIME/Email Queue. Tạo fixture và probe có mock được phân biệt với worker, HTTP, PDF và giao nhận LIVE. Mailbox QA thực chưa nhận email từ lượt kiểm này.

Chạy trong Docker, tại `/home/frappe/frappe-bench/sites`, dùng cùng CLI của bench:

```bash
qa=qa-b16-completion.localhost
bench_qa() { /home/frappe/frappe-bench/env/bin/python -m frappe.utils.bench_helper frappe --site "$qa" "$@"; }
bench_qa migrate
for module in doublet_lead.test_email_inbox doublet_quotation.test_quotation_email doublet_quotation.test_doublet_quotation; do
  bench_qa run-tests --app doublet_crm --skip-test-records --skip-before-tests --module "doublet_crm.doublet_crm.doctype.$module"
done
```

- Backend **51/51 PASS**. Email Queue ở trạng thái queued chỉ xác nhận CRM đã lưu thư. CSS inliner có cảnh báo cú pháp màu/box-shadow trong CSS chung. Test đọc được private PDF có chữ ký %PDF.
- Frontend, từ bản sao frontend và dependencies hiện có: `node --test tests/quotation.test.mjs tests/pagedLookup.test.mjs`, `npm run build`. Vite biên dịch 2.506 module; entrypoint www khớp public/frontend/index.html. Cảnh báo chunk lớn. Python compile và `git diff --check` PASS.
- Smoke scripts trong thư mục handoff cạnh diff: chạy lần lượt `docker exec -i doublet-b16-dec08-bench-1 /home/frappe/frappe-bench/env/bin/python - < b16-qa-concurrency.py`, tương tự với `b16-qa-http.py` và `b16-qa-worker.py`. Các script dành riêng cho site test cô lập ghi trên, tạo fixture, quyền và cấu hình ở đó. Worker chạy Redis short ở chế độ burst. Không dùng các script này cho site mailbox LIVE.
- Schema delta so với PR #51 bằng 0. Dùng lại 4 Custom Field trên Communication, Lead Source Email, Email Account, File, Email Queue và trường Frappe _seen. Migrate đăng ký hourly recovery. Không backfill toàn bộ thư cũ.
- Graphify **FALLBACK** ở root và frontend của checkout tại baseline trên. Cả hai có graph.json nhưng không có executable. Hai truy vấn Email Inbox và lệnh update đều trả command not found. Dùng diff #51, contract, review và source xác nhận email_inbound, email_inbox, quotation_email và EmailInbox. Không suy ra graph đã cập nhật.
- Ngoài diff có checkout Calls/Zalo ở `21aabe4`, build assets, site config, database, credentials, test log và cache. B03 aggregate, n8n, Reports và CRM/Sales core thuộc ngoài phạm vi.

## Phạm vi diff

Diff code/test có 12 tệp. SHA-256 của B16_CODE.diff là `e25bb084a9a7cda4ac583ea60bfb74eff4264b6c900cd734d89b2ffebc3938f0`. B16_REVIEW.diff gồm code/test và 8 tài liệu.

- `doublet_crm/email_inbound.py`
- `doublet_crm/email_inbox.py`
- `doublet_crm/hooks.py`
- `doublet_crm/doublet_crm/doctype/doublet_lead/test_email_inbox.py`
- `doublet_crm/doublet_crm/doctype/doublet_quotation/quotation_email.py`
- `doublet_crm/doublet_crm/doctype/doublet_quotation/quotation_pdf.py`
- `doublet_crm/doublet_crm/doctype/doublet_quotation/test_quotation_email.py`
- `frontend/src/components/Email/EmailInbox.vue`
- `frontend/src/components/Email/EmailActionDialog.vue`
- `frontend/src/components/QuotationEmails.vue`
- `frontend/src/pages/QuotationForm.vue`
- `frontend/src/utils/emailInbox.js`

Tài liệu gồm B16_HANDOFF.md, docs/CURRENT_TASK.md, Batch B16, batches/INDEX và SPEC_GAPS, feature EMAIL và EMAIL_INBOX_CONTRACT, reviews/B16_REVIEW. SHA-256 của full diff nằm trong SHA256SUMS cùng thư mục handoff.

## Manual browser và mailbox QA

1. **Xác nhận đích.** Thư xác nhận site QA chứa QUO-00002, record Email Account nhận/gửi, địa chỉ mailbox thử ở hai đầu và quyền dùng riêng cho phép thử này. Dùng Quotation QA, Lead/Contact QA; kiểm From, To, Reply-To, CC/BCC và forwarding. Ghi ID site/account, revision, role, thời điểm, subject có mã lượt chạy. Che phần địa chỉ cá nhân, không chụp màn hình password/token.
2. **Chuẩn bị site.** Áp dụng diff đã review trên đúng baseline của QA, migrate và build, xác nhận www dùng asset mới. Administrator bật incoming/outgoing trên cùng account, Append To = Communication cả trên account và IMAP folder, điền cấu hình B16 và Sales owner theo contract. Bật scheduler và worker short, cấp User Emails cho Sales cần gửi mới hoặc xử lý review. Inbox → Email → Settings → Test connection phải trả kết quả riêng cho incoming và outgoing. Nếu một chiều lỗi, kiểm cấu hình/account log qua quản trị. Lưu kết quả probe và kết quả giao thư riêng.
3. **Nhận và chống trùng.** Gửi từ mailbox thử mới tới CRM, lấy Message-ID tại provider và đợi pull/worker. Trong Inbox mở thư, kiểm người gửi, subject, body, attachment và link Lead. Trên Lead kiểm source Email và đúng owner. Pull lại hoặc chạy hai pull trên QA đã cho phép, đếm đúng một Communication theo mailbox + Message-ID, một Lead theo địa chỉ. Lặp bằng Contact cũ, kiểm đúng record và không sinh Lead mới. Ca thiếu cả hai owner phải ở Needs Review. Ca Auto-Submitted/bounce/spam giữ Communication gốc và không sinh Lead.
4. **Soạn mới, reply và review.** Với Sales User được gán mailbox, chọn New email, mailbox, Lead/Contact QA và đối chiếu email hiện ra. Gửi subject duy nhất. Inbox hiện thư đi ngay, Email Queue chuyển trạng thái, đích nhận đúng một thư. Từ mailbox thử trả lời nguyên thread. So sánh Message-ID, In-Reply-To/References và exact reference. Với hai hồ sơ QA trùng địa chỉ, mở Needs Review → Link record, chọn đúng record, reload. Cả thư đến/đi cùng thread hiển thị đúng một lần ở scope đã chọn. Sales khác scope phải bị từ chối kể cả mở deep link.
5. **Kiểm QUO-00002.** Đối chiếu thư QA cũ tại provider với Communication Sent và Email Queue trên đúng site trước khi gửi thêm. Reply từ địa chỉ QA đã xác nhận, giữ nguyên headers. Kiểm đúng một Communication Received ở cùng thread/Quotation sau hai lượt pull, File PDF riêng tư mở được qua tài khoản có quyền. Mở Emails ở Lead, Deal, Quotation, rồi Deal thứ hai cùng khách để kiểm cách ly. Nếu thiếu thư, ghi chặng cuối có bằng chứng: provider nhận → IMAP folder/UID → Frappe Communication hoặc Unhandled Email → job short → projection/quyền list. Chưa có căn cứ gán lỗi MIME vừa sửa cho sự cố QUO-00002 cũ.
6. **Trình duyệt và role.** Ở Chrome 100%, desktop rồi viewport 360 px, thử search theo sender/recipient/subject, All/Linked/Needs Review, Read/Unread, bấm Back, refresh/reload, mở hồ sơ, Load more/older, form gửi/reply và Cancel. Thử chuỗi dài, body và attachment; kiểm nút chính không bị che, trạng thái loading/empty/error/retry/success. Mark unread phải trả về danh sách và còn hiệu lực khi reload; đọc bằng Sales A không đổi trạng thái của Sales B. Test thêm Zalo OA tab và deep link cũ. Administrator/System Manager cấu hình được mailbox theo quyền native; Sales Manager có quyền nghiệp vụ Inbox; Sales User ngoài mailbox không có quyền thao tác review; Guest/ngoài scope không mở được private File. Ghi actual/expected và bằng chứng mỗi role.
7. **Nghiệm thu.** Ghi SHA/diff hash, site, role, viewport, Message-ID và ID nội bộ đã ẩn dữ liệu nhạy cảm. Chuyển FINALIZE khi Thư review diff và xác nhận LIVE/browser. Chốt policy EXT-22/CC-06 sau gate đó.

---

# FINALIZE · B16 Email Inbox và B19 Zalo OA LIVE

Ngày kiểm tra 2026-12-07 · Owner Thư · Worktree `/tmp/doublet-b16-worktree`

## Scope và trạng thái

- **B16 `CC-01`, `SCP-07`, tương thích `R2-04`** — Inbox/Incoming, nhận diện Email → Lead, exact CRM reference, Needs Review, chống trùng, thread, reply, phân quyền và shared projection B03. Code, focused QA và docs sync sẵn sàng cho PR review. Review của Thư và manual E2E còn pending.
- **B19 `R2-01–03`, `SCP-05`** — kiểm tra điều kiện môi trường QA. **LIVE BLOCKED**. Xem kết quả theo site và bằng chứng MOCK riêng trong [B19](../batches/B19_ZALO_OA_LIVE.md).
- Email UI nhúng B03, Template/Quick Reply và xử lý lỗi Quotation share permission thuộc các hạng mục riêng. Quyết định cần review là fallback Administrator khi cả owner mailbox và owner mặc định không hợp lệ. Đề xuất 05/12 đặt thư thiếu owner vào review. [B16 batch](../batches/B16_EMAIL_INBOX_QUICK_REPLIES.md) · [Contract cấu hình](../features/contact-center/EMAIL_INBOX_CONTRACT.md#bật-email-inbox-trên-site)

## Code và Git

| Hạng mục | Evidence |
| --- | --- |
| Branch / baseline | `feat/b16-email-inbox`. Fast-forward `7b02203c5e5503abf0aaec2b2ac7d6049353d80d` → `ecbb84bb7e277998266e672b5c91682d0d4ed295`, cùng SHA với `upstream/main` đã fetch. B02 #44, B03 #46 và B21 #50 đều nằm trong ancestry. |
| Tương thích | Thử ghép ba chiều và autostash áp dụng sạch cho `doublet_crm/hooks.py` và `frontend/src/router.js`. Hook n8n cho Lead và các route Deal/integration từ upstream cùng tồn tại với hook/email tab B16. Worktree B03 và checkout đang làm dở giữ nguyên. |
| Backend và schema | `email_inbound.py`, `email_inbox.py`, `email_inbox_schema.py`, hook Communication và suite `test_email_inbox.py`. Communication là nguồn lưu thư, có 4 Custom Field projection và Lead Source `Email`. |
| Frontend | `ContactCenterInbox.vue`, `components/Email/EmailInbox.vue` và router. Màn hình tham chiếu Inbox Zalo OA, tái sử dụng LayoutHeader, Button, Badge, EmailContent và AttachmentItem. |
| SHA-256 của diff code | `76a7959b80ef4293b2f5bf6ce6ccab5981a3099ef88d3a4954f14cb46d741a45`, `B16_CODE.diff`, 8 tệp so với `ecbb84b`. Full diff gồm code và docs có tệp SHA-256 riêng ngoài repo. |
| Trạng thái Git | Thay đổi code/docs ở worktree B16, chờ Thư review và commit. Nhánh `main`, B03, build assets, cache, log, cấu hình QA và secrets nằm ngoài diff B16. |

## Tests, database và browser

| Kiểm tra | Kết quả |
| --- | --- |
| Focused backend trên `ecbb84b` + diff code B16 | **PASS 8/8** trên Docker `qa-b16-inbox.localhost`. `bench --site qa-b16-inbox.localhost run-tests --app doublet_crm --skip-test-records --skip-before-tests --module doublet_crm.doublet_crm.doctype.doublet_lead.test_email_inbox`. Có ca Administrator, Sales owner, Sales khác owner, Sales thuộc mailbox, Sales Manager và Guest. |
| Production build sau sync | **PASS** `yarn build` với Yarn 1.22.22, 2.504 modules, Vite build 2m03s. Còn cảnh báo chunk lớn. Build dùng bản sao frontend, deps hiện có, asset nằm ngoài diff. |
| Database sau sync | **PASS** `bench --site qa-b16-inbox.localhost migrate` trong Docker cô lập, gồm schema sync và after-migrate hook B16. Migration tạo hoặc cập nhật 4 Custom Field và seed Email Lead Source. Migration chỉ chạy trên site B16 QA. |
| Redis, concurrency và HTTP trên lượt B16 trước sync | **PASS HISTORICAL** trên QA B16 tại baseline `7b02203` + diff B16. Job xuất hiện sau commit và worker `short` xử lý Lead. Hai kết nối đồng thời giữ đúng một Communication cho Message-ID trùng và một Lead cho hai thư khác nhau cùng người gửi. HTTP thực cho Guest trả 403 ở list/detail/reply. Các smoke test độc lập này **NOT RUN** lại sau sync. |
| Quotation Email share permission | **FAIL HISTORICAL** — 7/8 tại baseline `7b02203` và B16 trước sync, cùng fail `test_record_histories_follow_saved_links_and_isolate_same_customer_deals` ở scope User chỉ được share. Lượt này **NOT RUN** lại suite Quotation Email, giữ issue riêng. |
| Desktop/mobile và Email projection nhúng B03 | **NOT TESTED**. Chờ manual trên đúng revision và theo role matrix. |
| IMAP/SMTP và QUO-00002 trên mailbox thử | **NOT RUN**. Fixture MIME kiểm parser và Email Queue trên QA cô lập. Cần mailbox được phép để xác minh provider delivery và vòng nhận reply. |
| Zalo OA LIVE | **BLOCKED** vì thiếu App ID/Secret/OA token trong các nguồn cấu hình QA đã kiểm tra. Provider/webhook/refresh/send/receive **NOT RUN**. |
| Graphify query | **NOT RUN** — checkout có graph và môi trường thiếu executable `graphify`. So sánh Git và đọc source ở các file liên quan. |

## Checklist evidence

| ID | Evidence và điều kiện còn chờ |
| --- | --- |
| `CC-01`, `SCP-07` | Suite B16 8/8 xác minh nhận diện, tạo/link Lead, Deal/Contact, review, replay, lọc thư, threading, MIME reply và quyền. Browser và mailbox thật chờ manual. |
| `R2-04` | B16 dùng chung Communication và giữ exact references. [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md) ghi bước kiểm QUO-00002, còn NOT RUN. |
| `R2-01`, `R2-02`, `R2-03`, `SCP-05` | Bằng chứng MOCK lịch sử ở review B03/T01. LIVE BLOCKED vì chưa có credential/OA được phép. [B19](../batches/B19_ZALO_OA_LIVE.md) |
| `HIST-01/02/05` | API có evidence exact scope và permission. B03 tích hợp Email projection và chạy browser/attachment E2E theo [Cross-module acceptance](../testing/CROSS_MODULE_ACCEPTANCE.md#customer-history-continuity). |

## Documents và việc cuối trước PR

- Điểm vào [Email feature](../features/contact-center/EMAIL.md) và [contract kỹ thuật](../features/contact-center/EMAIL_INBOX_CONTRACT.md). Đồng bộ [WF-03](../workflows/WF_03_QUOTATION_EMAIL.md), [BF-01](../architecture/BUSINESS_FLOW_CONTRACT.md), [B03 handoff](../batches/B03_CUSTOMER_HISTORY.md), [Feature Status](../tracking/FEATURE_STATUS.md) và [CURRENT_TASK](../CURRENT_TASK.md).
- Thư review full diff và quyết định fallback Administrator. Trên desktop và màn hình hẹp, dùng Sales owner, Sales khác owner và Sales Manager để thử filter All/Linked/Needs Review, mở chuỗi, mở hồ sơ, quay lại Inbox, xem tài liệu đính kèm đúng quyền và reply. Kiểm tab Zalo OA và deep link cũ.
- Dùng mailbox QA được phép gửi mới, pull lại, reply từ Gmail/Outlook và kiểm `In-Reply-To`/`References`, một Communication và một Lead khi thích hợp, cùng hồ sơ/thread qua hai lượt. Xác minh lại QUO-00002. Ghi kết quả hoặc quyết định hoãn trước khi đánh dấu ACCEPTED.
- Sau review, Thư commit các tệp trong full diff ngay ở worktree B16, push `feat/b16-email-inbox` và mở PR vào `main`. Đính kèm SHA-256 của full diff. B19 tiếp tục BLOCKED cho đến khi OA LIVE được phép và credential sẵn sàng.
