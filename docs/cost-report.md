# Báo cáo Chi phí & Dọn dẹp Tài nguyên (Cost Management & Cleanup Report)

> **Đề tài #730:** Appointment Scheduling with Conflict Detection and iCal Export  
> **Trường:** Trường Đại học Công nghệ Kỹ thuật TP.HCM (HCMUTE) — Khoa Công nghệ Thông tin  
> **Môn học:** Điện toán đám mây (Cloud Computing – Đợt 2, HK1 2026–2027)  
> **GVHD:** Huỳnh Xuân Phụng  
> **Nhóm thực hiện:**
> - **SV1 (Trưởng nhóm):** `24110342` (`@NguyenThoaizippro`) — AWS Learner Lab Account: `6546-5425-7336`
> - **SV2 (Thành viên):** `24110240` (`@vikevcv`) — AWS Learner Lab Account: `0841-6950-8748`
> **Tags quản trị chi phí bắt buộc:** `Project=AppointmentScheduling`, `Owner=24110342-24110240`, `Environment=dev`

---

## 1. Chiến lược gắn Tag quản trị chi phí (Cost Allocation Tagging)

Ngay từ Tuần 1 và hợp nhất hoàn chỉnh trong `iac/full-stack.yaml` (Tuần 3–4), toàn bộ tài nguyên hỗ trợ gắn thẻ trên cả hai tài khoản AWS Learner Lab (`us-east-1`) đều được khai báo tự động 3 thẻ:

| Tag Key | Tag Value | Mục đích quản trị |
| :--- | :--- | :--- |
| `Project` | `AppointmentScheduling` | Nhóm chi phí theo dự án trên AWS Cost Explorer / Resource Groups Tagging API |
| `Owner` | `24110342-24110240` | Xác định nhóm sinh viên chịu trách nhiệm vận hành và dọn dẹp |
| `Environment` | `dev` | Phân tách môi trường thực hành phát triển / kiểm thử |

Các tài nguyên được kiểm toán thẻ tự động qua `scripts/collect_cost_w4.py` (lưu nguyên vẹn log tại `evidence/w4/cost-audit-<AccountId>.log`):
- 2 S3 Buckets (`appointment-ui-<AccountId>-us-east-1`, `appointment-artifacts-<AccountId>-us-east-1`)
- 1 DynamoDB Table (`Appointments` + 2 GSI `bookingId-index`, `userEmail-index`)
- 1 SNS Topic (`AppointmentReminders`)
- 2 SSM Parameters (`/appointment-scheduling/config/allowed-origin`, `/appointment-scheduling/config/sns-topic-arn`)
- 4 Lambda Functions (`appointment-create-booking`, `list-bookings`, `cancel-booking`, `export-ical`)
- 1 HTTP API Gateway (`AppointmentSchedulingAPI` + stage `prod`)
- 4 CloudWatch Log Groups (`/aws/lambda/appointment-*`)
- CloudFormation Stack (`appointment-full-stack`)

---

## 2. Kết quả đo chi phí thực tế trên AWS Learner Lab (Tháng 12/2026)

### 2.1. Số liệu ghi nhận trên 2 tài khoản Learner Lab
Trong suốt 4 tuần triển khai, kiểm thử E2E (Tuần 3) và kiểm thử tải / xung đột (Tuần 4), tổng khối lượng sử dụng thực tế trên mỗi tài khoản gồm khoảng **150–300 HTTP requests**, **< 5 MB dữ liệu trên S3/DynamoDB**, **< 30 email SNS** và **1 CloudWatch Dashboard (5 biểu đồ)**:

