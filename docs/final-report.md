# BÁO CÁO ĐỒ ÁN THỰC HÀNH ĐIỆN TOÁN ĐÁM MÂY (AWS HANDS-ON PROJECT)

## ĐỀ TÀI #730: HỆ THỐNG ĐẶT LỊCH HẸN DÙNG CHUNG VỚI PHÁT HIỆN XUNG ĐỘT KHUNG GIỜ VÀ XUẤT LỊCH ICAL (APPOINTMENT SCHEDULING WITH CONFLICT DETECTION AND ICAL EXPORT)

| Thông tin dự án | Chi tiết |
| :--- | :--- |
| **Trường / Khoa** | Trường Đại học Công nghệ Kỹ thuật TP.HCM (HCMUTE) — Khoa Công nghệ Thông tin |
| **Môn học / Lớp** | Điện toán đám mây (Cloud Computing – Đợt 2, HK1 2026–2027) |
| **Mã & Tên đề tài** | **#730** — *Appointment Scheduling with Conflict Detection and iCal Export* *(Nhóm: Serverless)* |
| **Giảng viên hướng dẫn** | ThS. Huỳnh Xuân Phụng |
| **Sinh viên 1 (Trưởng nhóm)** | `24110342` — GitHub: `@NguyenThoaizippro` — AWS Learner Lab Account: `6546-5425-7336` |
| **Sinh viên 2 (Thành viên)** | `24110240` — GitHub: `@vikevcv` (`ViKev`) — AWS Learner Lab Account: `0841-6950-8748` |
| **Thời gian thực hiện** | `04/12/2026` – `01/01/2027` (4 tuần · Tổng giờ công: `68.0 giờ` / 2 sinh viên) |
| **AWS Region & IAM** | `us-east-1` (N. Virginia) · `LabRole` (`0` tài nguyên `AWS::IAM::*` tự tạo) |
| **Git Repository** | https://github.com/vikevcv/appointment-scheduling-aws |
| **Video Demo (≤ 10 phút)** | `https://drive.google.com/file/d/1bxPqdPkTRt2PNW773F3X4kb4ndcbfmct/view?usp=drivesdk` |

---

## Chương 1. Giới thiệu (Introduction)

### 1.1. Bối cảnh và bài toán thực tế
Tại các trường đại học, nhu cầu mượn phòng họp nhóm, phòng seminar, phòng lab chuyên đề hoặc đặt lịch tư vấn đồ án với giảng viên diễn ra liên tục mỗi tuần. Khi quản lý bằng bảng tính dùng chung hoặc biểu mẫu thủ công, hai lỗi phổ biến thường xuyên xảy ra:
1. **Đặt trùng khung giờ (Double-booking under concurrency):** Khi hai nhóm sinh viên cùng nhìn thấy một khung giờ đang trống (ví dụ Phòng họp A101, Thứ Ba `09:00 – 10:00`) và bấm xác nhận gần như cùng lúc, mô hình kiểm tra kiểu *"đọc trước – ghi sau"* (read-then-write) ở tầng ứng dụng dễ cho phép cả hai lượt ghi đè lên nhau.
2. **Rời rạc với lịch cá nhân và quên lịch hẹn:** Người đặt phải tự chép lại giờ hẹn sang Google Calendar, Microsoft Outlook hoặc Apple Calendar, dẫn đến sai múi giờ hoặc quên buổi hẹn nếu không có cơ chế nhắc tự động trước giờ bắt đầu.

### 1.2. Mục tiêu của đồ án
Đề tài **#730** tập trung xây dựng một dịch vụ đặt lịch hẹn tài nguyên dùng chung hoạt động hoàn toàn theo mô hình **Serverless** trên nền tảng Amazon Web Services (AWS), giải quyết trọn vẹn hai vấn đề trên với bốn mục tiêu kỹ thuật:
- **Đảm bảo tính nguyên tử chống trùng lịch:** Ngăn chặn triệt để hiện tượng đặt trùng ngay ở tầng cơ sở dữ liệu bằng cơ chế ghi có điều kiện (`Conditional Write`) của Amazon DynamoDB, trả mã chuẩn `409 Conflict` khi có tranh chấp đồng thời.
- **Tương thích chuẩn mở iCalendar (RFC 5545):** Cung cấp nguồn xuất file `.ics` chuẩn hóa kèm định danh múi giờ `Asia/Ho_Chi_Minh` để người dùng nhập hoặc đồng bộ trực tiếp vào mọi ứng dụng lịch cá nhân.
- **Tự động hóa thông báo và nhắc lịch:** Gửi email xác nhận tức thì khi đặt/hủy lịch và tự động kích hoạt email nhắc hẹn trước 15 phút bằng Amazon EventBridge Scheduler kết hợp Amazon SNS.
- **Tái tạo hạ tầng bằng một lệnh duy nhất và vận hành tiết kiệm:** Toàn bộ hạ tầng, cấu hình bảo mật và bảng giám sát CloudWatch được đóng gói vào một CloudFormation template hợp nhất (`iac/full-stack.yaml`), có thể dựng mới hoặc dọn sạch về `$0.00` bằng một lệnh CLI trên môi trường AWS Academy Learner Lab.

### 1.3. Phạm vi bàn giao Phase 1 và định hướng mở rộng (Phase 2 – 3)
Trong khuôn khổ 4 tuần của học phần (Phase 1), nhóm bàn giao đầy đủ 6 dịch vụ AWS bắt buộc (`API Gateway`, `Lambda`, `DynamoDB`, `EventBridge Scheduler`, `SNS`, `S3`) cùng các dịch vụ vận hành (`SSM Parameter Store`, `CloudWatch`, `CloudFormation`) và 5 sản phẩm chức năng:
1. Bộ HTTP API đặt lịch, xem lịch theo tuần và hủy lịch (`POST /bookings`, `GET /bookings`, `DELETE /bookings/{bookingId}`).
2. Bảng DynamoDB `Appointments` áp dụng `ConditionExpression` chống trùng slot kèm 2 Global Secondary Indexes (`bookingId-index`, `userEmail-index`).
3. Endpoint xuất lịch `GET /calendar.ics` tuân thủ đặc tả IETF RFC 5545.
4. Luồng nhắc lịch tự động một lần (`at(...)`) qua EventBridge Scheduler + SNS Email.
5. Giao diện lịch trực quan theo tuần (`Weekly Calendar UI`) lưu trữ tĩnh trên Amazon S3.

