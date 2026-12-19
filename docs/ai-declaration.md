# Appendix B – AI Usage Declaration

*(Cập nhật xuyên suốt 4 tuần theo Section 2.2 & Section 5 của Student Guide. Cả 2 sinh viên phải tự kiểm chứng, chạy thật trên AWS Learner Lab và giải thích được từng dòng trước khi vấn đáp.)*

| Part of the work | AI tool | What you asked / used it for | How you checked and adapted the result |
| :--- | :--- | :--- | :--- |
| Khung tài liệu thiết kế Tuần 1 (`services-rationale.md`, `dynamodb-schema.md`, `api-spec.md`, `sample.ics`) | Gemini / AI Assistant | Gợi ý cấu trúc bảng DynamoDB chống trùng lịch bằng Conditional Write, chuẩn `.ics` RFC 5545 và đặc tả API Contract. | Cả 2 thành viên rà soát lại các access pattern, chỉnh lại tên bảng/field/múi giờ `Asia/Ho_Chi_Minh`, kiểm thử import `sample.ics` và nắm rõ cơ chế `ConditionExpression`. |
| Khung giao diện `frontend/index.html` & CloudFormation `iac/template.yaml` | Gemini / AI Assistant | Sinh khung HTML/CSS Weekly Calendar UI và template CloudFormation nền móng (S3, DynamoDB, SNS) tuân thủ giới hạn Learner Lab. | Tự kiểm tra không có `AWS::IAM::Role`, xác nhận đầy đủ tag `Project`/`Owner`, trực tiếp deploy thật trên AWS Learner Lab (`us-east-1`) và xác minh S3 Website URL hoạt động. |
| Sơ đồ nguồn `docs/architecture-v1.drawio` | Gemini / AI Assistant | Tạo khung sơ đồ kiến trúc ban đầu định dạng draw.io XML. | Mở trực tiếp trên draw.io, kiểm tra từng dịch vụ/mũi tên khớp với thiết kế và tài nguyên đã tạo, xuất `architecture-v1.png`. |
| 4 hàm Lambda Tuần 2 (`backend/*/lambda_function.py`), `iac/template-w2-api.yaml`, live `frontend/index.html` và `tests/test_api_w2.py` | Gemini / AI Assistant | Hỗ trợ viết 4 hàm Lambda Python 3.12 (Conditional Write `409`, EventBridge Scheduler + SNS, `.ics` RFC 5545), template CloudFormation API Gateway (không tạo IAM Role) và bộ test tự động ≤ 10 concurrency. | Cả 2 thành viên đọc kỹ từng dòng, đóng gói & deploy thật trên AWS Learner Lab (`us-east-1`), chạy `tests/test_api_w2.py` kiểm chứng `409 Conflict` & race condition 5 request đồng thời, kiểm tra output `.ics` khớp `docs/sample.ics` và chụp đầy đủ bằng chứng `evidence/w2/`. |
| IaC hợp nhất Tuần 3 (`iac/full-stack.yaml`), bộ script 1 lệnh (`scripts/deploy_all.{ps1,sh}`, `cleanup_all.{ps1,sh}`), strict CORS, SSM/CloudWatch Alarms & Dashboard, và `tests/test_e2e_w3.py` | Gemini / AI Assistant | Hỗ trợ hợp nhất W1+W2+W3 thành 1 CloudFormation stack duy nhất, viết script 1 lệnh dựng/dọn cho Windows & CloudShell, cấu hình CloudWatch Alarms/Dashboard, SSM Parameter Store và script kiểm thử E2E 11 bước. | Cả 2 thành viên rà soát 0 `AWS::IAM::*`, throttling ≤ 10, tự chạy `cleanup_all` + `deploy_all` dựng mới hoàn toàn trên cả 2 tài khoản AWS Learner Lab (`0841-6950-8748` và `6546-5425-7336`), xác minh 11/11 E2E PASS và chụp đủ 7 ảnh `evidence/w3/`. |

---

## Team Contribution (Cập nhật đầy đủ vào Tuần 4)

| Student | Main responsibilities | Total hours (4 weeks) | Signature |
| :--- | :--- | :-: | :--- |
| Student 1 (`24110342` – Trưởng nhóm · `@NguyenThoaizippro` / `NguyenThoai`) | Thiết kế kiến trúc, DynamoDB schema & Conditional Write, SNS/EventBridge Scheduler, Lambda backend, CloudWatch Monitoring, E2E test & tổng hợp báo cáo | *(W1: 8.5h · W2: 8.5h · W3: 8.5h)* | |
| Student 2 (`24110240` – Thành viên · `@vikevcv` / `ViKev`) | Quản trị Git & IaC hợp nhất (CloudFormation), Scripts 1 lệnh, API Gateway & Strict CORS/SSM, S3 Weekly Calendar UI, `.ics` export & Cost review | *(W1: 8.5h · W2: 8.5h · W3: 8.5h)* | |

> We declare that this project is our own work, carried out in our AWS Learner Lab account, and that all AI assistance and external sources are acknowledged above.
