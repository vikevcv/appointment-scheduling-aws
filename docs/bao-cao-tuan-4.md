# Báo cáo Tuần 4 (Tổng kết Đồ án) — Đề tài #730: Appointment Scheduling with Conflict Detection and iCal Export

- **Trường:** Trường Đại học Công nghệ Kỹ thuật TP.HCM (HCMUTE) — Khoa CNTT
- **Môn học:** Điện toán đám mây (Cloud Computing – Đợt 2, HK1 2026–2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:**
  - **SV1 (Trưởng nhóm):** `24110342` — GitHub & git author: `@NguyenThoaizippro` *(Tuần 1–2 author cũ: `NguyenThoai`)* — AWS Account: `6546-5425-7336`
  - **SV2 (Thành viên):** `24110240` — GitHub: `@vikevcv` (git author: `ViKev`) — AWS Account: `0841-6950-8748`
- **Repository Git:** https://github.com/vikevcv/appointment-scheduling-aws
- **Video Demo LIVE (≤ 10 phút, cả 2 thành viên trình bày):** `https://drive.google.com/file/d/1bxPqdPkTRt2PNW773F3X4kb4ndcbfmct/view?usp=drivesdk`
- **Thời gian thực hiện:** Tuần 4 (`26/12/2026 – 01/01/2027`) · **Tổng giờ 4 tuần:** `34.0h` (`24110342`) + `34.0h` (`24110240`) = **`68.0h`** (vượt chuẩn ≥ 64h/nhóm).

---

## 1. Tiếp thu & Thực hiện trọn vẹn 4 yêu cầu từ Nhận xét GVHD Tuần 3

| # | Nhận xét / Yêu cầu của GVHD ở Tuần 3 | Hành động khắc phục & triển khai trong Tuần 4 | Trạng thái |
| :-: | :--- | :--- | :-: |
| **1** | Trải đều nhịp độ commit trong tuần (tránh dồn 4 commit trong vài giờ của 1 ngày) | Chia nhịp làm việc & commit rải đều qua 2 đợt độc lập `28/12/2026` (nhánh `feat/w4-24110240`) và `30/12/2026` (Merge PR #1, nhánh `feat/w4-24110342` → PR #3) theo đúng tiến độ xây script → chạy test/cost → cập nhật sơ đồ/demo → tổng hợp báo cáo | ✅ Hoàn thành |
| **2** | Lưu cả **log terminal nguyên vẹn vào repo**, không chỉ nộp ảnh chụp màn hình | Thiết kế `TeeLogger` trong `tests/test_load_w4.py`, `scripts/collect_cost_w4.py` và `scripts/verify_cleanup_w4.py` tự động ghi nguyên vẹn raw log `.log` + `.json` vào `evidence/w4/` và mở `!evidence/**/*.log` trong `.gitignore` để commit thẳng lên Git | ✅ Hoàn thành |
| **3** | Thực hiện **PR merge** trước khi nộp cuối | Chia tuần tự 2 nhánh tính năng riêng (`feat/w4-24110240` làm trước, sau đó `feat/w4-24110342`), tạo **Pull Request #1 & #2** và **Merge vào `main`** trước khi đóng gói nộp | ✅ Hoàn thành |
| **4** | Hoàn thành Stress/Load Test, Cost Explorer, Cleanup, Báo cáo cuối kỳ & Video Demo | Hoàn thành đủ 4 kịch bản Load/Contention/Edge Test (≤ 8 luồng ≤ 10 Lambda concurrency), Cost Report + 5 tối ưu chi phí, 1-command Cleanup về `0` tài nguyên trên cả 2 Lab, Báo cáo cuối kỳ 9 chương (15–30 trang), Sơ đồ `architecture-final.png` và Video Demo LIVE ≤ 10 phút | ✅ Hoàn thành |

---

## 2. Kết quả Kiểm thử Tải, Xung đột Cao & Xử lý Biên (`tests/test_load_w4.py`)

Bộ kiểm thử Tuần 4 tuân thủ nghiêm giới hạn **Lambda ≤ 10 concurrent executions** của AWS Learner Lab (`max_workers ≤ 8`), thực thi **79+ HTTP requests** qua 4 kịch bản và lưu nguyên vẹn log terminal tại `evidence/w4/load-test-654654257336.log` & `evidence/w4/load-test-084169508748.log`:

### 2.1. Kết quả 4 kịch bản kiểm thử
1. **Scenario 1 — Baseline Sequential & Cold-vs-Warm Latency (16 requests):**
   - Kiểm tra tuần tự S3 Static UI (`200 OK`), 5 lượt `POST /bookings` (`201 Created`), 3 lượt `GET /bookings`, 2 lượt `GET /calendar.ics` (RFC 5545 `Asia/Ho_Chi_Minh`) và 5 lượt `DELETE /bookings/{id}`.
   - Độ trễ ghi nhận trên Account `6546-5425-7336`: Lượt `POST` đầu tiên (Cold/Init): **`295.3 ms`** · Trung bình các lượt `POST` ấm (Warm): **`94.5 ms`**.
2. **Scenario 2 — High-Contention 8-Way Slot Conflict Stress Test (8 luồng đồng thời × 3 vòng = 24 requests):**
   - 8 luồng bắn đồng thời vào **cùng 1 khung giờ** của `ROOM-LOAD-A101` qua 3 vòng độc lập.
   - Kết quả cả 3/3 vòng đều đạt **`[201, 409, 409, 409, 409, 409, 409, 409]`** (`3` lượt thắng `201 Created`, `21` lượt bị từ chối sạch `409 SLOT_CONFLICT`, **`0` đặt trùng**, **`0` lỗi `5xx`**), chứng minh tính nguyên tử tuyệt đối của `ConditionExpression: attribute_not_exists(PK) AND attribute_not_exists(SK)`.
3. **Scenario 3 — Sustained Multi-Slot Mixed Workload (`concurrency = 6`, 32 requests liên tiếp):**
   - Gồm 10 `POST` khác slot + 8 `GET /bookings` + 4 `GET /calendar.ics` + 10 `DELETE` chạy song song.
   - Đạt **32/32 thành công**, thông lượng **`5.82 req/s`**, **`0` lỗi Throttling**, **`0` lỗi `5xx`**.
4. **Scenario 4 — Edge Cases, Strict CORS & CloudWatch Health (7 bước):**
   - JSON lỗi cú pháp → `400`; thiếu trường bắt buộc → `400`; `startTime (15:00) >= endTime (14:00)` → `400`; xóa `bookingId` không tồn tại → `404`; Strict CORS cho phép S3 Origin và chặn `https://malicious.example.org` (`ACAO=''`); cả 3 CloudWatch Alarms giữ trạng thái `OK`.

### 2.2. Bảng tổng hợp độ trễ đo thực tế (Account `6546-5425-7336` — đối chiếu `load-test-654654257336.log`)

| Endpoint / Operation | Số mẫu | Min (ms) | p50 (ms) | Avg (ms) | p95 (ms) | Max (ms) |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| `POST /bookings` *(gồm create + 8-way race)* | `39` | `68.4` | `113.9` | `154.4` | `347.7` | `368.8` |
| `GET /bookings` | `11` | `44.8` | `145.3` | `247.4` | `794.5` | `794.5` |
| `GET /calendar.ics` | `6` | `47.9` | `60.4` | `58.6` | `62.7` | `62.7` |
| `DELETE /bookings/{id}` | `18` | `82.7` | `106.1` | `406.3` | `1140.8` | `1153.7` |
| **Tổng hợp toàn bộ (Overall)** | **`75`** | **`40.7`** | **`109.1`** | **`219.3`** | **`1106.3`** | **`1153.7`** |

- **Phân tích kỹ thuật:** Các request `409 Conflict` có độ trễ thấp hơn hẳn request `201 Created` vì khi `DynamoDB.put_item` ném `ConditionalCheckFailedException`, hàm `create_booking` dừng ngay và trả `409` mà không cần gọi tiếp 2 API mạng sang `EventBridge Scheduler` (`create_schedule`) và `Amazon SNS` (`publish`). Tương tự, `GET /bookings` và `GET /calendar.ics` chỉ đọc từ DynamoDB nên duy trì `p50` ổn định. Trên CloudWatch Dashboard (`cw-dashboard-load-24110342.png`), `5xx = 0`, `Lambda Errors = 0`, `Throttles = 0`.

---

## 3. Báo cáo Chi phí (Cost Explorer) & Bằng chứng Dọn dẹp 0 Tài nguyên (`docs/cost-report.md`)

- **Chi phí thực tế ghi nhận:** Cả 2 tài khoản Learner Lab (`0841-6950-8748`: `$0.93 / $50` và `6546-5425-7336`: `$0.90 / $50`) phát sinh tổng chi phí **`< $1.00`** cho toàn bộ 4 tuần đồ án (trong đó 6 dịch vụ Serverless cốt lõi `< $0.0004`, phần còn lại `~$0.86–$0.93` do CloudWatch Dashboard prorated), không bao giờ gây rủi ro ngân sách `$50`.
- **5 tối ưu chi phí đã áp dụng:** (1) HTTP API v2 rẻ hơn ~71% REST API v1; (2) DynamoDB `PAY_PER_REQUEST` ($0 khi rảnh); (3) EventBridge Scheduler `ActionAfterCompletion: DELETE`; (4) CloudWatch Logs `RetentionInDays: 14` + API Throttling `10/10`; (5) SSM Parameter Store Standard Tier ($0.00).
- **Dọn dẹp nâng cấp (`cleanup_all` + `verify_cleanup_w4.py`):** Sau khi quay xong Video Demo, cả 2 tài khoản đã chạy `cleanup_all` xóa sạch S3 buckets, runtime schedules `reminder-*`, stack `appointment-full-stack` và 4 CloudWatch Log Groups. Raw log kiểm chứng `evidence/w4/cleanup-verify-084169508748.log` và `cleanup-verify-654654257336.log` xác nhận **8/8 nhóm dịch vụ còn `0` tài nguyên (`$0.00/giờ`)**.

---

## 4. Bộ Hồ sơ Cuối kỳ Hoàn chỉnh (8/8 Hạng mục theo Section 4 Student Guide)

1. **Final Report (15–30 trang, 9 chương chuẩn):** `docs/final-report.md` & bản `Final_Report_P730_24110342_24110240.docx` / `.pdf`.
2. **Final Architecture Diagram (AWS Icons, khớp 100% `iac/full-stack.yaml`):** `docs/architecture-final.png` (nguồn `docs/architecture-final.drawio`).
3. **Source Code, Unified IaC & 1-Command Scripts:** https://github.com/vikevcv/appointment-scheduling-aws (`README.md` đầy đủ bước deploy, test, cleanup).
4. **Evidence Folder (`evidence/w1..w4/`):** Đầy đủ ảnh nguyên màn hình (Account ID, Region `us-east-1`, ngày/giờ) + **raw terminal `.log`/`.json` files** ở `evidence/w4/`.
5. **Demo Video (≤ 10 phút, LIVE trên AWS, cả 2 SV trình bày):** `https://drive.google.com/file/d/1bxPqdPkTRt2PNW773F3X4kb4ndcbfmct/view?usp=drivesdk`.
6. **Weekly Worklogs (4 tuần, chuẩn 6 cột Appendix A):** `docs/worklog-w{1..4}-24110342.md` (`34.0h`) & `docs/worklog-w{1..4}-24110240.md` (`34.0h`).
7. **AI Usage Declaration & Team Contribution (Appendix B):** `docs/ai-declaration.md`.
8. **Cost & Cleanup Report:** `docs/cost-report.md` + ảnh Cost Explorer & log `cleanup-verify-*.log`.

### Lịch sử Pull Requests & Commits Tuần 4 (Trải đều trong tuần & Merge qua PR)
- **PR #1 (`24110240` `@vikevcv` → reviewed & merged bởi `24110342`):** `https://github.com/vikevcv/appointment-scheduling-aws/pull/1` (commits: `55a3d30`, `5261e37`).
- **PR #3 (`24110342` `@NguyenThoaizippro` → reviewed & merged bởi `24110240`):** `https://github.com/vikevcv/appointment-scheduling-aws/pull/3` (commits: `d788480`, Commit 4 trên nhánh `feat/w4-24110342` -> PR #3).