Kiến trúc và mã nguồn IaC của Phase 1 được thiết kế tách lớp rõ ràng để có thể tái sử dụng trực tiếp cho lộ trình mở rộng đề tài lớn (*Shared-resource booking system for schools*): bổ sung quy tắc ưu tiên, luồng phê duyệt của quản trị viên và đặt lịch lặp định kỳ ở **Phase 2**; bài toán tối ưu xếp lịch tự động có ràng buộc ở **Phase 3** và hướng nghiên cứu thuật toán lập thời khóa biểu (*timetabling algorithms*) mà vẫn giữ nguyên các ràng buộc của AWS Learner Lab.

---

## Chương 2. Kiến trúc hệ thống (Architecture)

### 2.1. Sơ đồ kiến trúc triển khai thực tế
Hình dưới đây thể hiện kiến trúc hoàn chỉnh của hệ thống tương ứng chính xác từng tài nguyên trong stack hợp nhất `appointment-full-stack` (`iac/full-stack.yaml`):

![Sơ đồ kiến trúc cuối kỳ](architecture-final.png)

Luồng xử lý chính gồm 8 bước khép kín:
1. Trình duyệt người dùng tải giao diện tĩnh `Weekly Calendar UI` (`index.html`) từ S3 Static Website endpoint (`HTTP 200`).
2. Giao diện gọi các API HTTPS trên `AppointmentSchedulingAPI` (`API Gateway HTTP API v2`, stage `prod`) dưới sự kiểm soát của **Strict CORS** (chỉ chấp nhận duy nhất origin S3 Website của tài khoản tương ứng) và bộ giới hạn tốc độ `10 req/s`.
3. API Gateway chuyển tiếp sự kiện theo chuẩn payload `AWS_PROXY v2.0` vào 4 hàm AWS Lambda Python 3.12 chạy dưới quyền `LabRole`.
4. Các hàm Lambda đọc/ghi bảng DynamoDB `Appointments` (`PAY_PER_REQUEST`, bật mã hóa SSE). Khi tạo lịch mới, `appointment-create-booking` thực thi `PutItem` kèm điều kiện `attribute_not_exists(PK) AND attribute_not_exists(SK)`.
5. Nếu ghi DynamoDB thành công và thời điểm nhắc (`startTime - 15 phút`) nằm ở tương lai, hàm tạo một lịch nhắc một lần `reminder-<bookingId>` trên **Amazon EventBridge Scheduler** với chế độ `ActionAfterCompletion: DELETE`. Khi người dùng hủy lịch qua `DELETE /bookings/{bookingId}`, hàm `appointment-cancel-booking` tra cứu `PK/SK` qua GSI `bookingId-index`, xóa bản ghi DynamoDB và xóa luôn schedule nhắc tương ứng.
6. Đúng thời điểm `T - 15 phút`, EventBridge Scheduler mượn quyền `LabRole` gọi thẳng vào topic **Amazon SNS** `AppointmentReminders` (kết hợp cùng luồng thông báo xác nhận/hủy tức thì từ Lambda).
7. Toàn bộ log và chỉ số vận hành từ API Gateway, Lambda và DynamoDB đổ về **Amazon CloudWatch**. Ba CloudWatch Alarms theo dõi `Lambda Errors`, `Lambda Throttles` và `API 5XX`; khi vượt ngưỡng sẽ kích hoạt `AlarmActions` bắn cảnh báo sang cùng topic SNS.
8. Amazon SNS chuyển phát email nhắc hẹn và cảnh báo vận hành đến hộp thư đã xác nhận của người dùng và nhóm quản trị.

### 2.2. Lý do lựa chọn từng dịch vụ AWS
Bảng dưới đây đối chiếu vai trò kỹ thuật, lý do chọn từng dịch vụ và phương án thay thế đã cân nhắc:

| Dịch vụ AWS | Vai trò trong đề tài #730 | Lý do lựa chọn (so với phương án thay thế) |
| :--- | :--- | :--- |
| **Amazon S3** | Lưu trữ giao diện `Weekly Calendar UI` và gói `.zip` mã nguồn Lambda (`appointment-artifacts-*`) | Phục vụ file HTML/CSS/JS tĩnh trực tiếp với độ bền `11 nines`, không tốn EC2/Nginx chạy nền và chi phí xấp xỉ `$0.00`. |
| **Amazon API Gateway (HTTP API v2)** | Cửa ngõ HTTPS cho 4 route RESTful + kiểm soát CORS & Throttling | Rẻ hơn ~71% và độ trễ proxy thấp hơn REST API v1; hỗ trợ cấu hình CORS gốc và giới hạn `Burst/Rate = 10` bảo vệ Lambda. |
| **AWS Lambda (Python 3.12)** | Thực thi 4 nghiệp vụ `create`, `list`, `cancel`, `export_ical` | Không tốn chi phí khi không có lượt đặt phòng; khởi động nhanh với Python 3.12 (`boto3` tích hợp sẵn, không cần thư viện ngoài nặng nề). |
| **Amazon DynamoDB** | Lưu trữ slot lịch hẹn và kiểm soát tranh chấp | Hỗ trợ `ConditionExpression` nguyên tử trên mỗi cặp `(PK, SK)` với độ trễ một chữ số mili-giây mà không cần quản lý kết nối hay khóa giao dịch phức tạp như RDS. |
| **Amazon EventBridge Scheduler** | Hẹn giờ bắn nhắc lịch đúng thời điểm `startTime - 15 phút` | Hỗ trợ lịch chạy một lần (`at(yyyy-mm-ddThh:mm:ss)`) kèm múi giờ `Asia/Ho_Chi_Minh` và tự xóa sau khi hoàn tất (`ActionAfterCompletion: DELETE`), ưu việt hơn cron polling mỗi phút. |
| **Amazon SNS** | Gửi email xác nhận, hủy lịch, nhắc hẹn và cảnh báo CloudWatch Alarms | Tích hợp gốc (native target) với cả EventBridge Scheduler lẫn CloudWatch Alarms mà không cần dựng SMTP server riêng. |
| **AWS SSM Parameter Store** | Lưu tập trung `allowed-origin` và `sns-topic-arn` | Miễn phí ở Standard Tier, quản lý tham số cấu hình rõ ràng kèm gắn tag đầy đủ. |
| **Amazon CloudWatch** | Lưu log 14 ngày, 3 Alarms và Dashboard 5 biểu đồ | Cung cấp khả năng quan sát toàn diện từ API Gateway xuống Lambda và DynamoDB mà không cần cài agent. |
| **AWS CloudFormation** | Quản lý toàn bộ hạ tầng dưới dạng mã (`iac/full-stack.yaml`) | Cho phép tái tạo chính xác 100% hệ thống trên cả hai tài khoản Learner Lab của hai thành viên chỉ bằng một lệnh. |

