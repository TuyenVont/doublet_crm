# Team rollout & command acceptance — OPT-04

[Registry](INDEX.md) · [Source policy](SOURCE_POLICY.md) · [Spec gaps](SPEC_GAPS.md) · [Agent rules](../../AGENTS.md) · [Skill](../../.agents/skills/doublet-workflow/SKILL.md)

## Phân công và dependency

Snapshot điều phối 05–10/12 nằm tại [Registry](INDEX.md). B02b đang dở ở `feat/b02b-ui-ux`: giữ local diff/checkpoint; tài liệu 05/12 dùng checkout riêng từ main và review/merge riêng, rồi hai thành viên mới đồng bộ an toàn vào checkout đúng batch. Owner duyệt 05/12: B03 Tuyền Sales/Activity và tích hợp API chung, Thư Chat/Calls/Email; cần xác minh file/API list, quyền/test contract trước code. B16 Inbox độc lập sau shared contract/QA gate. B08b Tuyền scoring/Task/API CRM, B21 Thư n8n/Telegram; R3-04 checkpoint B21 có Tuyền nghiệp vụ AI/Thư workflow. QA/DOC là điều phối, không cấp phép site mutation.

- Registry chứa owner và dependency theo kế hoạch đã chốt. Không tự đổi người hoặc nhận batch đang có người khác xử lý. Batch chung (B03, QA) phải thống nhất phạm vi file, contract và người tích hợp trước khi sửa.
- Một batch một branch/worktree. Kiểm Git/HEAD, local changes, checkpoint cùng batch và bằng chứng dependency trước khi triển khai. Main đã merge code không tự đồng nghĩa acceptance đầy đủ.
- Giữ các checkpoint đang dở trên worktree tương ứng, đặc biệt B01/B04; không ghi đè CURRENT_TASK.md bằng checkpoint từ main hoặc từ branch quy trình. Không stash/reset/rebase/merge tự động. Sau khi quy trình được review và merge, người dùng kiểm tra và đồng bộ các MD/skill mới vào đúng checkout theo cách không làm mất local changes; review conflict trước khi tiếp tục. Không áp dụng patch nghiệp vụ sang worktree tài liệu.
- Gate BLOCKED_SPEC yêu cầu chốt phần thiếu theo SPEC_GAPS; WAIT_DEPENDENCY yêu cầu xác minh dependency thực tế. Không đoán ID hoặc đổi mã Checklist. QA/DOC không tự chuyển thành batch coding.

## Trạng thái và căn cứ

| Trạng thái | Điều kiện |
| --- | --- |
| IMPLEMENTED | Có scoped diff và kết quả triển khai; không đồng nghĩa review/test PASS. |
| REVIEW_PENDING | Handoff có diff và evidence, chờ review hoặc còn finding. |
| MANUAL_PENDING | Review và các test tự động cần thiết đã đạt; manual acceptance còn thiếu. |
| ACCEPTED | Review và các gate bắt buộc đạt trên cùng implementation revision/diff; chỉ hoãn mục không chặn khi người dùng duyệt rõ, không ghi PASS cho mục hoãn. |
| MERGED | Có SHA/PR merge xác minh được; không tự nâng acceptance còn thiếu. |

Lưu acceptance theo từng batch tại `docs/reviews/<ID>_REVIEW.md` để không mất khi CURRENT_TASK chuyển sang batch khác; verify merge bằng PR/SHA khi dependency yêu cầu. Ghi checkpoint và evidence trên đúng worktree; không cập nhật Master Checklist chỉ vì tạo spec hoặc thấy source/test tồn tại. Sau review/manual và merge, người phụ trách cập nhật tab batch và checklist theo evidence. Nếu có mâu thuẫn, dùng SPEC_GAPS và xác nhận với nhóm trước khi chỉnh kế hoạch.

## Nghiệm thu cơ chế gọi lệnh (không chạy CRM)

Chạy trên worktree tài liệu sau OPT-01–03/04; không đổi site, không build/migrate, không browser, không sửa nghiệp vụ. Mở session mới sau khi đủ MD/skill để tránh context AGENTS cũ. Chỉ cần một lượt kiểm thử điều phối đọc-only nếu quota thấp.

| ID | Input | Kết quả mong đợi |
| --- | --- | --- |
| ROUTE-01 | `Trạng thái B01` | Resolve đúng B01 và spec, owner Tuyền, gate RESUME/VERIFY; không dùng checkpoint T01 từ main làm evidence B01; nếu không ở checkout B01 báo chưa xác minh trạng thái local. |
| ROUTE-02 | `Trạng thái B04b` | Không có mã B04b; không tự map sang B04 hoặc B05b. |
| ROUTE-03 | `Trạng thái B06` | Resolve B06, BLOCKED_SPEC, nêu mâu thuẫn NEW-01/Campaign; không sửa file. |
| ROUTE-04 | `Mô phỏng Triển khai B02` | IMPLEMENT/RESUME → HANDOFF; yêu cầu xác minh B01 merge và đúng worktree; không triển khai trong lượt mô phỏng. |
| ROUTE-05 | `Mô phỏng Sửa B01` và `Mô phỏng Finalize B01` | FIX đọc review record đúng ID/revision; FINALIZE chờ review/manual gates; thiếu evidence phải báo pending; không tự commit/push/browser. |

Evidence: ngày, branch/HEAD, model (nếu biết), câu lệnh, phản hồi ngắn, PASS/FAIL/NOT RUN theo từng ID. So sánh Git status trước/sau; không sửa file ngoài yêu cầu. Không suy ra mức tiết kiệm quota nếu chưa đo, không coi kiểm tra tĩnh là Codex runtime PASS. Tất cả ROUTE-01–05 hiện NOT RUN cho đến khi có phản hồi thực tế.

## Đồng bộ nhóm và tài liệu ngoài repo

Sau khi review và nghiệm thu điều phối: người dùng quyết định commit/push/PR/merge gói docs-only. Hai thành viên lấy phiên bản quy tắc đã merge vào checkout phù hợp; xác nhận không mất checkpoint. Không merge trực tiếp vào branch đang dirty.

Nội dung đề xuất đồng bộ vào QUY TẮC và phần hướng dẫn đầu tab CHẠY THEO BATCH (chỉ cập nhật khi nhóm duyệt; không tự sửa mã/trạng thái):

> Gọi mã batch đã duyệt bằng lệnh ngắn: Triển khai / Tiếp tục / Sửa / Trạng thái / Kiểm tra / Hướng dẫn test / Finalize / Dừng. AGENTS + doublet-workflow đọc Batch Registry → Batch MD → đặc tả/contract/acceptance và Graphify → source. IMPLEMENT/RESUME/FIX dừng ở HANDOFF; focused test đúng phạm vi; browser thủ công. Review và nghiệm thu trước FINALIZE, cập nhật MD một lần, merge theo yêu cầu. Thiếu spec/dependency/approval thì báo blocker. Không tự thay mã batch hoặc đánh dấu PASS.

Không coi nội dung đề xuất này là đã sửa Google Docs/Sheets. Không mở batch mới để kiểm chứng cơ chế khi batch cũ đang dở.
