# Appointment Scheduling with Conflict Detection and iCal Export

> **Đề tài #730** · Cloud Computing đợt 2 – HK1 2026–2027 · Trường ĐH Công nghệ Kỹ thuật TP.HCM (HCMUTE)  
> **GVHD:** Huỳnh Xuân Phụng  
> **Nhóm thực hiện:** `24110342` (Trưởng nhóm) · `24110240` (Thành viên)  
> **Kiến trúc:** Serverless trên AWS Learner Lab (`us-east-1`, sử dụng `LabRole`)

---

## 1. Tổng quan bài toán (Phase 1)

Xây dựng dịch vụ đặt lịch hẹn dùng chung (phòng họp, lịch tư vấn) chạy hoàn toàn theo mô hình **Serverless** trên AWS, gồm 5 sản phẩm cốt lõi:
1. **Book/Cancel APIs** (`API Gateway` + `Lambda`)
2. **Chống đặt trùng khung giờ** bằng `DynamoDB` Conditional Write (`ConditionExpression: attribute_not_exists(PK)`)
3. **Xuất lịch chuẩn iCalendar (`.ics` – RFC 5545)** để đồng bộ với Google Calendar / Outlook / Apple Calendar
4. **Nhắc lịch tự động** qua `EventBridge Scheduler` + `SNS` (Email)
5. **Weekly Calendar UI** triển khai tĩnh trên `S3` Static Website Hosting

## 2. Cấu trúc thư mục

```text
appointment-scheduling/
├── .gitignore
├── README.md
├── docs/
│   ├── architecture-v1.drawio       # File nguồn sơ đồ kiến trúc (mở bằng draw.io)
│   ├── services-rationale.md        # Bảng chọn 6 dịch vụ AWS & ràng buộc Learner Lab
│   ├── tagging-plan.md              # Quy ước gắn tag Project / Owner
│   ├── dynamodb-schema.md           # Thiết kế bảng Appointments & cơ chế Conditional Write
│   ├── api-spec.md                  # Đặc tả REST/HTTP API & mã lỗi
│   ├── sample.ics                   # Mẫu file iCalendar chuẩn RFC 5545
│   ├── worklog-w1-24110342.md       # Worklog Tuần 1 - SV1
│   ├── worklog-w1-24110240.md       # Worklog Tuần 1 - SV2
│   ├── ai-declaration.md            # Khai báo sử dụng AI (Appendix B)
│   └── bao-cao-tuan-1.md            # Nội dung nộp Báo cáo Tuần 1
├── frontend/
│   └── index.html                   # Khung giao diện Weekly Calendar UI (host trên S3)
├── backend/                         # Mã nguồn Lambda (triển khai từ Tuần 2)
├── iac/
│   └── template.yaml                # CloudFormation template nền móng Tuần 1 (S3, DynamoDB, SNS)
└── evidence/
    └── w1/                          # Ảnh chụp Console nguyên màn hình (Account ID, Region, ngày giờ)
```

## 3. Quy ước triển khai & Ràng buộc AWS Learner Lab

- **Region:** `us-east-1`
- **IAM Role:** Sử dụng `LabRole` có sẵn (`arn:aws:iam::<ACCOUNT_ID>:role/LabRole`), **không tạo IAM User/Group/Role mới**.
- **Tagging bắt buộc:** `Project=AppointmentScheduling`, `Owner=24110342-24110240`
- **Giới hạn dịch vụ:** Lambda ≤ 10 concurrent executions; không commit credentials/keys lên Git.

## 4. Hướng dẫn triển khai nền móng Tuần 1 (Deploy)

### Cách 1: Bằng AWS CloudFormation Console (khuyên dùng)
1. Mở AWS Console tại region **`us-east-1`** → **CloudFormation** → **Create stack (With new resources)**.
2. Upload file `iac/template.yaml`, đặt Stack name là `appointment-w1-foundation`.
3. Giữ nguyên tham số mặc định (hoặc nhập tên S3 bucket duy nhất toàn cầu), bấm **Submit**.
4. Sau khi Stack đạt trạng thái `CREATE_COMPLETE`:
   - Mở **SNS** → chọn topic `AppointmentReminders` → tạo Subscription (Email) cho 2 thành viên và bấm **Confirm** trong hộp thư.
   - Mở **S3** → chọn bucket vừa tạo → upload `frontend/index.html` → mở **Bucket website endpoint** để kiểm tra.

### Cách 2: Bằng AWS CLI
```bash
aws cloudformation deploy \
  --region us-east-1 \
  --template-file iac/template.yaml \
  --stack-name appointment-w1-foundation \
  --parameter-overrides ProjectTag=AppointmentScheduling OwnerTag=24110342-24110240

# Upload khung Weekly Calendar UI lên S3
BUCKET=$(aws cloudformation describe-stacks --region us-east-1 --stack-name appointment-w1-foundation \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text)
aws s3 cp frontend/index.html s3://$BUCKET/index.html --content-type "text/html; charset=utf-8"
```

## 5. Hướng dẫn dọn dẹp tài nguyên (Cleanup)

```bash
# Làm rỗng S3 bucket trước khi xóa stack
BUCKET=$(aws cloudformation describe-stacks --region us-east-1 --stack-name appointment-w1-foundation \
  --query "Stacks[0].Outputs[?OutputKey=='FrontendBucketName'].OutputValue" --output text)
aws s3 rm s3://$BUCKET --recursive

# Xóa toàn bộ stack CloudFormation
aws cloudformation delete-stack --region us-east-1 --stack-name appointment-w1-foundation
```
