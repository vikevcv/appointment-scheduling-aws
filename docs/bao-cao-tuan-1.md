# Báo cáo Tuần 1 (04/12 – 11/12)

- **Đề tài (#730):** Appointment Scheduling with Conflict Detection and iCal Export *(Group: Serverless)*
- **Nhóm thực hiện:** `24110342` (Trưởng nhóm – 8.5h) · `24110240` (Thành viên – 8.5h)
- **Git Repository:** https://github.com/vikevcv/appointment-scheduling-aws
- **AWS Region:** `us-east-1` · **IAM:** `LabRole` · **Tags:** `Project=AppointmentScheduling`, `Owner=24110342-24110240`

---

## 1. Kết quả hoàn thành Tuần 1

1. **Nghiên cứu dịch vụ & Thiết kế kiến trúc (Architecture Diagram v1):**
   - Đã hoàn thiện sơ đồ kiến trúc v1 (`docs/architecture-v1.png`) kết nối đầy đủ 6 dịch vụ bắt buộc: `S3`, `API Gateway`, `Lambda`, `DynamoDB`, `EventBridge Scheduler`, `SNS` (kèm hướng giám sát `CloudWatch` ở Tuần 3).
   - Đã lập bảng giải thích lý do chọn từng dịch vụ gắn với yêu cầu Availability, Security, Cost và giới hạn AWS Learner Lab (`us-east-1`, `LabRole`, Lambda ≤ 10 concurrent executions) tại `docs/services-rationale.md`.
   - Đã chốt thiết kế **DynamoDB** (`Appointments`, On-Demand, `PK = RESOURCE#<id>`, `SK = SLOT#<date>#<time>`, `ConditionExpression: attribute_not_exists(PK)` chống trùng slot, 2 GSI `bookingId-index` và `userEmail-index`) tại `docs/dynamodb-schema.md`.
   - Đã chốt **API Contract** (`POST /bookings`, `GET /bookings`, `DELETE /bookings/{id}`, `GET /calendar.ics`) tại `docs/api-spec.md` và mẫu iCalendar chuẩn RFC 5545 tại `docs/sample.ics`.

2. **Khởi tạo Git Repository, Tagging Plan & Khung IaC:**
   - Đã tạo Git repository với cấu trúc chuẩn (`frontend/`, `backend/`, `iac/`, `docs/`, `evidence/w1/`), `.gitignore` chặn credentials/keys và `README.md` hướng dẫn deploy & cleanup.
   - Đã chốt kế hoạch gắn tag (`docs/tagging-plan.md`) và viết khung CloudFormation nền móng `iac/template.yaml` (không tạo IAM Role).
   - Cả `24110342` và `24110240` đều đã có commit riêng cho phần việc được phân công.

3. **Triển khai nền móng thật trên AWS Learner Lab (`us-east-1`):**
   - Kiểm tra ARN `LabRole` sẵn có trong tài khoản Learner Lab.
   - Triển khai stack nền móng `appointment-w1-foundation` (tạo **S3 Bucket** bật Static Website Hosting + upload khung **Weekly Calendar UI** `frontend/index.html`, tạo bảng **DynamoDB** `Appointments` On-Demand + SSE, tạo **SNS Topic** `AppointmentReminders` + confirm email subscription).
   - Toàn bộ tài nguyên đã gắn đủ tag `Project=AppointmentScheduling`, `Owner=24110342-24110240`.
   - Đã lưu ảnh chụp bằng chứng nguyên màn hình (thấy rõ Account ID, Region `us-east-1`, ngày/giờ) tại `evidence/w1/`.

## 2. Phân công & Số giờ thực hiện Tuần 1

| Thành viên | Vai trò | Công việc chính Tuần 1 | Số giờ |
| :--- | :--- | :--- | :-: |
| `24110342` | Trưởng nhóm | Nghiên cứu Backend/Event, vẽ Architecture Diagram v1, thiết kế DynamoDB Schema, kiểm tra `LabRole` + tạo/xác minh DynamoDB & SNS, tổng hợp báo cáo | 8.5h |
| `24110240` | Thành viên | Nghiên cứu API/S3/iCal, khởi tạo Git + `.gitignore` + `README.md` + Tagging Plan, thiết kế API Spec & Weekly UI khung, viết `iac/template.yaml`, triển khai S3 Static Website | 8.5h |

## 3. Kế hoạch Tuần 2 (`12/12 – 18/12`)
- Triển khai các hàm **Lambda** (`create_booking`, `list_bookings`, `cancel_booking`, `export_ical`) sử dụng `LabRole`.
- Cấu hình **API Gateway** kết nối Lambda + CORS và kiểm thử chống trùng lịch `409 Conflict`.
- Tích hợp **EventBridge Scheduler + SNS** tự động nhắc lịch và kết nối **Weekly Calendar UI** trên S3 với API thật.

## 4. Khai báo sử dụng AI (Tuần 1)
- Nhóm có sử dụng AI hỗ trợ sinh khung tài liệu thiết kế, khung HTML Weekly Calendar UI, khung sơ đồ `.drawio` và template CloudFormation nền móng; toàn bộ đều được 2 thành viên rà soát, chỉnh sửa, triển khai thật trên AWS Learner Lab và ghi nhận đầy đủ tại `docs/ai-declaration.md`.
