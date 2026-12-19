# Bằng chứng thực tế Tuần 3 (`evidence/w3/`)

Tất cả ảnh chụp trong thư mục này phải là **ảnh nguyên màn hình** (không cắt ghép), hiển thị rõ:
1. **AWS Account ID** (góc trên bên phải AWS Console)
2. **Region `us-east-1`** (N. Virginia)
3. **Đồng hồ ngày/giờ hệ thống** (góc dưới phải Windows / góc trên phải macOS)

## Danh mục 7 ảnh bắt buộc Tuần 3

| STT | Tên file | Tài khoản AWS | Người chụp | Nội dung cần thấy rõ trong ảnh |
| :-: | :--- | :---: | :---: | :--- |
| 1 | `cfn-full-stack.png` | `0841-6950-8748` | `24110240` | CloudFormation → Stack `appointment-full-stack` trạng thái `CREATE_COMPLETE` (tab Outputs thấy `ApiBaseUrl`, `ApiId`, `FrontendBucketName`, `FrontendWebsiteURL`, `AppointmentsTableName`, `AppointmentRemindersTopicArn`, `CloudWatchDashboardName`) |
| 2 | `cors-strict-apigw.png` | `0841-6950-8748` | `24110240` | API Gateway → `AppointmentSchedulingAPI` → CORS thấy đúng S3 Website Origin (không còn `*`) |
| 3 | `ssm-params.png` | `0841-6950-8748` | `24110240` | AWS Systems Manager → Parameter Store thấy đủ 2 tham số `/appointment-scheduling/config/allowed-origin` và `/appointment-scheduling/config/sns-topic-arn` |
| 4 | `ui-w3-fixed-date.png` | `0841-6950-8748` | `24110240` | Trình duyệt mở S3 Website URL thấy Weekly Calendar UI hiển thị đúng ngày theo giờ Việt Nam (UTC+7), đặt thử 1 lịch thành công |
| 5 | `cw-alarms.png` | `6546-5425-7336` | `24110342` | CloudWatch → All alarms thấy đủ 3 alarms (`Appointment-Lambda-Errors-Alarm`, `Appointment-Lambda-Throttles-Alarm`, `Appointment-API-5XX-Alarm`) trạng thái `OK` |
| 6 | `cw-dashboard.png` | `6546-5425-7336` | `24110342` | CloudWatch → Dashboards → `AppointmentScheduling-Ops` thấy đủ 5 widget có dữ liệu metric thực tế (chọn khung `1h` sau khi chạy E2E test 3 phút) |
| 7 | `e2e-test-w3.png` | `6546-5425-7336` | `24110342` | Terminal chạy `python3 tests/test_e2e_w3.py <API_URL> <S3_URL>` hiển thị **11/11 PASS** cùng bảng đo `min`/`avg`/`p95` latency |