### 2.3. Thiết kế tuân thủ các giới hạn cứng của AWS Learner Lab
Mọi quyết định kiến trúc đều được kiểm chứng đối chiếu với quy định của AWS Academy Learner Lab:
- **Region hợp lệ:** Triển khai cố định tại `us-east-1` (N. Virginia).
- **Không tạo tài nguyên IAM (`0 AWS::IAM::*`):** Template `iac/full-stack.yaml` (597 dòng) hoàn toàn không chứa `AWS::IAM::Role`, `User` hay `Policy`. Cả 4 hàm Lambda và các lịch nhắc EventBridge Scheduler đều nhận tham số `LabRoleArn` (`arn:aws:iam::<AccountId>:role/LabRole`).
- **Tôn trọng trần `Lambda ≤ 10 concurrent executions`:** Đặt `ThrottlingRateLimit: 10` và `ThrottlingBurstLimit: 10` ngay trên stage `prod` của API Gateway; đồng thời thiết kế mọi kịch bản kiểm thử đồng thời ở mức `5 – 8` luồng song song.
- **Không dùng EC2 / RDS / NAT Gateway chạy nền:** Loại bỏ hoàn toàn nguy cơ quên tắt máy ảo làm cạn ngân sách `$50` của tài khoản Lab.

### 2.4. Phân tích Tính sẵn sàng (Availability), Bảo mật (Security) và Chi phí (Cost)
- **Availability:** S3, API Gateway, Lambda, DynamoDB, EventBridge Scheduler và SNS đều là các dịch vụ quản lý đa vùng sẵn sàng (Multi-AZ managed services) mặc định trong vùng `us-east-1`, không có điểm lỗi đơn lẻ (Single Point of Failure) ở tầng máy chủ hay vùng khả dụng.
- **Security:** Áp dụng chặt chẽ mô hình ít đặc quyền nhất trong phạm vi Lab (Strict CORS khớp chính xác URL S3, khóa toàn bộ truy cập công khai trên bucket chứa code artifact, mã hóa dữ liệu nghỉ AES-256/KMS mặc định trên S3 và DynamoDB, giao tiếp API qua HTTPS TLS 1.2+, không lưu khóa bí mật trong mã nguồn).
- **Cost:** Chi phí tỉ lệ thuận tuyệt đối với số lượt gọi thực tế (`$0.00/giờ` khi rảnh), tổng chi phí suốt 4 tuần thực hành trên mỗi tài khoản chưa tới `$0.05`.

---

## Chương 3. Chi tiết triển khai hệ thống (Implementation)

### 3.1. Thiết kế bảng DynamoDB và cơ chế chống trùng lịch nguyên tử
Bảng `Appointments` được cấu hình ở chế độ `PAY_PER_REQUEST` để tối ưu chi phí theo tải thực tế:
- **Partition Key (`PK`):** `RESOURCE#<resourceId>` (ví dụ `RESOURCE#ROOM-A101`). Cách gom nhóm theo mã tài nguyên giúp truy vấn toàn bộ lịch của một phòng trong tuần bằng một lệnh `Query` duy nhất.
- **Sort Key (`SK`):** `SLOT#<YYYY-MM-DD>#<HH:MM>` (ví dụ `SLOT#2026-12-21#08:00`). Vì `SK` được sắp xếp theo thứ tự từ điển khớp với thứ tự thời gian ISO-8601, phép toán `SK BETWEEN 'SLOT#2026-12-21#' AND 'SLOT#2026-12-27#~'` lấy chính xác lịch 7 ngày mà không cần `Scan`.
- **Cơ chế chống trùng khung giờ:** Mỗi khung giờ của một tài nguyên ánh xạ duy nhất tới một khóa chính `(PK, SK)`. Trong hàm `create_booking`, lệnh ghi sử dụng:
  ```python
  table.put_item(
      Item=item,
      ConditionExpression="attribute_not_exists(PK) AND attribute_not_exists(SK)",
  )
  ```
  DynamoDB thực thi kiểm tra điều kiện và ghi dữ liệu như **một thao tác nguyên tử đơn lẻ** tại phân vùng lưu trữ. Khi 8 request tới cùng lúc cho cùng một slot, chỉ đúng 1 request đến phân vùng trước tiên nhận kết quả thành công (`201 Created`); 7 request còn lại bị DynamoDB từ chối tức thì với mã ngoại lệ `ConditionalCheckFailedException`, được Lambda bắt và trả về HTTP `409 Conflict` (`error: "SLOT_CONFLICT"`).
- **Hai Global Secondary Indexes (GSI):**
  1. `bookingId-index` (HASH: `bookingId`): phục vụ thao tác hủy lịch `DELETE /bookings/{bookingId}` khi client chỉ truyền mã định danh `bk-xxxxxxxx`, giúp tìm ra đúng cặp `(PK, SK)` gốc bằng `Query` O(1) thay vì quét toàn bảng.
  2. `userEmail-index` (HASH: `userEmail`, RANGE: `SK`): phục vụ lọc và xuất lịch `.ics` cá nhân của từng người đặt theo thứ tự thời gian tăng dần.