| Hạng mục theo dõi | Account `0841-6950-8748` (`24110240`) | Account `6546-5425-7336` (`24110342`) | Minh chứng trong `evidence/w4/` |
| :--- | :---: | :---: | :--- |
| **Ngân sách AWS Learner Lab ($50 credit)** | **`$0.93`** / `$50.00` | `$0.90` / `$50.00` | Ảnh chụp Cost Explorer & `cost-audit-*.log` |
| **Cost Explorer (Group by Service)** | **`$0.9283`** *(6 dịch vụ Serverless cốt lõi cộng lại `< $0.0004`: `Lambda $0.00`, `API GW $0.000039`, `DynamoDB $0.000018`, `S3 $0.000325`, `SNS $0.00`; còn `CloudWatch $0.9278` do Dashboard prorated 9 ngày)* | `**`$0.8616`** *(6 dịch vụ Serverless cốt lõi cộng lại `< $0.0004`: `Lambda $0.00`, `API GW $0.000056`, `DynamoDB $0.000051`, `S3 $0.000228`, `SNS $0.00`; còn `CloudWatch $0.8612` do Dashboard prorated)*` | `cost-by-service-24110240.png`, `cost-by-service-24110342.png`, `cost-audit-*.log` |
| **Cost Explorer (Group by Tag `Project`)** | **19/19 tài nguyên** gắn đủ tag `Project=AppointmentScheduling` *(Cost Explorer hiện `Project$ = $0.9283` do `voclabs` chưa bật Cost Allocation Tags → xác minh trực tiếp qua AWS Resource Groups)* | Đã gắn tag đồng bộ 100% qua IaC | `cost-by-tag-24110240.png`, `cost-audit-*.log` |

*(Ghi chú thực tế môi trường AWS Academy Learner Lab: role `voclabs` đôi khi giới hạn quyền kích hoạt Cost Allocation Tags trong Billing Console hoặc trễ 24h cập nhật dữ liệu Cost Explorer; nhóm ghi lại đầy đủ cả ảnh chụp Console thực tế lẫn raw log `evidence/w4/cost-audit-<AccountId>.log` xuất từ `scripts/collect_cost_w4.py` để đối chiếu minh bạch.)*

### 2.2. Bảng tính đơn giá Serverless thực tế (không phụ thuộc Free Tier)
Để chứng minh kiến trúc có hiệu quả kinh tế bền vững ngay cả khi hết ưu đãi AWS Free Tier, nhóm tính toán chi phí theo bảng giá niêm yết tại `us-east-1` cho **2 quy mô**: (A) quy mô đồ án thực tế 4 tuần (~500 lượt gọi API) và (B) quy mô vận hành thật cho một Khoa/Trường (~50.000 lượt đặt/xem lịch/tháng):

| Dịch vụ AWS (`us-east-1`) | Đơn giá niêm yết (On-Demand, không tính Free Tier) | Chi phí thực tế 4 tuần (~500 reqs) | Ước tính quy mô Trường (50.000 reqs/tháng) |
| :--- | :--- | :-: | :-: |
| **Amazon API Gateway (HTTP API v2)** | `$1.00` / 1 triệu requests | `$0.0005` | `$0.0500` |
| **AWS Lambda** (Python 3.12, 256 MB, TB ~180 ms) | `$0.20` / 1M reqs + `$0.0000166667` / GB-giây | `$0.0005` | `$0.0475` |
| **Amazon DynamoDB (`PAY_PER_REQUEST`)** | `$1.25` / 1M WRU · `$0.25` / 1M RRU · `$0.25` / GB-tháng | `$0.0004` | `$0.0350` |
| **Amazon EventBridge Scheduler** | `$1.00` / 1 triệu invocations (Free Tier: 14M/tháng) | `$0.0001` | `$0.0200` |
| **Amazon SNS (Email)** | `$2.00` / 100.000 email notifications | `$0.0006` | `$0.4000` |
| **Amazon S3** (Static UI + Artifact ZIP < 5 MB) | `$0.023` / GB-tháng + `$0.0004` / 1.000 GET | `$0.0010` | `$0.0210` |
| **AWS SSM Parameter Store** (2 Standard params) | `$0.00` (Standard tier miễn phí hoàn toàn) | `$0.0000` | `$0.0000` |
| **Amazon CloudWatch** (Logs 14d, 3 Alarms, 1 Dashboard) | `$0.10` / Alarm-tháng · `$3.00` / Dashboard (Free Tier: 10 Alarms, 3 Dashboards) | `$0.00` *(Free Tier)* / `~$0.10` *(chạy ngắn ngày)* | `$0.00` *(trong Free Tier)* hoặc `$3.35` *(ngoài Free Tier)* |
| **Tổng cộng** | | **`< $0.05` / đợt đồ án** | **`~$0.57 – $3.92` / tháng** |

