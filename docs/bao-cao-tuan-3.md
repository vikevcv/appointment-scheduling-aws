# Báo cáo Tuần 3 — Đề tài #730: Appointment Scheduling with Conflict Detection and iCal Export

- **Trường:** Trường ĐH Công nghệ Kỹ thuật TP.HCM (HCMUTE) — Khoa CNTT
- **Môn học:** Điện toán đám mây (Cloud Computing – Đợt 2, HK1 2026–2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:**
  - **SV1 (Trưởng nhóm):** `24110342` — GitHub & Git author (từ Tuần 3): `@NguyenThoaizippro` *(Tuần 1–2 git author cũ: `NguyenThoai`)* — AWS Account: `6546-5425-7336`
  - **SV2 (Thành viên):** `24110240` — GitHub: `@vikevcv` (git author: `ViKev`) — AWS Account: `0841-6950-8748`
- **Repository Git:** https://github.com/vikevcv/appointment-scheduling-aws
- **Thời gian thực hiện:** Tuần 3 (`19/12/2026 – 25/12/2026`)
- **Mục tiêu Tuần 3:** Tích hợp hệ thống hoàn chỉnh, siết chặt Bảo mật (CORS + Throttling + SSE + SSM Parameter Store), triển khai Giám sát (CloudWatch Log Groups + 3 Alarms + Dashboard), hợp nhất IaC dựng toàn bộ hệ thống trong **1 lệnh**, đồng bộ 2 tài khoản Learner Lab và chạy kiểm thử End-to-End sau hợp nhất.

---

## 1. Tiếp thu & Khắc phục Nhận xét GVHD từ Tuần 2

| Mục GVHD nhận xét Tuần 2 | Hành động xử lý trong Tuần 3 | Trạng thái |
| :--- | :--- | :-: |
| Thống nhất danh tính GitHub của `24110342` (`NguyenThoaizippro` vs `NguyenThoai`) trong báo cáo | Đã đặt `git config --local user.name "NguyenThoaizippro"` và chuẩn hóa đồng nhất trong toàn bộ báo cáo/worklog Tuần 3: **`@NguyenThoaizippro`** *(ghi chú rõ commit Tuần 1–2 dùng author cũ `NguyenThoai`)* | ✅ Hoàn thành |
| Tự kiểm tra lại 7 ảnh `evidence/w2/` có đủ Account ID, Region, thời gian | Đã rà soát toàn bộ 7 ảnh `evidence/w2/` và áp dụng nghiêm quy chuẩn chụp nguyên màn hình cho 7 ảnh `evidence/w3/` | ✅ Hoàn thành |
| Siết chặt CORS về đúng S3 Website origin | Thay `*` bằng `ALLOWED_ORIGIN` (đúng S3 Website URL) trên cả API Gateway và 4 hàm Lambda; test chặn origin lạ | ✅ Hoàn thành |
| Bổ sung CloudWatch Metrics / Alarms / Dashboard | Thêm 4 Log Groups (14 ngày), 3 CloudWatch Alarms nối SNS, và Dashboard `AppointmentScheduling-Ops` (5 widget) | ✅ Hoàn thành |
| Hợp nhất IaC để dựng toàn hệ thống trong 1 lệnh | Hợp nhất W1+W2+W3 vào `iac/full-stack.yaml` + script 1 lệnh `scripts/deploy_all.{ps1,sh}` và `scripts/cleanup_all.{ps1,sh}` | ✅ Hoàn thành |
| Chạy End-to-End test sau khi hợp nhất | Xây dựng & chạy `tests/test_e2e_w3.py` (11/11 PASS) sau khi xóa stack cũ và dựng mới hoàn toàn bằng 1 lệnh | ✅ Hoàn thành |
| *(Bổ sung)* Sửa lỗi lệch ngày UTC+7 ở cột lịch `frontend/index.html` | Sửa `getWeekDates()` dùng ngày/tháng/năm local thay cho `toISOString()` | ✅ Hoàn thành |

---

## 2. Kết quả kỹ thuật đạt được trong Tuần 3

### 2.1. Hợp nhất IaC 1 Stack & Tự động hóa 1 lệnh (`iac/full-stack.yaml`, `scripts/`)
- Gộp toàn bộ hạ tầng Tuần 1 (`iac/template.yaml`) + Tuần 2 (`iac/template-w2-api.yaml`) + phần Security/Monitoring Tuần 3 thành **1 CloudFormation template duy nhất**: `iac/full-stack.yaml` (Stack name: `appointment-full-stack`).
- **Tuân thủ 100% ràng buộc AWS Learner Lab:**
  - Region duy nhất: `us-east-1`.
  - **0 resource `AWS::IAM::*`** — toàn bộ 4 Lambda và EventBridge Scheduler sử dụng `LabRole` có sẵn.
  - Gắn đầy đủ tag bắt buộc `Project=AppointmentScheduling`, `Owner=24110342-24110240`, `Environment=dev`.
- **1 lệnh dựng mới hoàn chỉnh** trên cả Windows (`scripts/deploy_all.ps1`) và AWS CloudShell / macOS (`scripts/deploy_all.sh`):
  1. Tạo private S3 bucket `appointment-artifacts-<AccountId>-us-east-1` (nếu chưa có), đóng gói `.zip` và upload 4 hàm Lambda lên `s3://.../lambda/`.
  2. Deploy CloudFormation stack `appointment-full-stack` (`iac/full-stack.yaml`).
  3. Đọc `FrontendBucketName`, `FrontendWebsiteURL`, `ApiBaseUrl` từ Outputs và upload `frontend/index.html` lên S3 Frontend bucket.
- **1 lệnh dọn dẹp hoàn chỉnh** (`scripts/cleanup_all.ps1` / `scripts/cleanup_all.sh`): xóa toàn bộ object trong S3 bucket, xóa stack `appointment-full-stack` (và các stack cũ W1/W2 nếu còn) để tiết kiệm chi phí về `$0`.
- **Đồng bộ 2 tài khoản Learner Lab:** Cả `24110240` (`0841-6950-8748`) và `24110342` (`6546-5425-7336`) đều đã chạy `cleanup_all` xóa sạch stack W1/W2 cũ rồi chạy `deploy_all` dựng lại `appointment-full-stack` từ đầu, đảm bảo 2 môi trường giống hệt nhau 100%.

### 2.2. Bảo mật (Security Hardening)
- **Strict CORS (Least-Privilege Origin):**
  - API Gateway `CorsConfiguration.AllowOrigins` chỉ cho phép đúng S3 Website origin `http://appointment-ui-<AccountId>-us-east-1.s3-website-us-east-1.amazonaws.com`.
  - Cả 4 hàm Lambda (`create_booking`, `list_bookings`, `cancel_booking`, `export_ical`) đọc biến môi trường `ALLOWED_ORIGIN` do CloudFormation truyền xuống, thay thế hoàn toàn wildcard `"*"`.
- **API Gateway Throttling:** Cấu hình `ThrottlingBurstLimit: 10`, `ThrottlingRateLimit: 10` ở `DefaultRouteSettings` để bảo vệ giới hạn tối đa 10 concurrent executions của Lambda trên AWS Learner Lab.
- **Encryption at Rest:** Bật SSE-S3 (`AES256`) trên S3 Bucket và Server-Side Encryption (`SSEEnabled: true`) trên bảng DynamoDB `Appointments`.
- **Quản lý cấu hình tập trung (SSM Parameter Store):** Lưu `/appointment-scheduling/config/allowed-origin` và `/appointment-scheduling/config/sns-topic-arn` trong AWS SSM Parameter Store; không lưu bất kỳ access key hay mật khẩu nào trong mã nguồn/Git.

### 2.3. Giám sát & Cảnh báo (CloudWatch Monitoring)
- **CloudWatch Log Groups:** Khai báo tường minh 4 Log Groups `/aws/lambda/appointment-*` với `RetentionInDays: 14` (tránh tích tụ chi phí log).
- **3 CloudWatch Alarms** tự động gửi cảnh báo qua SNS Topic `AppointmentReminders` (`TreatMissingData: notBreaching`):
  1. `Appointment-Lambda-Errors-Alarm`: báo động khi tổng `Errors >= 1` trong 5 phút (300 giây) trên `appointment-create-booking`.
  2. `Appointment-Lambda-Throttles-Alarm`: báo động khi `Throttles >= 1` trong 5 phút (300 giây) trên `appointment-create-booking`.
  3. `Appointment-API-5XX-Alarm`: báo động khi HTTP API Gateway phát sinh `5xx >= 1` trong 5 phút (300 giây).
- **CloudWatch Dashboard `AppointmentScheduling-Ops`** (5 widget trực quan):
  1. API Gateway Requests, 4xx (Conflicts) & 5xx.
  2. API Gateway Latency (Average & p95).
  3. Lambda Invocations (4 Functions).
  4. Lambda Errors, Throttles & Avg Duration (ms).
  5. DynamoDB `Appointments` — Read/Write Capacity & Latency (`PutItem`).

---

## 3. Kết quả Kiểm thử End-to-End sau hợp nhất (`tests/test_e2e_w3.py`)

Chạy trực tiếp trên stack hợp nhất `appointment-full-stack` (Account `6546-5425-7336`, Region `us-east-1`):

| # | Ca kiểm thử (Test Case) | Kỳ vọng | Kết quả thực tế |
| :-: | :--- | :--- | :-: |
| 1 | `GET` S3 Static Website UI | `200 OK`, chứa Weekly Calendar UI & đã nhúng API URL thật | ✅ PASS |
| 2 | Strict CORS — Trusted S3 Origin | `Access-Control-Allow-Origin` khớp chính xác S3 origin | ✅ PASS |
| 3 | Strict CORS — Untrusted Origin (`https://untrusted-origin.example.com`) | Không phản chiếu origin lạ, không trả wildcard `*` | ✅ PASS |
| 4 | `POST /bookings` (Slot hợp lệ + EventBridge Scheduler) | `201 Created`, trả về `bookingId`, `reminder` | ✅ PASS |
| 5 | `POST /bookings` trùng slot (Conditional Write) | `409 Conflict` (`SLOT_CONFLICT`) | ✅ PASS |
| 6 | Race condition 5 request đồng thời (`max_workers=5 ≤ 10`) | Đúng 1 `201` + 4 `409` (`[201, 409, 409, 409, 409]`) | ✅ PASS |
| 7 | `GET /bookings?resourceId=...&weekStart=...` | `200 OK`, chứa booking vừa tạo | ✅ PASS |
| 8 | `GET /calendar.ics?resourceId=...` | `200 OK`, `text/calendar`, chuẩn RFC 5545 (`BEGIN:VCALENDAR` / `X-WR-TIMEZONE:Asia/Ho_Chi_Minh`) | ✅ PASS |
| 9 | `DELETE /bookings/{id}` (xóa DynamoDB + Scheduler) | `200 OK`, hủy sạch lịch test | ✅ PASS |
| 10 | SSM Parameter Store (`/appointment-scheduling/config/*`) | Tồn tại đủ 2 parameter, giá trị khớp S3 Origin & SNS ARN | ✅ PASS |
| 11 | CloudWatch Alarms (3) & Dashboard (`AppointmentScheduling-Ops`) | Đủ 3 Alarms gắn SNS & Dashboard tồn tại hợp lệ | ✅ PASS |

- **Tổng kết E2E:** **11/11 PASS** *(chạy lúc `Sat Dec 19 22:37:05 – 22:37:16 +07 2026`, `ApiBaseUrl = https://zvc502wq53.execute-api.us-east-1.amazonaws.com/prod`, mã lịch test `bk-d4662977` & `bk-a365297c` đã xóa sạch)*
- **Latency đo thực tế (12 requests):** `min = 50 ms` · `avg = 485 ms` · `p95 = 1183 ms` *(đối chiếu khớp với biểu đồ CloudWatch Dashboard `15:35 UTC`: `API Gateway Count = 13`, `5xx = 0`, `p95 ≈ 1.2s`, `Errors = 0`, `Throttles = 0`)*

---

## 4. Bằng chứng thực tế (`evidence/w3/`) & Lịch sử Git

Tất cả ảnh trong thư mục `evidence/w3/` được chụp **nguyên màn hình**, thấy rõ **Account ID**, **Region `us-east-1`** và **đồng hồ ngày/giờ hệ thống**:

| File ảnh | Nội dung chứng minh | Tài khoản AWS | Người thực hiện |
| :--- | :--- | :---: | :---: |
| `evidence/w3/cfn-full-stack.png` | CloudFormation stack `appointment-full-stack` trạng thái `CREATE_COMPLETE` + tab Outputs & Tags | `0841-6950-8748` | `24110240` |
| `evidence/w3/cors-strict-apigw.png` | API Gateway CORS khóa đúng S3 Website Origin + Throttling `10/10` | `0841-6950-8748` | `24110240` |
| `evidence/w3/ssm-params.png` | AWS SSM Parameter Store chứa 2 tham số `/appointment-scheduling/config/*` | `0841-6950-8748` | `24110240` |
| `evidence/w3/ui-w3-fixed-date.png` | S3 Website mở trên trình duyệt, lịch tuần hiển thị đúng ngày UTC+7 & kết nối API thật | `0841-6950-8748` | `24110240` |
| `evidence/w3/cw-alarms.png` | 3 CloudWatch Alarms (`Lambda-Errors`, `Lambda-Throttles`, `API-5XX`) trạng thái `OK` nối SNS | `6546-5425-7336` | `24110342` |
| `evidence/w3/cw-dashboard.png` | CloudWatch Dashboard `AppointmentScheduling-Ops` hiển thị đủ 5 widget có dữ liệu thật | `6546-5425-7336` | `24110342` |
| `evidence/w3/e2e-test-w3.png` | Terminal chạy `tests/test_e2e_w3.py` đạt **11/11 PASS** & bảng đo latency | `6546-5425-7336` | `24110342` |

### Danh sách Commit Tuần 3 (Cập nhật hash thật trước khi nộp)
- `@vikevcv` (`24110240`): https://github.com/vikevcv/appointment-scheduling-aws/commit/a63a784 (IaC hợp nhất, scripts 1 lệnh, strict CORS Lambda, fix UI UTC+7), https://github.com/vikevcv/appointment-scheduling-aws/commit/f8cb0ad (evidence W3, README, ai-declaration, worklog).
- `@NguyenThoaizippro` (`24110342`): https://github.com/vikevcv/appointment-scheduling-aws/commit/bd28c52 (`tests/test_e2e_w3.py`), commit hiện tại (evidence Monitoring/E2E, `evidence/w3/README.md`, worklog, `bao-cao-tuan-3.md`).

---

## 5. Phân công & Nhật ký công việc (Worklog)

- **`24110240` (`@vikevcv`):** **8.5 giờ** — Xem chi tiết tại `docs/worklog-w3-24110240.md`.
- **`24110342` (`@NguyenThoaizippro`):** **8.5 giờ** — Xem chi tiết tại `docs/worklog-w3-24110342.md`.

## 6. Khai báo sử dụng AI (Trung thực theo Section 2.2)

- **Có sử dụng AI hỗ trợ** (Gemini / AI Assistant) để gợi ý khung `iac/full-stack.yaml`, script `deploy_all`/`cleanup_all` và khung `tests/test_e2e_w3.py`.
- Toàn bộ mã nguồn và cấu hình đã được cả 2 thành viên đọc hiểu, tự triển khai thật trên 2 tài khoản AWS Learner Lab (`us-east-1`), tự chạy kiểm thử 11/11 PASS và ghi chi tiết vào `docs/ai-declaration.md`.

## 7. Kế hoạch Tuần 4 (`26/12/2026 – 01/01/2027`)
1. Chạy **Load/Stress Test** an toàn trong giới hạn Learner Lab (≤ 10 concurrency), thu thập bảng số liệu Latency, Error Rate, Throughput.
2. Kiểm tra **Cost Explorer / AWS Billing** (ước tính chi phí thực tế đợt đồ án & tối ưu hóa chi phí).
3. Dọn dẹp tài nguyên sau phiên demo (`scripts/cleanup_all`) và chụp bằng chứng Cleanup + Cost cuối kỳ.
4. Hoàn thiện **Báo cáo cuối kỳ đầy đủ** (theo đúng cấu trúc 9 chương chuẩn + Appendix A, B của Student Guide, 15–30 trang) và quay **Video Demo ≤ 10 phút** (có mặt/giọng nói cả 2 thành viên).