### 3.2. Triển khai 4 hàm AWS Lambda (Python 3.12)
Bốn hàm Lambda được tách riêng trách nhiệm theo từng route nghiệp vụ, bộ nhớ `256 MB`, nhận cấu hình qua biến môi trường (`TABLE_NAME`, `SNS_TOPIC_ARN`, `LAB_ROLE_ARN`, `SCHEDULER_GROUP`, `ALLOWED_ORIGIN`):
1. **`appointment-create-booking` (`POST /bookings`):** Kiểm tra hợp lệ đầu vào (định dạng JSON, các trường bắt buộc, định dạng giờ `HH:MM` và điều kiện `startTime < endTime`), thực thi `Conditional PutItem`, khởi tạo lịch nhắc `reminder-<bookingId>` trên EventBridge Scheduler nếu thời điểm nhắc còn ở tương lai và gửi thông báo xác nhận qua SNS.
2. **`appointment-list-bookings` (`GET /bookings`):** Nhận `resourceId` và ngày đầu tuần `weekStart`, tính khoảng ngày 7 ngày và thực thi `Query` theo `PK` + `SK BETWEEN` để trả danh sách lịch hẹn JSON cho lưới lịch tuần.
3. **`appointment-cancel-booking` (`DELETE /bookings/{bookingId}`):** Truy vấn `bookingId-index` (trả `404 Not Found` nếu không tồn tại), xóa bản ghi khỏi bảng `Appointments`, gọi `scheduler.delete_schedule` dọn sạch lịch nhắc tương ứng (bắt an toàn `ResourceNotFoundException` nếu lịch nhắc đã tự chạy và tự xóa trước đó), rồi gửi thông báo hủy qua SNS.
4. **`appointment-export-ical` (`GET /calendar.ics`):** Hỗ trợ xuất lịch theo `resourceId` hoặc theo `email` (qua `userEmail-index`), dựng nội dung văn bản tuân thủ chặt chẽ chuẩn **RFC 5545** với dòng kết thúc `\r\n` (`CRLF`), khối `VTIMEZONE` chuẩn cho `Asia/Ho_Chi_Minh` (`UTC+0700`), trường `UID:<bookingId>@appointment-scheduling.hcmute`, `DTSTAMP`, `DTSTART;TZID=Asia/Ho_Chi_Minh`, `DTEND;TZID=Asia/Ho_Chi_Minh` và trả header `Content-Type: text/calendar; charset=utf-8` kèm `Content-Disposition: attachment`.

### 3.3. Nhắc lịch tự động với EventBridge Scheduler và Amazon SNS
Khác với quy tắc EventBridge truyền thống dựa trên biểu thức `cron`, **EventBridge Scheduler** cho phép định nghĩa biểu thức một lần:
- `ScheduleExpression = f"at({remind_dt.strftime('%Y-%m-%dT%H:%M:%S')})"`
- `ScheduleExpressionTimezone = "Asia/Ho_Chi_Minh"`
- `FlexibleTimeWindow = {"Mode": "OFF"}` (bắn chính xác đúng phút hẹn)
- `ActionAfterCompletion = "DELETE"` (tự thu hồi tài nguyên ngay sau khi gửi tin nhắn tới `arn:aws:scheduler:::aws-sdk:sns:publish` hoặc SNS Target ARN).

### 3.4. Giao diện Weekly Calendar UI trên Amazon S3
Giao diện `frontend/index.html` được viết gọn bằng HTML5, CSS Grid và Vanilla JavaScript (không phụ thuộc framework build phức tạp), hiển thị trực quan lưới 5 ngày làm việc (Thứ Hai – Thứ Sáu) × 6 khung giờ tiêu chuẩn (`08:00–09:00` đến `15:00–16:00`), cho phép chọn phòng (`ROOM-A101`, `ROOM-B202`, `LAB-CLOUD-01`), chuyển tuần, bấm vào ô trống để đặt lịch, bấm vào ô đã đặt để hủy lịch trực tiếp và tải file `.ics` bằng một cú nhấp chuột. Khi chạy `deploy_all`, URL thực tế của API Gateway (`ApiBaseUrl`) được nhúng tự động vào bản phân phối trên S3 giúp trang web hoạt động ngay khi mở.

### 3.5. Hợp nhất IaC một lệnh và quy trình đồng bộ trên hai tài khoản Learner Lab
Vì hai thành viên làm việc trên **hai tài khoản AWS Learner Lab độc lập** (`24110342` trên `6546-5425-7336` và `24110240` trên `0841-6950-8748`), nhóm xây dựng template hợp nhất `iac/full-stack.yaml` (597 dòng) cùng bộ script đa nền tảng `scripts/deploy_all.{ps1,sh}` và `scripts/cleanup_all.{ps1,sh}`. Mọi định danh toàn cầu như tên S3 bucket đều được tham số hóa tự động theo `${AWS::AccountId}` và `${AWS::Region}`, nhờ đó chỉ cần chạy duy nhất một lệnh `./scripts/deploy_all.sh` (trên CloudShell/macOS) hoặc `.\scripts\deploy_all.ps1` (trên Windows PowerShell) là cả hai tài khoản dựng lên hai hệ thống giống hệt nhau 100% trong khoảng 2 phút.

---

## Chương 4. Bảo mật và Tuân thủ Quy định Lab (Security & Lab Compliance)

### 4.1. Quản lý định danh và quyền truy cập (`LabRole`)
Toàn bộ hệ thống tuân thủ nghiêm quy tắc không khởi tạo bất kỳ tài nguyên `AWS::IAM::*` nào. Quyền thực thi của 4 hàm Lambda và quyền chuyển phát thông báo từ EventBridge Scheduler sang SNS đều sử dụng role có sẵn `arn:aws:iam::<AccountId>:role/LabRole`. Ngoài ra, quyền để API Gateway gọi vào từng hàm Lambda được cấp tường minh theo từng route cụ thể thông qua 4 tài nguyên `AWS::Lambda::Permission` với `SourceArn` giới hạn đúng `ApiId` và đường dẫn route (`/bookings`, `/bookings/*`, `/calendar.ics`).

### 4.2. Kiểm soát biên mạng: Strict CORS, Bucket Policy và API Throttling
- **Strict CORS hai lớp:** Thay vì mở rộng `Access-Control-Allow-Origin: *`, nhóm khóa chặt danh sách `AllowOrigins` trên HTTP API Gateway và biến môi trường `ALLOWED_ORIGIN` trong cả 4 hàm Lambda về đúng địa chỉ S3 Static Website `http://appointment-ui-<AccountId>-us-east-1.s3-website-us-east-1.amazonaws.com`. Kiểm thử thực tế xác nhận trình duyệt từ tên miền lạ (`https://untrusted-origin.example.com`) không nhận được header cấp quyền CORS (`ACAO=''`).
- **Phân tách S3 Public và Private:** Bucket `appointment-ui-*` chỉ cấp duy nhất quyền đọc đối tượng (`s3:GetObject`) để phục vụ trang giao diện tĩnh; trong khi bucket `appointment-artifacts-*` chứa gói zip mã nguồn Lambda bị khóa toàn bộ 4 cờ `PublicAccessBlockConfiguration = true`.
- **Chống lạm dụng API (Throttling):** Cấu hình `ThrottlingBurstLimit: 10` và `ThrottlingRateLimit: 10` trên stage `prod` vừa ngăn chặn tấn công làm ngập request vừa giữ số lượng Lambda chạy đồng thời luôn nằm trong ngưỡng an toàn của Learner Lab.

