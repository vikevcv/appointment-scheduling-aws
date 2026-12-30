# Appointment Scheduling with Conflict Detection and iCal Export

> **Đề tài #730** · Cloud Computing đợt 2 – HK1 2026–2027 · Trường Đại học Công nghệ Kỹ thuật TP.HCM (HCMUTE)  
> **GVHD:** Huỳnh Xuân Phụng  
> **Nhóm thực hiện:**
> - **SV1 (Trưởng nhóm):** `24110342` — GitHub & git author: `@NguyenThoaizippro` *(Tuần 1–2 author cũ: `NguyenThoai`)* — AWS Account: `6546-5425-7336`
> - **SV2 (Thành viên):** `24110240` — GitHub: `@vikevcv` (git author: `ViKev`) — AWS Account: `0841-6950-8748`
>
> **Kiến trúc:** 100% Serverless trên AWS Learner Lab (`us-east-1`, sử dụng `LabRole`, 0 resource `AWS::IAM::*`)

![Final Architecture](docs/architecture-final.png)

---

## 1. Tổng quan hệ thống (Phase 1 — Hoàn chỉnh 4 tuần)

Dịch vụ đặt lịch hẹn dùng chung (phòng họp, lịch tư vấn học tập) vận hành hoàn toàn theo kiến trúc **Serverless** trên AWS, bàn giao đầy đủ 5 sản phẩm chức năng cốt lõi kèm Bảo mật, Giám sát, Tự động hóa IaC và Kiểm thử tải:
1. **Book / List / Cancel APIs** (`Amazon API Gateway HTTP API v2` + 4 hàm `AWS Lambda` Python 3.12).
2. **Chống đặt trùng khung giờ nguyên tử** bằng `Amazon DynamoDB` Conditional Write (`ConditionExpression: attribute_not_exists(PK) AND attribute_not_exists(SK)`) → trả `409 Conflict` ngay ở tầng cơ sở dữ liệu khi có nhiều request tranh chấp đồng thời.
3. **Xuất lịch chuẩn iCalendar (`.ics` – RFC 5545)** với múi giờ `Asia/Ho_Chi_Minh` để đồng bộ trực tiếp vào Google Calendar, Microsoft Outlook và Apple Calendar.
4. **Nhắc lịch tự động** trước giờ hẹn 15 phút qua `Amazon EventBridge Scheduler` (`ActionAfterCompletion: DELETE`) + `Amazon SNS` (Email).
5. **Weekly Calendar UI** triển khai tĩnh trên `Amazon S3` Static Website Hosting, tự động kết nối `ApiBaseUrl` khi deploy.
6. **Bảo mật & Giám sát vận hành:** Khóa **Strict CORS** đúng S3 Website Origin trên cả API Gateway và 4 Lambda (`ALLOWED_ORIGIN`), API Throttling `10 req/s` (Burst `10`), mã hóa SSE at rest trên S3 & DynamoDB, lưu cấu hình tập trung trên `AWS SSM Parameter Store`, 4 CloudWatch Log Groups (`RetentionInDays: 14`), 3 CloudWatch Alarms nối SNS và Dashboard `AppointmentScheduling-Ops` (5 widgets).

---

## 2. Cấu trúc thư mục Repository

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
│   └── index.html                   # Weekly Calendar UI (host trên S3, tự nhận ApiBaseUrl)
├── iac/
│   ├── full-stack.yaml              # ⭐ CloudFormation HỢP NHẤT W1+W2+W3+W4 (1 stack duy nhất)
│   ├── template.yaml                # (Lưu vết Tuần 1) Nền móng S3, DynamoDB, SNS
│   └── template-w2-api.yaml         # (Lưu vết Tuần 2) API Gateway + 4 Lambda
├── scripts/
│   ├── deploy_all.ps1 / .sh         # ⭐ 1 lệnh dựng toàn bộ hệ thống (Windows / CloudShell)
│   ├── cleanup_all.ps1 / .sh        # ⭐ 1 lệnh dọn sạch toàn bộ stack, S3, Schedules & Log Groups
│   ├── collect_cost_w4.py           # Kiểm toán Tag & truy vấn Cost Explorer (ghi raw .log)
│   ├── verify_cleanup_w4.py         # Kiểm chứng 0 tài nguyên tồn đọng sau cleanup (ghi raw .log)
│   └── package_lambdas.ps1
├── tests/
│   ├── test_load_w4.py              # ⭐ Bộ Load, Contention (8-way), Edge-Case Test (ghi raw .log + .json)
│   ├── test_e2e_w3.py               # Kiểm thử End-to-End 11 bước sau hợp nhất
│   └── test_api_w2.py               # Kiểm thử chức năng API Tuần 2
├── docs/
│   ├── architecture-final.drawio    # Sơ đồ kiến trúc cuối kỳ (AWS Icons chính thức)
│   ├── architecture-final.png       # Ảnh sơ đồ kiến trúc cuối kỳ khớp 100% full-stack.yaml
│   ├── final-report.md              # Báo cáo cuối kỳ đầy đủ 9 chương chuẩn Student Guide
│   ├── cost-report.md               # Báo cáo phân tích chi phí, tối ưu hóa & bằng chứng cleanup
│   ├── ai-declaration.md            # Khai báo sử dụng AI & Bảng đóng góp nhóm 4 tuần (Appendix B)
│   ├── worklog-w{1..4}-24110342.md  # Nhật ký công việc 4 tuần của SV1 (34.0h)
│   ├── worklog-w{1..4}-24110240.md  # Nhật ký công việc 4 tuần của SV2 (34.0h)
│   ├── bao-cao-tuan-{1..4}.md       # Nội dung báo cáo tiến độ 4 tuần
│   └── services-rationale.md, dynamodb-schema.md, api-spec.md, tagging-plan.md, sample.ics
└── evidence/
    ├── w1/                          # Bằng chứng Tuần 1 (5 ảnh)
    ├── w2/                          # Bằng chứng Tuần 2 (7 ảnh)
    ├── w3/                          # Bằng chứng Tuần 3 (7 ảnh)
    └── w4/                          # Bằng chứng Tuần 4 (Raw terminal .log/.json + ảnh Load, Cost, Cleanup)
