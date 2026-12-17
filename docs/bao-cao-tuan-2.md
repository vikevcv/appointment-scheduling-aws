# Báo cáo Tuần 2 (12/12 – 18/12)

- **Đề tài (#730):** Appointment Scheduling with Conflict Detection and iCal Export *(Group: Serverless)*
- **Nhóm thực hiện:** `24110342` (Trưởng nhóm – 8.5h, GitHub: `NguyenThoai`) · `24110240` (Thành viên – 8.5h, GitHub: `ViKev`)
- **Git Repository:** https://github.com/vikevcv/appointment-scheduling-aws
- **AWS Region:** `us-east-1` · **IAM:** `LabRole` · **Tags:** `Project=AppointmentScheduling`, `Owner=24110342-24110240`, `Environment=dev`
- **API Gateway Endpoint (prod):**
  - `24110240` (Account `0841-6950-8748`): `https://nh92kbpjt3.execute-api.us-east-1.amazonaws.com/prod`
  - `24110342` (Account `6546-5425-7336`, dùng chạy test tự động `test_api_w2.py`): `https://c2d0x2lm5c.execute-api.us-east-1.amazonaws.com/prod`

---

## 1. Kết quả hoàn thành Tuần 2 (bám sát 3 yêu cầu từ Nhận xét GVHD Tuần 1)

### 1.1 Bốn hàm Lambda (Python 3.12, dùng `LabRole`) — mỗi hàm có commit riêng
| Hàm Lambda | Route API Gateway | Phụ trách | Link Commit trên GitHub |
| :--- | :--- | :-: | :--- |
| `appointment-create-booking` (`backend/create_booking/lambda_function.py`) | `POST /bookings` | `24110342` | https://github.com/vikevcv/appointment-scheduling-aws/commit/f27d77a |
| `appointment-list-bookings` (`backend/list_bookings/lambda_function.py`) | `GET /bookings` | `24110240` | https://github.com/vikevcv/appointment-scheduling-aws/commit/ffb51b0 |
| `appointment-cancel-booking` (`backend/cancel_booking/lambda_function.py`) | `DELETE /bookings/{bookingId}` | `24110342` | https://github.com/vikevcv/appointment-scheduling-aws/commit/45fcf8b |
| `appointment-export-ical` (`backend/export_ical/lambda_function.py`) | `GET /calendar.ics` | `24110240` | https://github.com/vikevcv/appointment-scheduling-aws/commit/a210199 |

### 1.2 Triển khai API Gateway, EventBridge Scheduler + SNS & Live Weekly Calendar UI
- Đã viết template CloudFormation `iac/template-w2-api.yaml` (dùng `LabRole`, không tạo IAM Role, gắn đủ 3 tag `Project`/`Owner`/`Environment`) và triển khai stack `appointment-w2-api` tại `us-east-1`.
- Đã kết nối `frontend/index.html` trên S3 Static Website Hosting trực tiếp với API Gateway (`GET /bookings`, đặt lịch `POST /bookings`, hủy lịch `DELETE /bookings/{bookingId}`, xuất lịch `GET /calendar.ics`).
- Đã đối chiếu output `GET /calendar.ics` khớp chuẩn **RFC 5545** với `docs/sample.ics` (`Content-Type: text/calendar; charset=utf-8`, `X-WR-TIMEZONE:Asia/Ho_Chi_Minh`, `DTSTART;TZID=Asia/Ho_Chi_Minh:...`).

### 1.3 Kết quả kiểm thử tự động (`tests/test_api_w2.py`) — Chống trùng lịch `409 Conflict`
- `[T1]` Validate thời gian không hợp lệ (`startTime >= endTime`) → **`400 Bad Request`**
- `[T2]` Đặt lịch hợp lệ → **`201 Created`** (ghi DynamoDB + tạo EventBridge Schedule + gửi SNS)
- `[T3]` Đặt trùng slot đã tồn tại → **`409 Conflict` (`SLOT_CONFLICT`)** nhờ `ConditionExpression: attribute_not_exists(PK) AND attribute_not_exists(SK)`
- `[T4]` Race-condition test với **5 request đồng thời** trên cùng 1 slot (giữ ≤ 10 Lambda concurrency theo giới hạn Learner Lab) → kết quả đúng **`[201, 409, 409, 409, 409]`**
- `[T5]` Truy vấn lịch theo tuần (`GET /bookings`) → **`200 OK`**
- `[T6]` Xuất lịch `.ics` (`GET /calendar.ics`) → **`200 OK`**, đủ các trường RFC 5545 khớp `docs/sample.ics`
- `[T7]` Hủy lịch (`DELETE /bookings/{bookingId}`) → **`200 OK`** (xóa DynamoDB + xóa EventBridge Schedule + gửi SNS)
- `[T8]` Hủy lại mã lịch đã xóa → **`404 Not Found`**

### 1.4 Bằng chứng chụp nguyên màn hình (`evidence/w2/`)
- `evidence/w2/apigw-routes.png` (API Gateway `AppointmentSchedulingAPI` đủ 4 routes + CORS)
- `evidence/w2/lambda-list-ical.png` & `evidence/w2/lambda-create-cancel.png` (4 hàm Lambda dùng `LabRole`, đủ tags)
- `evidence/w2/test-409-conflict.png` (output chạy `tests/test_api_w2.py` chứng minh `409 Conflict` & race test)
- `evidence/w2/ical-download.png` (output `.ics` thực tế chuẩn RFC 5545)
- `evidence/w2/eventbridge-sns.png` (EventBridge Schedule & email thông báo SNS)
- `evidence/w2/ui-live-booking.png` (Weekly Calendar UI trên S3 chạy live với API Gateway)

---

## 2. Phân công & Số giờ Tuần 2
- **`24110342` (8.5h):** Hàm `create_booking`, hàm `cancel_booking`, kiểm thử tự động `409 Conflict` / race condition, xác minh EventBridge Scheduler & SNS, tổng hợp báo cáo Tuần 2.
- **`24110240` (8.5h):** Hàm `list_bookings`, hàm `export_ical` (RFC 5545), CloudFormation `iac/template-w2-api.yaml` + API Gateway, nâng cấp `frontend/index.html` kết nối live trên S3, cập nhật AI Declaration.

## 3. Kế hoạch Tuần 3 (`19/12 – 25/12`)
- Siết bảo mật (khóa CORS về đúng S3 Website origin, kiểm tra least-privilege, xử lý secrets/config qua SSM Parameter Store nếu cần).
- Cấu hình **CloudWatch**: Metrics, Alarms (Lambda Errors, API 5XX, Throttles) và Dashboard `AppointmentScheduling-Ops`.
- Hợp nhất IaC để dựng lại toàn bộ hệ thống từ đầu bằng 1 lệnh + kiểm thử end-to-end.