### 4.3. Mã hóa dữ liệu (Encryption in Transit & at Rest)
- **Khi truyền tải (In Transit):** Toàn bộ lưu lượng gọi REST API và tải lịch `.ics` qua API Gateway bắt buộc đi qua HTTPS (TLS 1.2/1.3).
- **Khi lưu trữ (At Rest):** Bật mã hóa phía máy chủ `SSE-S3` (`AES256`) trên bucket giao diện S3 và bật `SSESpecification: SSEEnabled: true` (mã hóa bằng khóa AWS owned KMS key) trên bảng DynamoDB `Appointments` cùng cả 2 GSI.

### 4.4. Quản lý tham số cấu hình và bảo vệ khóa bí mật
Các tham số môi trường dùng chung (`/appointment-scheduling/config/allowed-origin` và `/appointment-scheduling/config/sns-topic-arn`) được quản trị tập trung trên **AWS Systems Manager (SSM) Parameter Store**. Tệp `.gitignore` chặn triệt để `.env`, `*.pem`, `*.ppk`, `credentials`, `*secret*.json`. Kết quả quét toàn bộ lịch sử commit trên repository xác nhận **0 khóa truy cập AWS hay thông tin nhạy cảm bị lộ**.

---

## Chương 5. Kiểm thử, Giám sát và Phân tích Kết quả (Testing, Monitoring & Results)

### 5.1. Kế hoạch và kịch bản kiểm thử qua các giai đoạn
Nhóm xây dựng 3 bộ kiểm thử tự động bằng Python lưu trong thư mục `tests/`:
1. `tests/test_api_w2.py` (Tuần 2 – 8 kịch bản): Kiểm chứng logic CRUD cơ bản, mã lỗi `400`/`404`/`409`, định dạng RFC 5545 và bài test tranh chấp 5 luồng.
2. `tests/test_e2e_w3.py` (Tuần 3 – 11 kịch bản): Kiểm thử tích hợp toàn diện sau khi hợp nhất stack `appointment-full-stack`, bổ sung kiểm chứng S3 UI, Strict CORS (trusted vs untrusted), SSM Parameter Store, 3 CloudWatch Alarms và Dashboard.
3. `tests/test_load_w4.py` (Tuần 4 – 4 nhóm kịch bản tải, tổng cộng **75+ HTTP requests có đo thời gian** + kiểm tra biên): Thiết kế lớp `TeeLogger` tự động ghi nguyên vẹn toàn bộ nhật ký chạy trên terminal vào `evidence/w4/load-test-<AccountId>.log` và file số liệu `load-test-<AccountId>.json` để lưu trực tiếp vào Git theo yêu cầu của GVHD.

### 5.2. Kết quả đo đạc thực tế và phân tích kỹ thuật
**A. Kết quả E2E chuẩn hóa (Tuần 3 trên Account `6546-5425-7336`):**
- Đạt **11/11 PASS** (`evidence/w3/e2e-test-w3.png`): S3 UI phản hồi trong `57 ms`; tranh chấp 5 luồng trả đúng `[201, 409, 409, 409, 409]`; độ trễ trên 12 request đạt `min = 50 ms`, `avg = 485 ms`, `p95 = 1183 ms`.

**B. Kết quả Kiểm thử Tải, Tranh chấp 8 luồng & Biên (Tuần 4 — `tests/test_load_w4.py`):**

| Endpoint / Thao tác | Số mẫu | Min (ms) | p50 (ms) | Avg (ms) | p95 (ms) | Max (ms) |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| `POST /bookings` *(create + 3 vòng 8-way race)* | `39` | `68.4` | `113.9` | `154.4` | `347.7` | `368.8` |
| `GET /bookings` *(truy vấn lịch 7 ngày)* | `11` | `44.8` | `145.3` | `247.4` | `794.5` | `794.5` |
| `GET /calendar.ics` *(sinh feed RFC 5545)* | `6` | `47.9` | `60.4` | `58.6` | `62.7` | `62.7` |
| `DELETE /bookings/{id}` *(GSI lookup + xóa)* | `18` | `82.7` | `106.1` | `406.3` | `1140.8` | `1153.7` |
| **Tổng hợp toàn bộ (Overall Timed Requests)** | **`75`** | **`40.7`** | **`109.1`** | **`219.3`** | **`1106.3`** | **`1153.7`** |

- **So sánh Cold Start và Warm Start:** Lượt gọi `POST /bookings` đầu tiên ghi nhận `295.3 ms` do quá trình khởi tạo môi trường thực thi Python 3.12 container và thiết lập kết nối TLS tới 3 dịch vụ (`DynamoDB`, `EventBridge Scheduler`, `SNS`). Khi container đã ấm (Warm), trung bình các lượt `POST` thành công giảm xuống còn `94.5 ms`.
- **Phân tích tính nguyên tử dưới tranh chấp cao (8 luồng × 3 vòng = 24 requests):** Trong cả 3 vòng bắn đồng thời 8 luồng vào cùng một slot, hệ thống luôn trả về chính xác **1 mã `201` và 7 mã `409` (`0` bản ghi trùng, `0` lỗi `5xx`)**. Đáng chú ý, các request nhận `409 Conflict` hoàn tất rất nhanh (`~50 – 180 ms`), trong khi request thắng cuộc (`201 Created`) mất nhiều thời gian hơn (`~400 – 1100 ms`). Nguyên nhân kỹ thuật là các luồng thua cuộc kết thúc ngay sau bước `DynamoDB.put_item` bị từ chối điều kiện, còn luồng thắng cuộc phải thực hiện thêm 2 lời gọi API mạng tiếp theo để tạo lịch nhắc trên EventBridge Scheduler và xuất bản email xác nhận lên SNS.
- **Thông lượng tải hỗn hợp (Sustained Mixed Workload):** Với `6` worker song song thực hiện liên tiếp 32 thao tác (10 tạo slot riêng biệt + 8 xem lịch tuần + 4 tải `.ics` + 10 xóa lịch), hệ thống đạt thông lượng **`5.82 req/s`** với tỷ lệ lỗi máy chủ **`5xx = 0.0%`**.