```

---

## 3. Ràng buộc AWS Learner Lab được tuân thủ

- **Region:** `us-east-1` (N. Virginia).
- **IAM Role:** Dùng `LabRole` có sẵn (`arn:aws:iam::<ACCOUNT_ID>:role/LabRole`), **0 tài nguyên `AWS::IAM::*`**.
- **Tags bắt buộc:** `Project=AppointmentScheduling`, `Owner=24110342-24110240`, `Environment=dev`.
- **Giới hạn dịch vụ:** Lambda ≤ 10 concurrent executions (API Gateway throttling `10/10`, load test `max_workers ≤ 8`); 0 credentials/keys trong mã nguồn và lịch sử Git.

---

## 4. Hướng dẫn Dựng mới toàn bộ hệ thống trong 1 lệnh (Deploy)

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
1. Tạo private S3 bucket `appointment-artifacts-<AccountId>-us-east-1` (gắn đủ 3 tag), đóng gói `.zip` và tải lên 4 hàm Lambda.
2. Triển khai stack CloudFormation `appointment-full-stack` (`iac/full-stack.yaml`).
3. Lấy `ApiBaseUrl` từ Outputs, nhúng tự động vào bản build `dist/index.html` và đẩy lên S3 Static Website bucket.

*(Sau khi deploy mới, vào **SNS → Topics → `AppointmentReminders`** đăng ký Email Subscription và bấm **Confirm** trong hộp thư để nhận email nhắc lịch và cảnh báo CloudWatch.)*

---

## 5. Hướng dẫn Chạy Kiểm thử E2E, Kiểm thử Tải & Kiểm toán Chi phí

```bash
# 1. Kiểm thử tải, tranh chấp 8 luồng & biên (tự động đọc URL từ stack và lưu raw log vào evidence/w4/)
python3 tests/test_load_w4.py

# 2. Kiểm toán Tag & truy vấn Cost Explorer (lưu raw log vào evidence/w4/)
python3 scripts/collect_cost_w4.py

# 3. (Tuỳ chọn) Chạy lại bộ E2E 11 bước của Tuần 3
python3 tests/test_e2e_w3.py "<API_BASE_URL>" "<FRONTEND_WEBSITE_URL>"
```

---

## 6. Hướng dẫn Dọn dẹp 100% Tài nguyên trong 1 lệnh (Cleanup & Verify)

### Windows (PowerShell)
```powershell
.\scripts\cleanup_all.ps1
python scripts\verify_cleanup_w4.py
```

### AWS CloudShell / Linux / macOS (Bash)
```bash
./scripts/cleanup_all.sh
python3 scripts/verify_cleanup_w4.py
```

`cleanup_all` tự động làm rỗng S3 buckets, xóa mọi runtime EventBridge schedule `reminder-*`, xóa stack `appointment-full-stack`, xóa bucket artifact và quét sạch 4 CloudWatch Log Groups `/aws/lambda/appointment-*`. Tiếp đó `verify_cleanup_w4.py` kiểm tra 8 nhóm dịch vụ và xuất raw log `evidence/w4/cleanup-verify-<AccountId>.log` xác nhận **0 tài nguyên tồn đọng (`$0.00/giờ`)**.
