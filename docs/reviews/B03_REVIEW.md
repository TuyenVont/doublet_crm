# B03 Chat/Calls · FINALIZED · 04/12/2026

Phạm vi này thuộc Thư. Activity/API dùng chung và Sales thuộc Tuyền, vẫn có gate riêng.

| Gate | Evidence |
| --- | --- |
| Base và candidate đã kiểm | GitHub main 4c9dd2303a617610f2e4b057b6210c7949d2bd7a, QA candidate tree 4fda721cbab9fe534c1c8cae8a6b35119c2850a3, release b03-fix-4c9dd23.RmKMfzn2. |
| Review bản FIX | **REVIEW WAIVED BY OWNER** theo xác nhận của Thư. |
| Manual QA F01/F02 | **H01–H06 PASS 6/6**, Thư xác nhận trên :18085; không ghi nhận lỗi. |
| Focused và build | Backend 4/4 PASS, Vite build PASS, checksum bundle 112/112, HTTP asset 7/7, Socket.IO polling 200/upgrade 101 và Guest 403 ở 6 API. |

F01 giữ association Deal nhất quán giữa Inbox, list/thread và reply. F02 phân trang SQL permission-scoped và giữ provenance của Call Log. Schema, DocPerm, shared Activity/API và source records giữ scope cũ. So byte 6 file với QA và checksum lại bundle; giữ nguyên regression đã đạt.

Scoped diff code đã kiểm SHA-256 e89feae76efaea8c85c0e3b3101c6b41b2d46e24ab76c11899b53b64c590b53e. Commit FINALIZE chỉ thêm evidence so với candidate. Không kết luận toàn bộ B03 hoàn thành khi Activity/Sales chưa nghiệm thu.