### 5.3. Giám sát vận hành với Amazon CloudWatch
Hệ thống giám sát được định nghĩa hoàn toàn bằng mã trong `iac/full-stack.yaml`:
1. **4 CloudWatch Log Groups** (`/aws/lambda/appointment-*`) với chính sách tự xoá sau `14 ngày`.
2. **3 CloudWatch Alarms** (chu kỳ đánh giá `300 giây`, `Threshold >= 1`, `TreatMissingData: notBreaching`, hành động gửi cảnh báo vào SNS `AppointmentReminders`):
   - `Appointment-Lambda-Errors-Alarm`: giám sát lỗi runtime trên hàm đặt lịch.
   - `Appointment-Lambda-Throttles-Alarm`: phát hiện sớm hiện tượng chạm trần 10 concurrent executions của Learner Lab.
   - `Appointment-API-5XX-Alarm`: giám sát lỗi tầng cổng HTTP API Gateway.
3. **CloudWatch Dashboard `AppointmentScheduling-Ops` (5 Widgets):** Theo dõi trực quan theo thời gian thực gồm (1) Tổng request API Gateway, mã `4xx` (phản ánh số lượt xung đột `409` và lỗi đầu vào `400`) & mã `5xx`; (2) Độ trễ API Gateway `Average` & `p95`; (3) Lượt gọi 4 hàm Lambda; (4) Lỗi, Throttles & thời gian chạy trung bình của Lambda; (5) Năng lực đọc/ghi tiêu thụ (`ConsumedRead/WriteCapacityUnits`) và độ trễ `PutItem` của bảng DynamoDB `Appointments` (~`20–30 ms` ở tầng lưu trữ). Sau toàn bộ đợt kiểm thử tải Tuần 4, cả 3 Alarms đều duy trì trạng thái xanh **`OK`**.

---

## Chương 6. Quản lý Chi phí và Dọn dẹp Tài nguyên (Cost Management & Cleanup)

### 6.1. Chi phí thực tế phát sinh trên AWS Learner Lab
Nhờ gắn đồng bộ bộ thẻ `Project=AppointmentScheduling`, `Owner=24110342-24110240`, `Environment=dev` trên toàn bộ tài nguyên ngay từ trong CloudFormation và script triển khai, nhóm theo dõi chi phí thông qua AWS Cost Explorer (nhóm theo **Service** và theo **Tag `Project`**), thanh ngân sách AWS Academy Learner Lab và script kiểm toán `scripts/collect_cost_w4.py`:
- **Account `0841-6950-8748` (`24110240`):** Mức tiêu thụ ghi nhận **`$0.93 / $50.00`**.
- **Account `6546-5425-7336` (`24110342`):** Mức tiêu thụ ghi nhận **`$0.90 / $50.00`**.
- Chi phí thực tế của toàn bộ các dịch vụ thuộc đề tài #730 trong cả 4 tuần đạt **`< $0.05`** trên mỗi tài khoản (nằm gọn trong hạn mức miễn phí và đơn giá vi mô của Serverless). Ngay cả khi tính theo biểu giá niêm yết không áp dụng Free Tier (chi tiết tại `docs/cost-report.md`), 500 lượt gọi kiểm thử chỉ tương đương **`<$0.01`** cho tầng tính toán/cơ sở dữ liệu, rẻ hơn trên **95%** so với mô hình thuê máy ảo EC2 + RDS chạy liên tục (`~$44.75/tháng`).

### 6.2. Các biện pháp tối ưu chi phí đã áp dụng
1. Sử dụng **HTTP API v2** (`$1.00/1M reqs`) thay cho REST API v1 (`$3.50/1M reqs`).
2. Cấu hình DynamoDB **`PAY_PER_REQUEST`** kết hợp truy vấn đúng khóa `PK/SK` và 2 GSI, đưa chi phí lưu trữ và tính toán lúc nhàn rỗi về `$0.00`.
3. Bật **`ActionAfterCompletion: DELETE`** trên EventBridge Scheduler để lịch nhắc tự hủy ngay sau khi kích hoạt.
4. Giới hạn **`RetentionInDays: 14`** trên cả 4 CloudWatch Log Groups và đặt trần **Throttling `10/10`** ở cửa ngõ API Gateway.
5. Dùng **SSM Parameter Store Standard Tier** (`$0.00`) thay vì Secrets Manager (`$0.40/secret/tháng`) cho các tham số cấu hình không yêu cầu xoay vòng khóa tự động.

### 6.3. Quy trình dọn dẹp một lệnh và bằng chứng 0 tài nguyên tồn đọng
Sau khi hoàn tất kiểm thử tải và ghi hình Video Demo thực tế, cả hai thành viên đều chạy `scripts/cleanup_all.{ps1,sh}` để làm rỗng S3 buckets, xóa mọi schedule `reminder-*`, xóa stack `appointment-full-stack`, xóa bucket `appointment-artifacts-*` và dọn sạch 4 CloudWatch Log Groups. Tiếp theo, script `scripts/verify_cleanup_w4.py` kiểm tra tự động qua 8 nhóm dịch vụ AWS và xuất nhật ký nguyên bản (`evidence/w4/cleanup-verify-084169508748.log` và `cleanup-verify-654654257336.log`) xác nhận **`0` tài nguyên tồn đọng** trước khi bấm **End Lab**.

---

## Chương 7. Các vấn đề thực tế gặp phải và Bài học kinh nghiệm (Problems Met & Lessons Learned)

Trong quá trình triển khai trực tiếp trên hai tài khoản AWS Learner Lab xuyên suốt 4 tuần, nhóm đã gặp và xử lý 6 vấn đề kỹ thuật thực tế:

