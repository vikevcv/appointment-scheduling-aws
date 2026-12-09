# Thiết kế Bảng DynamoDB (`Appointments`) & Cơ chế Chống Trùng Lịch

## 1. Cấu trúc bảng chính

- **Tên bảng:** `Appointments`
- **Billing Mode:** `PAY_PER_REQUEST` (On-Demand — không tốn chi phí cố định, phù hợp Learner Lab)
- **Mã hóa:** Server-Side Encryption (AWS owned key, mặc định của DynamoDB)
- **Tags:** `Project=AppointmentScheduling`, `Owner=24110342-24110240`, `Environment=dev`

### Khóa chính (Composite Primary Key)

| Thuộc tính | Kiểu | Định dạng mẫu | Ý nghĩa |
| :--- | :-: | :--- | :--- |
| `PK` (Partition Key) | `S` (String) | `RESOURCE#ROOM-A101` | Mã tài nguyên/phòng họp hoặc giảng viên tư vấn. |
| `SK` (Sort Key) | `S` (String) | `SLOT#2026-12-15#09:00` | Khung giờ cố định (mỗi slot 60 phút, chuẩn ISO `YYYY-MM-DD#HH:MM`, múi giờ `Asia/Ho_Chi_Minh`). |

> **Vì sao thiết kế `PK + SK` theo khung giờ?**
> Khi gộp `resourceId` làm `PK` và `date + startTime` làm `SK`, mỗi khung giờ của một tài nguyên ứng với **đúng 1 item duy nhất** trong bảng. Nhờ đó, chỉ cần một lệnh `PutItem` kèm `ConditionExpression: "attribute_not_exists(PK) AND attribute_not_exists(SK)"` là có thể chặn trùng lịch **atomic** ở tầng cơ sở dữ liệu ngay cả khi nhiều yêu cầu gửi tới trong cùng 1 mili-giây.

---

## 2. Các thuộc tính (Attributes) của 1 bản ghi lịch hẹn

| Thuộc tính | Kiểu | Bắt buộc | Ví dụ |
| :--- | :-: | :-: | :--- |
| `PK` | `S` | Có | `RESOURCE#ROOM-A101` |
| `SK` | `S` | Có | `SLOT#2026-12-15#09:00` |
| `bookingId` | `S` | Có | `bk-9f8e7d6c` (UUID rút gọn) |
| `resourceId` | `S` | Có | `ROOM-A101` |
| `resourceName` | `S` | Có | `Phòng họp A101` |
| `date` | `S` | Có | `2026-12-15` |
| `startTime` | `S` | Có | `09:00` |
| `endTime` | `S` | Có | `10:00` |
| `title` | `S` | Có | `Họp nhóm đồ án Cloud` |
| `userName` | `S` | Có | `Nguyen Van A` |
| `userEmail` | `S` | Có | `24110240@student.hcmute.edu.vn` |
| `scheduleName` | `S` | Có | `reminder-bk-9f8e7d6c` (tên schedule trên EventBridge Scheduler) |
| `status` | `S` | Có | `CONFIRMED` |
| `createdAt` | `S` | Có | `2026-12-10T08:15:30+07:00` |

---

## 3. Global Secondary Indexes (GSI)

| Tên GSI | Partition Key | Sort Key | Projection | Mục đích truy vấn |
| :--- | :--- | :--- | :--- | :--- |
| `bookingId-index` | `bookingId` (`S`) | *(không)* | `ALL` | Tra cứu nhanh `PK`, `SK` và `scheduleName` từ `bookingId` khi người dùng gọi `DELETE /bookings/{id}`. |
| `userEmail-index` | `userEmail` (`S`) | `SK` (`S`) | `ALL` | Lấy toàn bộ lịch hẹn của một người dùng để xuất file `.ics` cá nhân (`GET /calendar.ics?email=...`). |

---

## 4. Mẫu Conditional Write chống trùng lịch (AWS SDK / boto3)

```python
try:
    table.put_item(
        Item=booking_item,
        ConditionExpression="attribute_not_exists(PK) AND attribute_not_exists(SK)"
    )
except ClientError as e:
    if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
        # Trả về HTTP 409 Conflict cho API Gateway
        return {"statusCode": 409, "body": json.dumps({"error": "Khung giờ này đã có người đặt."})}
    raise
```

## 5. Các mẫu truy vấn chính (Access Patterns)

1. **Đặt lịch mới (chống trùng):** `PutItem` với `PK`, `SK` và `ConditionExpression`.
2. **Xem lịch 1 phòng theo tuần:** `Query` trên bảng chính với `PK = RESOURCE#<id>` và `SK BETWEEN SLOT#<monday>#00:00 AND SLOT#<sunday>#23:59`.
3. **Hủy lịch theo `bookingId`:** `Query` trên `bookingId-index` lấy `(PK, SK, scheduleName)` → `DeleteItem` trên bảng chính → xóa schedule tương ứng trên EventBridge Scheduler.
4. **Xuất `.ics` feed:** `Query` theo `userEmail-index` (hoặc `Query` theo `resourceId` trong tuần) → chuyển từng item thành block `BEGIN:VEVENT ... END:VEVENT`.
