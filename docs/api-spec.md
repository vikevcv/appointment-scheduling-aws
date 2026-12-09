# Đặc tả API Contract (`AppointmentSchedulingAPI`)

- **Base URL (dự kiến Tuần 2):** `https://<api-id>.execute-api.us-east-1.amazonaws.com/prod`
- **Định dạng dữ liệu:** JSON (`Content-Type: application/json`), riêng endpoint `.ics` trả về `text/calendar; charset=utf-8`.
- **CORS:** Cho phép origin từ S3 Static Website URL (hoặc cấu hình kiểm soát method `GET, POST, DELETE, OPTIONS`).

---

## 1. `POST /bookings` — Đặt lịch hẹn mới

### Request Body
```json
{
  "resourceId": "ROOM-A101",
  "resourceName": "Phòng họp A101",
  "date": "2026-12-15",
  "startTime": "09:00",
  "endTime": "10:00",
  "title": "Họp nhóm đồ án Cloud",
  "userName": "SV 24110240",
  "userEmail": "24110240@student.hcmute.edu.vn",
  "reminderMinutesBefore": 15
}
```

### Responses
- **`201 Created`** (đặt thành công, đã tạo EventBridge Schedule & gửi SNS xác nhận):
```json
{
  "message": "Đặt lịch thành công",
  "booking": {
    "bookingId": "bk-9f8e7d6c",
    "resourceId": "ROOM-A101",
    "date": "2026-12-15",
    "startTime": "09:00",
    "endTime": "10:00",
    "status": "CONFIRMED"
  }
}
```
- **`409 Conflict`** (khung giờ đã bị đặt — DynamoDB `ConditionalCheckFailedException`):
```json
{
  "error": "SLOT_CONFLICT",
  "message": "Khung giờ 09:00 ngày 2026-12-15 tại ROOM-A101 đã có người đặt."
}
```
- **`400 Bad Request`** (thiếu trường bắt buộc, email sai định dạng, hoặc `startTime >= endTime`).

---

## 2. `GET /bookings` — Xem danh sách lịch hẹn theo tuần

### Query Parameters
- `resourceId` *(bắt buộc)*: ví dụ `ROOM-A101`
- `weekStart` *(bắt buộc)*: ngày thứ Hai đầu tuần, định dạng `YYYY-MM-DD` (ví dụ `2026-12-14`)

### Response (`200 OK`)
```json
{
  "resourceId": "ROOM-A101",
  "weekStart": "2026-12-14",
  "weekEnd": "2026-12-20",
  "items": [
    {
      "bookingId": "bk-9f8e7d6c",
      "date": "2026-12-15",
      "startTime": "09:00",
      "endTime": "10:00",
      "title": "Họp nhóm đồ án Cloud",
      "userName": "SV 24110240",
      "userEmail": "24110240@student.hcmute.edu.vn"
    }
  ]
}
```

---

## 3. `DELETE /bookings/{bookingId}` — Hủy lịch hẹn

### Hành vi backend
1. Tìm lịch theo `bookingId-index`. Nếu không tồn tại → trả **`404 Not Found`**.
2. Xóa item trong DynamoDB (`DeleteItem`).
3. Xóa lịch nhắc tương ứng trên EventBridge Scheduler (`DeleteSchedule`, bỏ qua nếu đã chạy xong).
4. Gửi thông báo hủy lịch qua SNS.

### Responses
- **`200 OK`**: `{"message": "Đã hủy lịch hẹn", "bookingId": "bk-9f8e7d6c"}`
- **`404 Not Found`**: `{"error": "NOT_FOUND", "message": "Không tìm thấy lịch hẹn"}`

---

## 4. `GET /calendar.ics` — Xuất iCal Feed (RFC 5545)

### Query Parameters
- `resourceId` *(tùy chọn)* hoặc `email` *(tùy chọn)* — lọc sự kiện theo phòng hoặc theo người đặt.

### Response (`200 OK`)
- Header: `Content-Type: text/calendar; charset=utf-8`
- Header: `Content-Disposition: attachment; filename="appointments.ics"`
- Body: nội dung chuẩn `VCALENDAR` / `VEVENT` (xem mẫu tại `docs/sample.ics`).