| Tuần | Vấn đề / Lỗi thực tế gặp phải trên AWS | Nguyên nhân gốc | Cách nhóm đã xử lý & Bài học rút ra |
| :-: | :--- | :--- | :--- |
| **W1** | S3 trả `403 AccessDenied` hoặc CloudFormation từ chối gắn Bucket Policy công khai khi mới tạo bucket giao diện | Mặc định S3 bật `BlockPublicPolicy = true` trên bucket mới nên câu lệnh tạo `AWS::S3::BucketPolicy` bị chặn | Cấu hình tường minh `PublicAccessBlockConfiguration` tắt khóa policy trên bucket giao diện tĩnh `appointment-ui-*`, đồng thời giữ khóa kín 100% trên bucket nội bộ `appointment-artifacts-*`. |
| **W2** | Nhãn ngày trên cột lịch `Weekly Calendar UI` bị lùi mất 1 ngày (ví dụ chọn Thứ Hai `14/12` nhưng cột hiện `13/12`) | Hàm JavaScript `getWeekDates()` ban đầu dùng `d.toISOString().slice(0, 10)` làm đổi mốc `00:00` giờ Việt Nam (`UTC+7`) về `17:00` ngày hôm trước theo giờ UTC | Viết lại hàm định dạng ngày dùng trực tiếp `getFullYear()`, `getMonth() + 1`, `getDate()` theo giờ địa phương và đồng bộ chuẩn `TZID=Asia/Ho_Chi_Minh` xuyên suốt từ UI xuống `.ics` và EventBridge Scheduler. |
| **W3** | Lỗi `AlreadyExists` và `AWS::EarlyValidation::ResourceExistenceCheck (4 errors)` khi hợp nhất từ 2 stack W1/W2 sang 1 stack `appointment-full-stack` | Stack mới quản lý cố định tên bảng `Appointments`, SNS `AppointmentReminders` và 4 CloudWatch Log Groups `/aws/lambda/appointment-*`; khi xóa stack W2 cũ, 4 Log Groups do Lambda tự sinh trước đó vẫn nằm lại ngoài CloudFormation | Xây dựng quy trình `cleanup_all` chạy trước khi chuyển đổi kiến trúc và nâng cấp `cleanup_all` tự quét xóa cả 4 Log Groups `/aws/lambda/appointment-*` lẫn runtime schedules `reminder-*`, giúp lệnh `deploy_all` chạy lại từ con số 0 nhiều lần không gặp lỗi. |
| **W3** | Mất trạng thái nhận email sau khi chạy `cleanup_all` rồi `deploy_all` dựng lại stack mới | Khi xóa stack cũ, SNS Topic `AppointmentReminders` bị xóa cùng các Email Subscriptions đã xác nhận trước đó | Chuẩn hóa vào tài liệu vận hành (`README.md`) bước đăng ký và bấm `Confirm subscription` lại trong hộp thư ngay sau mỗi lần dựng mới hạ tầng hoàn toàn từ đầu. |
| **W3–W4** | Mở CloudWatch Dashboard ngay sau khi vừa chạy xong script test thấy biểu đồ báo `No data available` | Các widget và Alarms cấu hình `Period: 300` (cửa sổ tổng hợp 5 phút) nên CloudWatch cần 2–3 phút sau khi đóng cửa sổ thời gian để vẽ điểm dữ liệu | Rút kinh nghiệm chờ đủ 3–5 phút sau đợt kiểm thử tải và chọn khung nhìn `1h` trên Dashboard để thu được đầy đủ đồ thị thực tế của cả 5 widget. |
| **W4** | Tệp `.gitignore` chặn không cho đưa các file log kiểm thử tải `.log` vào Git | Dòng quy tắc chung `*.log` ở cuối `.gitignore` vô tình ẩn luôn các file raw terminal log trong `evidence/w4/` | Bổ sung ngoại lệ `!evidence/**/*.log` vào `.gitignore` để vừa chặn rác log cục bộ vừa lưu trữ đầy đủ bằng chứng log nguyên bản trong thư mục `evidence/w4/`. |

---

## Chương 8. Bảng đóng góp thành viên và Khai báo sử dụng AI (Team Contribution & AI Usage Declaration)

### 8.1. Bảng tổng hợp đóng góp của hai thành viên (4 tuần)

| Thành viên | Trách nhiệm chính xuyên suốt 4 tuần | Giờ công từng tuần | Tổng giờ (4 tuần) | Chữ ký xác nhận |
| :--- | :--- | :-: | :-: | :-: |
| **SV1 (Trưởng nhóm):**<br>`24110342`<br>GitHub: `@NguyenThoaizippro` | Thiết kế kiến trúc & sơ đồ (`architecture-v1`, `architecture-final`), thiết kế DynamoDB Schema & Conditional Write chống trùng lịch, viết Lambda `create_booking` & `cancel_booking`, tích hợp EventBridge Scheduler + SNS, cấu hình & kiểm chứng CloudWatch Alarms/Dashboard, thực thi E2E & Load/Contention Test trên Account `6546-5425-7336`, biên soạn Báo cáo cuối kỳ và đồng trình bày Video Demo. | W1: `8.5h`<br>W2: `8.5h`<br>W3: `8.5h`<br>W4: `8.5h` | **`34.0 giờ`** | `24110342` |
| **SV2 (Thành viên):**<br>`24110240`<br>GitHub: `@vikevcv` (`ViKev`) | Quản trị Git, Tagging Plan & hợp nhất IaC (`iac/full-stack.yaml`), viết bộ script tự động hóa 1 lệnh (`deploy_all`, `cleanup_all`, `collect_cost_w4`, `verify_cleanup_w4`), cấu hình API Gateway + Strict CORS/Throttling/SSM, viết Lambda `list_bookings` & `export_ical` (RFC 5545), xây dựng `Weekly Calendar UI` trên S3, viết `test_load_w4.py`, lập Báo cáo Chi phí trên Account `0841-6950-8748` và đồng trình bày Video Demo. | W1: `8.5h`<br>W2: `8.5h`<br>W3: `8.5h`<br>W4: `8.5h` | **`34.0 giờ`** | `24110240` |

### 8.2. Khai báo sử dụng công cụ AI (Appendix B — Đầy đủ 4 tuần)

