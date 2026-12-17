"""
Week 2 Automated API & Conflict-Detection Test Suite
Usage:
    python tests/test_api_w2.py https://<api-id>.execute-api.us-east-1.amazonaws.com/prod
"""
import concurrent.futures
import sys
import requests

if len(sys.argv) < 2:
    print("Usage: python tests/test_api_w2.py <API_BASE_URL>")
    sys.exit(1)

BASE = sys.argv[1].rstrip("/")
RESOURCE = "ROOM-A101"
TEST_DATE = "2026-12-22"
WEEK_START = "2026-12-21"


def main():
    print(f"=== Testing AppointmentSchedulingAPI: {BASE} ===\n")

    # T1: Invalid input -> 400 Bad Request
    r_bad = requests.post(f"{BASE}/bookings", json={
        "resourceId": RESOURCE, "date": TEST_DATE, "startTime": "11:00", "endTime": "10:00",
        "title": "Invalid", "userName": "Test", "userEmail": "24110240@student.hcmute.edu.vn"
    }, timeout=15)
    print(f"[T1] Invalid time range -> HTTP {r_bad.status_code}: {r_bad.text}")
    assert r_bad.status_code == 400

    # T2: Create booking -> 201 Created
    payload = {
        "resourceId": RESOURCE,
        "resourceName": "Phong hop A101",
        "date": TEST_DATE,
        "startTime": "09:00",
        "endTime": "10:00",
        "title": "Hop nhom Cloud W2",
        "userName": "SV 24110240",
        "userEmail": "24110240@student.hcmute.edu.vn",
        "reminderMinutesBefore": 15,
    }
    r1 = requests.post(f"{BASE}/bookings", json=payload, timeout=15)
    print(f"[T2] Create booking -> HTTP {r1.status_code}: {r1.text}")
    assert r1.status_code == 201
    booking_id = r1.json()["booking"]["bookingId"]

    # T3: Duplicate slot -> 409 Conflict (DynamoDB ConditionalCheckFailedException)
    r_dup = requests.post(f"{BASE}/bookings", json=payload, timeout=15)
    print(f"[T3] Duplicate slot -> HTTP {r_dup.status_code}: {r_dup.text}")
    assert r_dup.status_code == 409 and r_dup.json().get("error") == "SLOT_CONFLICT"

    # T4: Concurrent race-condition test (5 parallel requests <= 10 Lambda concurrency limit)
    race_payload = dict(payload, startTime="14:00", endTime="15:00", title="Race Condition Test")
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(requests.post, f"{BASE}/bookings", json=race_payload, timeout=15) for _ in range(5)]
        results = [f.result() for f in futs]
    codes = sorted([r.status_code for r in results])
    print(f"[T4] 5 concurrent requests on same slot -> HTTP codes: {codes}")
    assert codes == [201, 409, 409, 409, 409], f"Expected [201, 409, 409, 409, 409], got {codes}"
    race_id = next(r.json()["booking"]["bookingId"] for r in results if r.status_code == 201)

    # T5: List weekly bookings -> 200 OK
    r_list = requests.get(f"{BASE}/bookings", params={"resourceId": RESOURCE, "weekStart": WEEK_START}, timeout=15)
    print(f"[T5] List bookings -> HTTP {r_list.status_code}, count={len(r_list.json().get('items', []))}")
    assert r_list.status_code == 200 and len(r_list.json().get("items", [])) >= 2

    # T6: Export iCal (.ics) RFC 5545 consistency check against docs/sample.ics
    r_ics = requests.get(f"{BASE}/calendar.ics", params={"email": "24110240@student.hcmute.edu.vn"}, timeout=15)
    print(f"[T6] Export iCal -> HTTP {r_ics.status_code}, Content-Type={r_ics.headers.get('content-type')}")
    assert r_ics.status_code == 200 and "text/calendar" in r_ics.headers.get("content-type", "")
    for token in ["BEGIN:VCALENDAR", "VERSION:2.0", "X-WR-TIMEZONE:Asia/Ho_Chi_Minh", "BEGIN:VEVENT", "DTSTART;TZID=Asia/Ho_Chi_Minh:", "END:VCALENDAR"]:
        assert token in r_ics.text, f"Missing RFC 5545 token: {token}"
    print("     Sample .ics output:\n" + "\n".join("     " + l for l in r_ics.text.splitlines()[:16]))

    # T7: Cancel bookings -> 200 OK, repeat -> 404 Not Found
    for bid in [booking_id, race_id]:
        r_del = requests.delete(f"{BASE}/bookings/{bid}", timeout=15)
        print(f"[T7] Cancel {bid} -> HTTP {r_del.status_code}: {r_del.text}")
        assert r_del.status_code == 200

    r_404 = requests.delete(f"{BASE}/bookings/{booking_id}", timeout=15)
    print(f"[T8] Repeat cancel {booking_id} -> HTTP {r_404.status_code}: {r_404.text}")
    assert r_404.status_code == 404

    print("\nALL 8 WEEK-2 TESTS PASSED!")


if __name__ == "__main__":
    main()