**So sánh với kiến trúc máy chủ truyền thống:** Nếu dựng cùng hệ thống bằng `1 × EC2 t3.small` (`~$15.18/tháng`) + `1 × RDS db.t3.micro` (`~$13.14/tháng`) + `Application Load Balancer` (`~$16.43/tháng`), chi phí nền cố định sẽ tốn **`~$44.75/tháng`** dù ban đêm và cuối tuần không có sinh viên đặt phòng. Mô hình 100% Serverless giúp **tiết kiệm > 91% – 98% chi phí** và đưa chi phí nhàn rỗi (idle cost) về đúng **`$0.00/giờ`**.

---

## 3. Năm giải pháp tối ưu chi phí đã áp dụng trong mã nguồn & IaC

1. **Chọn HTTP API (API Gateway v2) thay cho REST API (v1):** Đơn giá `$1.00/1M requests` rẻ hơn ~71% so với REST API v1 (`$3.50/1M requests`) và giảm độ trễ xử lý proxy.
2. **DynamoDB `BillingMode: PAY_PER_REQUEST` + Truy vấn chính xác bằng PK/SK & GSI:** Không trả phí RCU/WCU dự phòng khi rảnh; dùng `Query` trên khóa chính và 2 GSI (`bookingId-index`, `userEmail-index`), hạn chế quét thừa dữ liệu.
3. **Tự hủy lịch nhắc sau khi chạy (`ActionAfterCompletion: DELETE`) trên EventBridge Scheduler:** Mỗi one-time schedule tự xóa ngay sau khi bắn thông báo tới SNS (hoặc bị xóa chủ động khi gọi `DELETE /bookings/{id}`), không để tích tụ hàng nghìn schedule cũ.
4. **Giới hạn vòng đời Log & Bảo vệ trần tải (Cost Guardrails):**
   - Đặt `RetentionInDays: 14` cho cả 4 CloudWatch Log Groups (`/aws/lambda/appointment-*`) thay vì giữ vĩnh viễn (`Never expire`).
   - Đặt `ThrottlingRateLimit: 10` và `ThrottlingBurstLimit: 10` trên API Gateway để chặn sớm lưu lượng bất thường hoặc vòng lặp client lỗi trước khi gọi vào Lambda/DynamoDB.
5. **Sử dụng SSM Parameter Store Standard Tier thay vì Secrets Manager cho cấu hình không phải mật khẩu xoay vòng:** Tiết kiệm `$0.40/secret/tháng` × 2 tham số mà vẫn tách biệt hoàn toàn cấu hình khỏi code.

---

## 4. Quy trình Dọn dẹp 1 lệnh & Bằng chứng 0 tài nguyên tồn đọng (Cleanup Proof)

Sau khi hoàn thành kiểm thử tải Tuần 4 và ghi hình Video Demo thực tế, cả hai thành viên đều thực thi quy trình dọn dẹp 2 bước:

1. **Xóa toàn bộ hạ tầng bằng 1 lệnh (`scripts/cleanup_all.ps1` / `scripts/cleanup_all.sh`):**
   - Làm rỗng cả 2 S3 buckets (`appointment-ui-*` và `appointment-artifacts-*`).
   - Quét và xóa mọi runtime EventBridge schedule `reminder-*` còn sót (nếu có).
   - Xóa CloudFormation stack `appointment-full-stack` (cùng các stack cũ `appointment-w2-api`, `appointment-w1-foundation` nếu còn) và chờ trạng thái `DELETE_COMPLETE`.
   - Xóa bucket `appointment-artifacts-*` và quét xóa toàn bộ 4 CloudWatch Log Groups `/aws/lambda/appointment-*`.
2. **Xác minh tự động bằng `scripts/verify_cleanup_w4.py`:**
   - Kiểm tra 8 nhóm dịch vụ qua `boto3` (CloudFormation, S3, DynamoDB, Lambda, API Gateway, SNS + EventBridge Scheduler, SSM Parameter Store, CloudWatch Alarms/Dashboards/LogGroups).
   - Xuất báo cáo terminal nguyên vẹn vào repo tại:
     - `evidence/w4/cleanup-verify-084169508748.log` (`24110240`)
     - `evidence/w4/cleanup-verify-654654257336.log` (`24110342`)
   - Đi kèm ảnh chụp nguyên màn hình CloudFormation `DELETE_COMPLETE` (`evidence/w4/cleanup-cfn-24110240.png` và `evidence/w4/cleanup-cfn-24110342.png`) trước khi bấm **End Lab** trên AWS Academy.
