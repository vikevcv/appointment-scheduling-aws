# Danh sách Dịch vụ AWS, Lý do Lựa chọn & Ràng buộc Learner Lab

## 1. Bảng lựa chọn 6 dịch vụ AWS cốt lõi

| STT | Dịch vụ AWS | Vai trò trong hệ thống | Lý do lựa chọn (kỹ thuật & chi phí) | Lưu ý ràng buộc Learner Lab |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **Amazon S3** | Lưu trữ và phát hành giao diện **Weekly Calendar UI** (Static Website Hosting) và lưu trữ file `.ics` tĩnh nếu cần. | Không cần máy chủ web (EC2), chi phí lưu trữ/băng thông gần như $0 trong quy mô môn học, độ bền dữ liệu 99.999999999%. | Triển khai tại `us-east-1`, gắn tag `Project`/`Owner`, chỉ mở quyền đọc công khai cho object frontend (không để lộ dữ liệu riêng tư). |
| 2 | **Amazon API Gateway** | Cung cấp REST/HTTP API cho frontend (`POST /bookings`, `GET /bookings`, `DELETE /bookings/{id}`, `GET /calendar.ics`). | Tự động hỗ trợ HTTPS, cấu hình CORS, throttling chống quá tải và tích hợp trực tiếp với Lambda mà không cần quản trị reverse proxy. | Không cần domain riêng (Route 53 không đăng ký domain trên Learner Lab); dùng endpoint mặc định của API Gateway. |
| 3 | **AWS Lambda** | Xử lý toàn bộ nghiệp vụ backend: kiểm tra dữ liệu đầu vào, ghi có điều kiện vào DynamoDB, hủy lịch, sinh chuỗi iCalendar `.ics`, tạo/xóa lịch nhắc. | Tính phí theo số lần gọi & thời gian chạy (pay-per-request), không tốn chi phí nhàn rỗi khi không có người dùng. | **Giới hạn ≤ 10 concurrent executions** trên Learner Lab; dùng **`LabRole`** làm Execution Role (không tạo IAM Role mới). |
| 4 | **Amazon DynamoDB** | Lưu trữ thông tin lịch hẹn (`Appointments`) và đảm bảo **không trùng khung giờ** cho cùng một phòng/tài nguyên. | Hỗ trợ **Conditional Write (`ConditionExpression: attribute_not_exists(PK)`)** ở mức atomic, xử lý triệt để race condition khi 2 người đặt cùng 1 slot đồng thời; chế độ **On-Demand** không tốn phí cố định. | Dùng On-Demand capacity, bật mã hóa mặc định (SSE), gắn đầy đủ tag `Project`/`Owner`. |
| 5 | **Amazon EventBridge Scheduler** | Hẹn giờ one-time tự động trước thời điểm cuộc hẹn (ví dụ trước 15 phút) để kích hoạt gửi thông báo nhắc lịch; xóa schedule khi người dùng hủy lịch. | Hỗ trợ lập lịch chính xác theo thời điểm cụ thể (`at(yyyy-mm-ddThh:mm:ss)`) với tự động xóa sau khi chạy (`ActionAfterCompletion: DELETE`), gọn hơn việc chạy cron quét DB liên tục. | Dùng **`LabRole`** cho target execution role khi gửi sang SNS; đặt tên schedule theo `bookingId` để dễ xóa khi hủy lịch. |
| 6 | **Amazon SNS** | Gửi thông báo Email cho người đặt khi xác nhận đặt lịch, hủy lịch và khi đến giờ nhắc hẹn từ EventBridge Scheduler. | Thiết lập nhanh, chi phí gần như $0 (gói Email miễn phí 1.000 thông báo đầu), tách rời (decouple) phần gửi thông báo khỏi logic đặt lịch. | Sử dụng Email Subscription (không phụ thuộc sandbox SMS); xác nhận subscription trước khi test. |

## 2. Đánh giá theo 3 trụ cột kiến trúc

- **Tính sẵn sàng (Availability):** Toàn bộ 6 dịch vụ đều là managed/serverless đa vùng sẵn sàng (Multi-AZ) mặc định của AWS trong region `us-east-1`, không có điểm lỗi đơn lẻ (Single Point of Failure) như khi tự chạy 1 máy chủ EC2.
- **Bảo mật (Security):**
  - Tuân thủ tuyệt đối `LabRole`, không tạo IAM User/Role.
  - API Gateway chạy HTTPS mặc định; DynamoDB và S3 bật mã hóa phía máy chủ (SSE); không hard-code credentials trong code hay Git.
  - Kiểm soát CORS và đầu vào ở Lambda để tránh dữ liệu sai lệch.
- **Tối ưu chi phí (Cost Optimization):**
  - Toàn bộ kiến trúc Serverless tính phí theo lượng dùng thực tế (gần như **$0** ở quy mô kiểm thử môn học).
  - Không dùng EC2, RDS hay NAT Gateway nên tránh rủi ro cạn ngân sách Learner Lab khi quên tắt máy.
