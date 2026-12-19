# Appointment Scheduling with Conflict Detection and iCal Export

> **Đề tài #730** · Cloud Computing đợt 2 – HK1 2026–2027 · Trường ĐH Công nghệ Kỹ thuật TP.HCM (HCMUTE)  
> **GVHD:** Huỳnh Xuân Phụng  
> **Nhóm thực hiện:**
> - **SV1 (Trưởng nhóm):** `24110342` — GitHub: `@NguyenThoaizippro` (git author: `NguyenThoai`)
> - **SV2 (Thành viên):** `24110240` — GitHub: `@vikevcv` (git author: `ViKev`)
>
> **Kiến trúc:** 100% Serverless trên AWS Learner Lab (`us-east-1`, sử dụng `LabRole`, 0 resource `AWS::IAM::*`)

---

## 1. Tổng quan bài toán (Phase 1)

Xây dựng dịch vụ đặt lịch hẹn dùng chung (phòng họp, lịch tư vấn) chạy hoàn toàn theo mô hình **Serverless** trên AWS, gồm 5 sản phẩm cốt lõi + Security & Monitoring:
1. **Book/Cancel APIs** (`HTTP API Gateway` + 4 hàm `Lambda` Python 3.12)
2. **Chống đặt trùng khung giờ** bằng `DynamoDB` Conditional Write (`ConditionExpression: attribute_not_exists(PK) AND attribute_not_exists(SK)`) → trả `409 Conflict`
3. **Xuất lịch chuẩn iCalendar (`.ics` – RFC 5545)** để đồng bộ với Google Calendar / Outlook / Apple Calendar
4. **Nhắc lịch tự động** qua `EventBridge Scheduler` + `SNS` (Email)
5. **Weekly Calendar UI** triển khai tĩnh trên `S3` Static Website Hosting (khóa **Strict CORS** đúng S3 Origin)
6. **Security & Observability (Tuần 3):** API Gateway Throttling (`10 req/s`), SSE at rest (S3 + DynamoDB), `SSM Parameter Store`, 4 CloudWatch Log Groups (14 ngày), 3 CloudWatch Alarms nối SNS và Dashboard `AppointmentScheduling-Ops`.

## 2. Cấu trúc thư mục

```text
appointment-scheduling/
├── .gitignore
├── README.md
├── backend/                         # 4 hàm Lambda Python 3.12 (strict ALLOWED_ORIGIN)
│   ├── create_booking/lambda_function.py
│   ├── list_bookings/lambda_function.py
│   ├── cancel_booking/lambda_function.py
│   └── export_ical/lambda_function.py
├── frontend/
│   └── index.html                   # Weekly Calendar UI (host trên S3, fix UTC+7)
├── iac/
│   ├── full-stack.yaml              # ⭐ CloudFormation HỢP NHẤT W1+W2+W3 (1 stack duy nhất)
│   ├── template.yaml                # (Legacy Tuần 1) Nền móng S3, DynamoDB, SNS
│   └── template-w2-api.yaml         # (Legacy Tuần 2) API Gateway + 4 Lambda
├── scripts/
│   ├── deploy_all.ps1 / .sh         # ⭐ 1 lệnh dựng toàn bộ hệ thống (Windows / CloudShell)
│   ├── cleanup_all.ps1 / .sh        # ⭐ 1 lệnh dọn sạch toàn bộ stack & S3 bucket
│   └── deploy_w2.ps1 / .sh          # (Legacy Tuần 2)
├── tests/
│   ├── test_e2e_w3.py               # ⭐ Kiểm thử End-to-End 11 bước sau hợp nhất + đo latency
│   └── test_api_w2.py               # (Legacy Tuần 2)
├── docs/                            # Thiết kế, sơ đồ, worklog W1-W3, ai-declaration, báo cáo tuần
└── evidence/
    ├── w1/                          # Bằng chứng Tuần 1
    ├── w2/                          # Bằng chứng Tuần 2
    └── w3/                          # Bằng chứng Tuần 3 (IaC, CORS, SSM, Alarms, Dashboard, E2E)
```

## 3. Quy ước triển khai & Ràng buộc AWS Learner Lab

- **Region:** `us-east-1`
- **IAM Role:** Sử dụng `LabRole` có sẵn (`arn:aws:iam::<ACCOUNT_ID>:role/LabRole`), **không tạo IAM User/Group/Role mới**.
- **Tagging bắt buộc:** `Project=AppointmentScheduling`, `Owner=24110342-24110240`, `Environment=dev`
- **Giới hạn dịch vụ:** Lambda ≤ 10 concurrent executions (API Gateway throttling `10/10`, test race `max_workers=5`); không commit credentials/keys lên Git.

## 4. Triển khai toàn bộ hệ thống trong 1 lệnh (Unified Deploy — Tuần 3)

> Nếu tài khoản AWS Learner Lab vẫn còn stack cũ từ Tuần 1–2 (`appointment-w1-foundation`, `appointment-w2-api`), hãy chạy `cleanup_all` trước để tránh trùng tên tài nguyên.

### Windows (PowerShell)
```powershell
.\scripts\deploy_all.ps1
```

### AWS CloudShell / Linux / macOS (Bash)
```bash
chmod +x scripts/deploy_all.sh scripts/cleanup_all.sh
./scripts/deploy_all.sh
```

Script tự động thực hiện trọn gói:
1. Deploy stack `appointment-full-stack` (`iac/full-stack.yaml`).
2. Đóng gói `.zip` và cập nhật code thật cho cả 4 hàm Lambda.
3. Lấy `ApiEndpoint` từ CloudFormation Outputs, nhúng vào `frontend/index.html` và upload lên S3 Website bucket.

Sau khi deploy xong, mở **SNS → Topics → `AppointmentReminders`** tạo Email Subscription và bấm **Confirm** trong hộp thư.

## 5. Kiểm thử End-to-End sau hợp nhất

```bash
python3 tests/test_e2e_w3.py "<API_ENDPOINT>" "<S3_WEBSITE_URL>"
```

Kiểm tra đủ 11 tiêu chí: S3 UI `200`, Strict CORS (trusted pass / untrusted blocked), CRUD, `409 Conflict`, 5-way race `[201, 409, 409, 409, 409]`, `.ics` RFC 5545, SSM Parameter Store, 3 CloudWatch Alarms, Dashboard `AppointmentScheduling-Ops`, và đo latency `min`/`avg`/`p95`.

## 6. Dọn dẹp tài nguyên trong 1 lệnh (Cleanup)

### Windows (PowerShell)
```powershell
.\scripts\cleanup_all.ps1
```

### AWS CloudShell / Linux / macOS (Bash)
```bash
./scripts/cleanup_all.sh
```
