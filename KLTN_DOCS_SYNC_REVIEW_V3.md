# DOCS SYNC --- Review vòng sửa tiếp theo (05/12/2026)

Model: GPT-6.2 · Reasoning: Medium

Áp dụng AGENTS.md và `$doublet-workflow`. Tiếp tục **docs/align-december-plan** tại `/tmp/doublet-docs-align-0510`, không tạo branch mới. Đọc brief `KLTN_DOCS_SYNC_05-10-12.md` (đường dẫn thực tế đã ghi trong HANDOFF), `docs/reviews/DECEMBER_05_10_DOCS_HANDOFF.md` và diff hiện tại. Baseline review `ea1832bed921cf22b18750c9bbba6fc8d75ea13a`; diff v2 SHA256 `fc0ac27514bc5a60c3331cdd6f5b868ad2c86e13bd6dfbb55a92cd3d1aee5c4e`, 20 MD. Xác minh revision trước sửa. Không sửa code/checkpoint/stash/checkout B02b. Graphify chỉ cần khi thực sự điều tra source mới; docs-only ghi NOT REQUIRED theo skill.

## Finding D01 --- P1: Registry có hai lịch hiện hành

`docs/batches/INDEX.md` chỉ thay đoạn nguồn và thêm bảng điều phối cuối file; bảng ID/Owner/Mốc/Điều kiện/Spec/Gate chính vẫn là lịch 01/12. Đây là bảng dùng resolve lệnh ngắn. Sửa trực tiếp các dòng hiện hành, không chỉ thêm ghi chú cuối file. Bảng tổng hợp ngày nếu giữ phải dẫn về bảng chính, không mâu thuẫn. Lịch mục tiêu (không tự mở gate):

  ---------------------------------------------------------------------------------------------------------------------------------
  ID                                         Mốc hiện hành
  ------------------------------------------ --------------------------------------------------------------------------------------
  B02b                                       04/12 đang làm, 05/12 review/gate, 09--10/12 hồi quy

  B12                                        05/12 manual/smoke sau merge #47

  B03                                        05--06/12 Sales/Activity, phối hợp Email; Chat/Calls đã merge #46

  B16                                        05--06/12 Inbox/Incoming, template vẫn bị chặn

  QA2                                        06/12

  B08b                                       07/12 phối hợp B21; 08/12 retest

  B21                                        07--08/12; 10/12 retest

  B05b                                       08/12, UI hồi quy 09/12

  B19                                        05/12 kiểm điều kiện, 08/12 LIVE có điều kiện

  B18                                        09/12

  B20                                        09/12 khảo sát; LIVE dự phòng, Future

  B13                                        B13 mở rộng dự phòng trước freeze; R3-04 n8n AI mục tiêu 08/12, chưa chốt checkpoint

  QA1                                        05--10/12 xen kẽ, 10/12 liên thông

  QA3                                        11/12 freeze

  QA4 + B22                                  11--20/12

  DOC                                        21--26/12, chuẩn bị sớm

  B06/B07/B08/B09/B10/B11/B14/B15/B17/B18b   Dự phòng trước freeze, đủ scope lõi/UI blocker/spec/dependency
  ---------------------------------------------------------------------------------------------------------------------------------

Giữ ID, owner, gate hợp lệ và lịch sử đã qua. Đối chiếu snapshot brief; nếu có nguồn Sheets mới thì ghi revision, không tự đổi quyết định. Không dùng lịch cũ như lịch hiện hành.

## Finding D02 --- P1: Batch MD chính chưa đồng bộ scope và acceptance

V2 chủ yếu append đoạn "Đồng bộ 05/12" sau Verification & handoff. Ví dụ B03 vẫn ghi 03--04/12, Thư Chat/Calls (thiếu Email), blocker "chốt history scope" dù hướng scope đã duyệt; B02b vẫn 06--07/12 và scope chỉ regression cũ; B08b/B21 vẫn 10/12; QA4+B22 và DOC không được sửa dù lịch đã đổi.

Cập nhật trực tiếp metadata Mốc/Dependency, Phạm vi, Thứ tự thực hiện, Acceptance gate và Blocker của từng batch liên quan. Mỗi batch chỉ có một bộ 3--5 nhóm acceptance hiện hành (giữ toàn bộ yêu cầu cũ còn hiệu lực, gộp nhóm mới); lịch sử/evidence để riêng có nhãn lịch sử. Cập nhật QA4+B22, DOC và metadata batch dự phòng nếu còn mốc cũ. B02b phải dẫn UI standard và review record R2-F01--04 đúng revision; không coi finding đã sửa. B03 không chạy lại Chat/Calls đã merge; kiểm regression và shared contract. B12 không triển khai lại, chỉ manual/smoke/fix finding thật. B08b/B21 ghi rõ phần CRM scoring/Task và phần workflow n8n, không dùng B08 như dependency bắt buộc nếu chưa có căn cứ. Giữ blocker chưa chốt.

## Finding D03 --- P1: B03/B16 và B08b/B21 chưa có ranh giới gate thực thi rõ

