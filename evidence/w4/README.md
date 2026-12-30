# Bằng chứng thực tế Tuần 4 (`evidence/w4/`) — Raw Terminal Logs & Screenshots

Thực hiện nghiêm túc góp ý của GVHD ở Tuần 3 (*"tuần 4 load test em lưu cả log terminal nguyên vẹn vào repo, không chỉ ảnh"*) và quy chuẩn Section 4 của Student Guide, thư mục `evidence/w4/` lưu trữ đồng thời **file log terminal nguyên bản (`.log` / `.json`)** và **ảnh chụp nguyên màn hình (`.png`)** từ cả 2 tài khoản AWS Learner Lab.

## 1. Raw Terminal Logs & Metrics JSON (Commit trực tiếp vào Git)

| Tên file | Tài khoản AWS | Nguồn sinh tự động | Nội dung xác thực |
| :--- | :---: | :--- | :--- |
| `load-test-084169508748.log` | `0841-6950-8748` (`24110240`) | `python tests/test_load_w4.py` | Log terminal nguyên vẹn 4 kịch bản (Cold/Warm baseline, 3 vòng 8-way race `[201, 409×7]`, 32 mixed load, edge cases) + bảng latency `min/p50/avg/p95/max` |
| `load-test-084169508748.json` | `0841-6950-8748` (`24110240`) | `python tests/test_load_w4.py` | Dữ liệu đo JSON có cấu trúc khớp 100% với file `.log` |
| `cost-audit-084169508748.log` | `0841-6950-8748` (`24110240`) | `python scripts/collect_cost_w4.py` | Danh sách ARN tài nguyên đã gắn tag `Project=AppointmentScheduling` & kết quả truy vấn Cost Explorer |
| `cleanup-verify-084169508748.log` | `0841-6950-8748` (`24110240`) | `python scripts/verify_cleanup_w4.py` | Bằng chứng CLI kiểm tra 8 nhóm dịch vụ còn `0` tài nguyên sau khi chạy `cleanup_all.ps1` |
| `load-test-654654257336.log` | `6546-5425-7336` (`24110342`) | `python3 tests/test_load_w4.py` | Log terminal nguyên vẹn chạy trên AWS CloudShell của tài khoản Trưởng nhóm |
| `load-test-654654257336.json` | `6546-5425-7336` (`24110342`) | `python3 tests/test_load_w4.py` | Dữ liệu JSON thống kê độ trễ & thông lượng trên Account `6546-5425-7336` |
| `cost-audit-654654257336.log` | `6546-5425-7336` (`24110342`) | `python3 scripts/collect_cost_w4.py` | Log kiểm toán tag & Cost Explorer trên Account `6546-5425-7336` |
| `cleanup-verify-654654257336.log` | `6546-5425-7336` (`24110342`) | `python3 scripts/verify_cleanup_w4.py` | Bằng chứng CLI xác nhận `0` tài nguyên tồn đọng sau khi chạy `cleanup_all.sh` |

## 2. Ảnh chụp nguyên màn hình (Hiển thị rõ Account ID, Region `us-east-1`, ngày/giờ hệ thống)

| STT | Tên file | Tài khoản AWS | Người chụp | Nội dung chứng minh |
| :-: | :--- | :---: | :---: | :--- |
| 1 | `load-test-24110240.png` | `0841-6950-8748` | `24110240` | Terminal chạy `tests/test_load_w4.py` đạt 100% PASS kèm bảng tổng hợp latency `min/p50/avg/p95/max` |
| 2 | `cost-by-service-24110240.png` | `0841-6950-8748` | `24110240` | AWS Cost Explorer (Group by Service) + thanh Budget AWS Academy Learner Lab (`Used $X of $50`) |
| 3 | `cost-by-tag-24110240.png` | `0841-6950-8748` | `24110240` | AWS Cost Explorer (Group by Tag `Project`) hoặc Resource Groups / Tag Editor xác nhận đủ tag `Project` & `Owner` |
| 4 | `cleanup-cfn-24110240.png` | `0841-6950-8748` | `24110240` | CloudFormation Console (Filter: `Deleted`) thấy `appointment-full-stack` `DELETE_COMPLETE` + terminal `verify_cleanup_w4.py` PASS |
| 5 | `load-test-24110342.png` | `6546-5425-7336` | `24110342` | AWS CloudShell chạy `tests/test_load_w4.py` đạt 100% PASS trên Account `6546-5425-7336` |
| 6 | `cw-dashboard-load-24110342.png` | `6546-5425-7336` | `24110342` | CloudWatch Dashboard `AppointmentScheduling-Ops` hiển thị đủ 5 widget sau đợt tải cao (`5xx = 0`, `Errors = 0`, `Throttles = 0`) |
| 7 | `cost-by-service-24110342.png` | `6546-5425-7336` | `24110342` | AWS Cost Explorer / Billing & Learner Lab Budget trên Account `6546-5425-7336` |
| 8 | `cleanup-cfn-24110342.png` | `6546-5425-7336` | `24110342` | CloudFormation `DELETE_COMPLETE` + xác nhận dọn sạch tài nguyên trước khi End Lab trên Account `6546-5425-7336` |
