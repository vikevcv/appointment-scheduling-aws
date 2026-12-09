# Kế hoạch Gắn Tag Tài Nguyên (Tagging Plan)

## 1. Bộ Tag bắt buộc cho toàn bộ dự án

Mọi tài nguyên AWS tạo ra trong suốt 4 tuần (bằng Console, CLI hay CloudFormation) đều phải gắn thống nhất tối thiểu 2 tag sau:

| Tag Key | Tag Value | Mục đích |
| :--- | :--- | :--- |
| `Project` | `AppointmentScheduling` | Gom nhóm toàn bộ tài nguyên của đề tài #730 để theo dõi trên **AWS Cost Explorer** và Resource Groups. |
| `Owner` | `24110342-24110240` | Xác định chủ sở hữu tài nguyên thuộc nhóm 2 sinh viên. |
| `Environment` *(bổ sung)* | `dev` | Phân biệt môi trường thử nghiệm trên Learner Lab. |

## 2. Danh sách tài nguyên áp dụng tag

| Giai đoạn | Dịch vụ AWS | Tên tài nguyên dự kiến | Tag áp dụng |
| :--- | :--- | :--- | :--- |
| Tuần 1 | Amazon S3 | `appointment-ui-<account-id>-us-east-1` | `Project`, `Owner`, `Environment` |
| Tuần 1 | Amazon DynamoDB | `Appointments` | `Project`, `Owner`, `Environment` |
| Tuần 1 | Amazon SNS | `AppointmentReminders` | `Project`, `Owner`, `Environment` |
| Tuần 2 | AWS Lambda | `booking-create`, `booking-list`, `booking-cancel`, `booking-ical` | `Project`, `Owner`, `Environment` |
| Tuần 2 | Amazon API Gateway | `AppointmentSchedulingAPI` | `Project`, `Owner`, `Environment` |
| Tuần 2–3 | Amazon EventBridge Scheduler | Schedule group `appointment-reminders` | `Project`, `Owner`, `Environment` |
| Tuần 3 | Amazon CloudWatch | Log groups, Alarms, Dashboard `AppointmentScheduling-Ops` | `Project`, `Owner`, `Environment` |

## 3. Kiểm tra tag bằng AWS CLI

```bash
aws resourcegroupstaggingapi get-resources \
  --region us-east-1 \
  --tag-filters Key=Project,Values=AppointmentScheduling
```