B16 chính vẫn BLOCKED_SPEC và "B03 ổn", còn B03 bổ sung Email History/E2E. Không khẳng định vòng phụ thuộc đã xảy ra trong code; tài liệu có nguy cơ hai người chờ nhau. Tách rõ gate theo checkpoint trong spec/registry/SPEC_GAPS: shared contract trước, phần Inbox/Incoming độc lập và phần projection Email tích hợp sau; template/quick reply giữ BLOCKED_SPEC. Đây là **phương án đề xuất**, chỉ đánh dấu checkpoint độc lập có thể chạy sau khi owner duyệt phạm vi, identity/owner policy, mailbox và dependency cần thiết. Không tự mở gate. Tương tự B08b/B21: cùng chốt contract trước, triển khai hai phần theo ownership và tích hợp sau; không tự tạo vòng chờ cả batch phải ACCEPTED trước khi làm phần độc lập. Ghi người tích hợp và file/API ownership là quyết định cần chốt, không tự đoán file.

R3-04 đã duyệt hướng AI n8n có người duyệt, chưa duyệt checkpoint/chi tiết. Đề xuất đặt checkpoint R3-04 trong B21 (Tuyền nghiệp vụ AI, Thư workflow), giữ B13 mở rộng riêng; chưa thực thi hoặc đổi mapping khi owner chưa duyệt. Không sinh ID mới. Handoff phải đưa lựa chọn đề xuất cụ thể cho owner, không chỉ liệt kê câu hỏi.

## Finding D04 --- P2: Chưa nối nguồn đặc tả và review record đủ để lệnh ngắn tự resolve

Đã đối chiếu baseline `SOURCE_POLICY.md`, AGENTS.md, skill và các feature MD. `Sửa <ID>` đọc review record đúng batch/revision; R2-F01--04 hiện chỉ ghi trong batch MD, còn handoff trỏ chung về checkout gốc. Tạo/tham chiếu review record rõ ràng trong docs/reviews theo quy ước README, ghi baseline + SHA256 diff R2 `7933bc1425f05e0072a72a00e3f1e69e3cc23cd0840401902118f7c55db8d103`, 4 findings và acceptance, trạng thái pending; không ghi đè handoff local. Kiểm liên kết review với batch.

`FEATURE_INDEX` hiện đã có R3-02, R3-04, CC-01, R2-04, R3-01/03/05. Không đổi ID. Rà đúng mục của `docs/features/contact-center/EMAIL.md`, `docs/features/automation/LEAD_ASSIGNMENT_SCORING.md`, `docs/features/integration/WEBHOOK_N8N.md`, `docs/features/integration/EXTERNAL_CHANNELS.md`, `BUSINESS_FLOW_CONTRACT`, `CROSS_MODULE_ACCEPTANCE`, `WORKFLOW_GAPS`, `KNOWN_GAPS`, `FEATURE_STATUS`. Nối target đã duyệt và tham chiếu WF-10/batch/gap khi cần; ghi rõ AS-IS/TO-BE, không nâng status, không phát minh BF/acceptance ID. Ví dụ BF-01 hiện mô tả identity Zalo, không dùng tuple Zalo làm rule email; bổ sung ranh giới email pending policy. Nếu file đã nhất quán, ghi lý do không sửa thay vì sửa hàng loạt. Đặt FORM-05 trong bảng Form, LOOK-08 trong bảng Lookup của UI_DESIGN_STANDARD; giữ rule IDs. Không sửa AGENTS/skill nếu routing đã đúng.

## Finding D05 --- P2: Thiếu evidence kiểm tra tĩnh và dry-run

`git diff --check` chỉ kiểm whitespace. Handoff chưa có kết quả link/ID/routing hoặc bảng đối chiếu các nguồn chính. Chạy kiểm tra tĩnh có phạm vi: bảng Registry ↔ metadata Batch MD ↔ SPEC_GAPS; link/anchor liên quan; feature ID giữ nguyên; đúng review record và acceptance. Mô phỏng read-only routing theo AGENTS/skill cho `Sửa B02b`, `Trạng thái B12`, `Triển khai B03`, `Triển khai B16`, `Triển khai B08b`, `Triển khai B21`, `Trạng thái B13`, `Hướng dẫn test QA4 + B22`. Ghi resolved file, mode, owner, gate/blocker, acceptance và expected next action. Nếu không thực sự gọi được Codex DRY_RUN riêng, ghi static simulation, runtime NOT RUN; không giả PASS. Không mở batch hoặc mutate site khi mô phỏng.

## Acceptance của vòng sửa tài liệu

1.  Một lịch/scope/dependency hiện hành nhất quán trong Registry và các Batch MD, gồm QA4+B22/DOC và dự phòng; không chỉ append lịch mới.
2.  B02b/B12/B03/B16/B08b/B21/B13 có 3--5 nhóm acceptance thực thi rõ, review record/feature/contract đúng; không đánh dấu runtime PASS hoặc đóng gap chưa đủ căn cứ.
3.  B03/B16 và B08b/B21 có ranh giới checkpoint/ownership và điều kiện chờ cụ thể; phương án chưa duyệt được ghi rõ, không tự mở gate. R3-04 giữ ID và chờ quyết định checkpoint.
4.  Link/ID/mapping/routing static check có kết quả cụ thể; phân biệt runtime NOT RUN. HANDOFF gom quyết định còn mở kèm đề xuất, lý do và điều kiện nghiệm thu.
5.  Diff chỉ Markdown, cùng branch docs, bảo toàn B02b và stash/checkpoint; `git diff --check` PASS, xuất full scoped diff mới (kể cả file mới) + SHA256.

Dừng HANDOFF. Không build, migrate, browser, commit, push, merge, FINALIZE, sửa Sheets/BA hay rebuild Graphify. Không mở rộng audit ngoài findings này. Nếu còn thiếu nguồn BA/Sheets trực tiếp, ghi giới hạn và dùng snapshot brief; không suy diễn policy. Sau review và owner duyệt mới đồng bộ chính thức.