| Hạng mục công việc | Công cụ AI | Nội dung yêu cầu / Mục đích sử dụng | Cách nhóm kiểm chứng, chỉnh sửa và làm chủ kết quả |
| :--- | :--- | :--- | :--- |
| Tài liệu thiết kế nền móng Tuần 1 (`services-rationale.md`, `dynamodb-schema.md`, `api-spec.md`, `sample.ics`) | Gemini / Antigravity AI Assistant | Gợi ý cấu trúc khóa `PK/SK` chống trùng lịch bằng Conditional Write, mẫu `.ics` chuẩn RFC 5545 và đặc tả API Contract. | Rà soát lại toàn bộ access patterns, hiệu chỉnh múi giờ `Asia/Ho_Chi_Minh`, kiểm thử nhập `sample.ics` vào ứng dụng lịch thật và nắm vững cơ chế `ConditionExpression`. |
| Giao diện khung `frontend/index.html`, sơ đồ `architecture-v1.drawio` & `iac/template.yaml` (Tuần 1) | Gemini / Antigravity AI Assistant | Sinh khung HTML/CSS lưới lịch tuần và template CloudFormation khởi tạo S3, DynamoDB, SNS tuân thủ `LabRole`. | Kiểm tra dòng lệnh đảm bảo 0 `AWS::IAM::Role`, đủ 3 tag, chỉnh lại bố cục sơ đồ trên draw.io và trực tiếp deploy lên Learner Lab `us-east-1`. |
| 4 hàm Lambda Python 3.12 (`backend/*/lambda_function.py`), `iac/template-w2-api.yaml` và `tests/test_api_w2.py` (Tuần 2) | Gemini / Antigravity AI Assistant | Hỗ trợ viết khung xử lý API cho 4 hàm Lambda, template HTTP API Gateway và bộ kiểm thử tự động `409 Conflict`. | Đọc hiểu từng dòng, tách commit riêng từng hàm, deploy thật trên cả 2 tài khoản Lab, chạy đạt 8/8 test (race 5 luồng `[201, 409, 409, 409, 409]`) và đối chiếu `.ics` khớp RFC 5545. |
| IaC hợp nhất `iac/full-stack.yaml`, script 1 lệnh (`deploy_all`/`cleanup_all`), Strict CORS, SSM, CloudWatch & `tests/test_e2e_w3.py` (Tuần 3) | Gemini / Antigravity AI Assistant | Hỗ trợ gộp hạ tầng W1+W2+W3 vào 1 stack duy nhất, bổ sung SSM, 3 CloudWatch Alarms, Dashboard 5 widgets và bộ test E2E 11 bước. | Rà soát 0 `AWS::IAM::*`, throttling `10/10`, sửa lỗi 4 Log Groups mồ côi khi xóa stack cũ, sửa lỗi lệch ngày UTC+7 trên UI, dựng mới bằng 1 lệnh trên cả 2 tài khoản và đạt 11/11 E2E PASS. |
| Bộ kiểm thử tải `tests/test_load_w4.py`, script kiểm toán Cost/Cleanup (`collect_cost_w4.py`, `verify_cleanup_w4.py`), sơ đồ `architecture-final` & khung Báo cáo cuối kỳ (Tuần 4) | Gemini / Antigravity AI Assistant | Hỗ trợ viết script kiểm thử tải đa kịch bản (`max_workers ≤ 8`) tự xuất raw `.log`/`.json`, script xác minh 0 tài nguyên tồn đọng và chuẩn hóa bố cục trình bày báo cáo. | Trực tiếp chạy kiểm thử tải và thu thập log thật trên cả 2 tài khoản Learner Lab, đo và phân tích độ trễ Cold/Warm & `p50`/`p95`, chụp Cost Explorer, dọn sạch hạ tầng về 0 và biên tập toàn bộ nội dung khớp 100% thực tế triển khai. |

> **Cam kết xác thực (Declaration):**  
> *"We declare that this project is our own work, carried out in our AWS Learner Lab account, and that all AI assistance and external sources are acknowledged above."*

---

## Chương 9. Tài liệu tham khảo (References)

1. Amazon Web Services, *Amazon DynamoDB Developer Guide – Condition Expressions & Conditional Writes*, https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html (truy cập tháng 12/2026).
2. Amazon Web Services, *Amazon API Gateway Developer Guide – Working with HTTP APIs, CORS, and Throttling*, https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api.html (truy cập tháng 12/2026).
3. Amazon Web Services, *AWS Lambda Developer Guide – Building Lambda Functions with Python 3.12 & Concurrency Scaling*, https://docs.aws.amazon.com/lambda/latest/dg/lambda-python.html (truy cập tháng 12/2026).
4. Amazon Web Services, *Amazon EventBridge Scheduler User Guide – One-Time Schedules (`at` expressions) and `ActionAfterCompletion`*, https://docs.aws.amazon.com/scheduler/latest/UserGuide/schedule-types.html (truy cập tháng 12/2026).
5. Amazon Web Services, *Amazon CloudWatch User Guide – Using Amazon CloudWatch Alarms and Dashboards*, https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html (truy cập tháng 12/2026).
6. Amazon Web Services, *AWS CloudFormation User Guide – Template Reference*, https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/template-reference.html (truy cập tháng 12/2026).
7. B. Desruisseaux (Ed.), *Internet Calendaring and Scheduling Core Object Specification (iCalendar)*, IETF RFC 5545, September 2009, https://datatracker.ietf.org/doc/html/rfc5545.
8. AWS Academy, *AWS Academy Learner Lab – Student Guide & Service Restrictions*, 2026.

---

## Phụ lục A. Tổng hợp Nhật ký Công việc 4 Tuần (Appendix A — Weekly Worklogs)

- Chi tiết đầy đủ từng tuần được lưu trữ tại:
  - **SV1 (`24110342` – Trưởng nhóm, tổng `34.0 giờ`):** `docs/worklog-w1-24110342.md` (`8.5h`), `docs/worklog-w2-24110342.md` (`8.5h`), `docs/worklog-w3-24110342.md` (`8.5h`), `docs/worklog-w4-24110342.md` (`8.5h`).
  - **SV2 (`24110240` – Thành viên, tổng `34.0 giờ`):** `docs/worklog-w1-24110240.md` (`8.5h`), `docs/worklog-w2-24110240.md` (`8.5h`), `docs/worklog-w3-24110240.md` (`8.5h`), `docs/worklog-w4-24110240.md` (`8.5h`).
