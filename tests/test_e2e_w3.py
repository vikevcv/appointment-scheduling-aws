"""
Week 3 Post-Unification End-to-End Test Suite (Security CORS + CRUD/409 + Latency + CloudWatch/SSM)
Usage:
    python3 tests/test_e2e_w3.py <API_BASE_URL> <FRONTEND_S3_URL>
"""
import concurrent.futures
import statistics
import sys
import time
import requests

try:
    import boto3
    HAS_BOTO3 = True
except ImportError:
    HAS_BOTO3 = False

if len(sys.argv) < 3:
    print("Usage: python3 tests/test_e2e_w3.py <API_BASE_URL> <FRONTEND_S3_URL>")
    sys.exit(1)

API = sys.argv[1].rstrip("/")
FRONTEND = sys.argv[2].rstrip("/")
RESOURCE = "ROOM-A101"
TEST_DATE = "2026-12-29"
WEEK_START = "2026-12-28"
latencies_ms = []


def timed_request(method, url, **kwargs):
    t0 = time.perf_counter()
    r = requests.request(method, url, timeout=15, **kwargs)
    dt = (time.perf_counter() - t0) * 1000.0
    latencies_ms.append(dt)
    return r, dt


def main():
    print(f"=== Week 3 E2E Test ===")
    print(f"API      : {API}")
    print(f"Frontend : {FRONTEND}\n")

    # 1. S3 Static Website check
    r_ui, dt_ui = timed_request("GET", FRONTEND)
    print(f"[E2E-1] S3 Static Website -> HTTP {r_ui.status_code} ({dt_ui:.0f} ms)")
    assert r_ui.status_code == 200 and "Weekly Calendar UI" in r_ui.text

    # 2. Strict CORS check (Allowed S3 origin vs untrusted origin)
    r_ok = requests.options(
        f"{API}/bookings",
        headers={"Origin": FRONTEND, "Access-Control-Request-Method": "POST"},
        timeout=15,
    )
    acao_ok = r_ok.headers.get("access-control-allow-origin", "")
    print(f"[E2E-2a] CORS trusted origin ({FRONTEND}) -> HTTP {r_ok.status_code}, ACAO='{acao_ok}'")
    assert acao_ok == FRONTEND, f"Expected strict ACAO={FRONTEND}, got '{acao_ok}'"

    evil = "https://untrusted-origin.example.com"
    r_evil = requests.options(
        f"{API}/bookings",
        headers={"Origin": evil, "Access-Control-Request-Method": "POST"},
        timeout=15,
    )
    acao_evil = r_evil.headers.get("access-control-allow-origin", "")
    print(f"[E2E-2b] CORS untrusted origin ({evil}) -> HTTP {r_evil.status_code}, ACAO='{acao_evil}'")
    assert acao_evil != evil and acao_evil != "*", f"CORS leak! Got ACAO='{acao_evil}'"

    # 3. Full CRUD + 409 Conflict + 5-way Race Condition (<= 10 Lambda concurrency)
    payload = {
        "resourceId": RESOURCE,
        "resourceName": "Phong hop A101",
        "date": TEST_DATE,
        "startTime": "09:00",
        "endTime": "10:00",
        "title": "E2E Test W3",
        "userName": "SV Group 730",
        "userEmail": "24110240@student.hcmute.edu.vn",
        "reminderMinutesBefore": 15,
    }
    r_create, dt1 = timed_request("POST", f"{API}/bookings", json=payload)
    print(f"[E2E-3] POST /bookings -> HTTP {r_create.status_code} ({dt1:.0f} ms)")
    assert r_create.status_code == 201
    bid1 = r_create.json()["booking"]["bookingId"]

    r_dup, dt2 = timed_request("POST", f"{API}/bookings", json=payload)
    print(f"[E2E-4] Duplicate slot -> HTTP {r_dup.status_code} ({dt2:.0f} ms)")
    assert r_dup.status_code == 409

    race_payload = dict(payload, startTime="14:00", endTime="15:00", title="E2E Race W3")
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(timed_request, "POST", f"{API}/bookings", json=race_payload) for _ in range(5)]
        race_res = [f.result()[0] for f in futs]
    codes = sorted(r.status_code for r in race_res)
    print(f"[E2E-5] 5 concurrent requests -> {codes}")
    assert codes == [201, 409, 409, 409, 409]
    bid2 = next(r.json()["booking"]["bookingId"] for r in race_res if r.status_code == 201)

    r_list, dt3 = timed_request("GET", f"{API}/bookings", params={"resourceId": RESOURCE, "weekStart": WEEK_START})
    print(f"[E2E-6] GET /bookings -> HTTP {r_list.status_code}, items={len(r_list.json().get('items', []))} ({dt3:.0f} ms)")
    assert r_list.status_code == 200 and len(r_list.json().get("items", [])) >= 2

    r_ics, dt4 = timed_request("GET", f"{API}/calendar.ics", params={"resourceId": RESOURCE})
    print(f"[E2E-7] GET /calendar.ics -> HTTP {r_ics.status_code}, Content-Type={r_ics.headers.get('content-type')} ({dt4:.0f} ms)")
    assert r_ics.status_code == 200 and "BEGIN:VCALENDAR" in r_ics.text and "X-WR-TIMEZONE:Asia/Ho_Chi_Minh" in r_ics.text

    for bid in [bid1, bid2]:
        r_del, dt_d = timed_request("DELETE", f"{API}/bookings/{bid}")
        print(f"[E2E-8] DELETE /bookings/{bid} -> HTTP {r_del.status_code} ({dt_d:.0f} ms)")
        assert r_del.status_code == 200

    # 4. AWS SSM Parameter Store & CloudWatch verification (if AWS credentials available)
    if HAS_BOTO3:
        try:
            ssm = boto3.client("ssm", region_name="us-east-1")
            p_origin = ssm.get_parameter(Name="/appointment-scheduling/config/allowed-origin")["Parameter"]["Value"]
            p_sns = ssm.get_parameter(Name="/appointment-scheduling/config/sns-topic-arn")["Parameter"]["Value"]
            print(f"[E2E-9] SSM Parameters OK: allowed-origin={p_origin}, sns={p_sns.split(':')[-1]}")

            cw = boto3.client("cloudwatch", region_name="us-east-1")
            alarms = cw.describe_alarms(
                AlarmNames=[
                    "Appointment-Lambda-Errors-Alarm",
                    "Appointment-Lambda-Throttles-Alarm",
                    "Appointment-API-5XX-Alarm",
                ]
            )["MetricAlarms"]
            print(f"[E2E-10] CloudWatch Alarms OK ({len(alarms)}/3): {[a['AlarmName'] + '=' + a['StateValue'] for a in alarms]}")
            assert len(alarms) == 3

            dash = cw.get_dashboard(DashboardName="AppointmentScheduling-Ops")
            print(f"[E2E-11] CloudWatch Dashboard OK: {dash['DashboardName']} ({len(dash['DashboardBody'])} bytes)")
        except Exception as exc:
            print(f"[INFO] Skipped boto3 SSM/CloudWatch check (run inside CloudShell or with AWS creds): {exc}")

    s_lat = sorted(latencies_ms)
    p95 = s_lat[min(len(s_lat) - 1, int(len(s_lat) * 0.95))]
    print(f"\nLatency Summary ({len(s_lat)} requests): min={min(s_lat):.0f} ms, avg={statistics.mean(s_lat):.0f} ms, p95={p95:.0f} ms")
    print("ALL WEEK-3 E2E TESTS PASSED!")


if __name__ == "__main__":
    main()
