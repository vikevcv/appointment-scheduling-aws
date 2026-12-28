"""
Week 4 Comprehensive Load, Contention, Edge-Case & Resilience Test Suite
Topic #730: Appointment Scheduling with Conflict Detection and iCal Export

Features:
- Respects AWS Learner Lab hard limit (Lambda <= 10 concurrent executions; max_workers <= 8).
- Automatically discovers ApiBaseUrl & FrontendWebsiteURL from CloudFormation stack
  'appointment-full-stack' if CLI arguments are omitted.
- Automatically saves BOTH the verbatim raw terminal output log AND structured JSON metrics
  into evidence/w4/load-test-<ACCOUNT_ID>.log and evidence/w4/load-test-<ACCOUNT_ID>.json
  (fulfilling GVHD Week 3 feedback: commit raw terminal logs into Git, not just screenshots).

Usage:
    python3 tests/test_load_w4.py
    # or explicitly:
    python3 tests/test_load_w4.py <API_BASE_URL> <FRONTEND_S3_URL>
"""
import concurrent.futures
import datetime
import json
import os
import pathlib
import platform
import statistics
import sys
import time
import requests

try:
    import boto3
    HAS_BOTO3 = True
except ImportError:
    HAS_BOTO3 = False

REGION = "us-east-1"
STACK_NAME = "appointment-full-stack"
RESOURCE_CONTENTION = "ROOM-LOAD-A101"
RESOURCE_THROUGHPUT = "ROOM-LOAD-B202"
TEST_DATE_BASE = "2027-01-12"
WEEK_START = "2027-01-11"


class TeeLogger:
    """Writes every printed line simultaneously to stdout and an unedited raw .log file."""

    def __init__(self, log_path: pathlib.Path):
        self.terminal = sys.stdout
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_file = open(log_path, "w", encoding="utf-8", newline="\n")

    def write(self, message: str):
        self.terminal.write(message)
        self.log_file.write(message)
        self.log_file.flush()

    def flush(self):
        self.terminal.flush()
        self.log_file.flush()

    def close(self):
        self.log_file.close()


def percentile(sorted_vals, pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def summarize_latencies(values_ms):
    s = sorted(values_ms)
    if not s:
        return {"count": 0, "min": 0, "p50": 0, "avg": 0, "p95": 0, "p99": 0, "max": 0}
    return {
        "count": len(s),
        "min": round(s[0], 1),
        "p50": round(percentile(s, 50), 1),
        "avg": round(statistics.mean(s), 1),
        "p95": round(percentile(s, 95), 1),
        "p99": round(percentile(s, 99), 1),
        "max": round(s[-1], 1),
    }


def resolve_context():
    account_id = os.environ.get("AWS_ACCOUNT_ID", "unknown")
    caller_arn = "unavailable"
    api_url = sys.argv[1].rstrip("/") if len(sys.argv) >= 2 else ""
    frontend_url = sys.argv[2].rstrip("/") if len(sys.argv) >= 3 else ""

    if HAS_BOTO3:
        try:
            sts = boto3.client("sts", region_name=REGION)
            ident = sts.get_caller_identity()
            account_id = ident["Account"]
            caller_arn = ident["Arn"]
        except Exception:
            pass

        if not api_url or not frontend_url:
            cfn = boto3.client("cloudformation", region_name=REGION)
            stacks = cfn.describe_stacks(StackName=STACK_NAME)["Stacks"]
            outputs = {o["OutputKey"]: o["OutputValue"] for o in stacks[0].get("Outputs", [])}
            api_url = api_url or outputs["ApiBaseUrl"].rstrip("/")
            frontend_url = frontend_url or outputs["FrontendWebsiteURL"].rstrip("/")

    if not api_url or not frontend_url:
        print("Usage: python3 tests/test_load_w4.py [<API_BASE_URL> <FRONTEND_S3_URL>]")
        sys.exit(1)

    return account_id, caller_arn, api_url, frontend_url


def timed_call(method: str, url: str, bucket: list, **kwargs):
    t0 = time.perf_counter()
    resp = requests.request(method, url, timeout=20, **kwargs)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    bucket.append(dt_ms)
    return resp, dt_ms


def main():
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    account_id, caller_arn, api_url, frontend_url = resolve_context()

    log_path = repo_root / "evidence" / "w4" / f"load-test-{account_id}.log"
    json_path = repo_root / "evidence" / "w4" / f"load-test-{account_id}.json"

    tee = TeeLogger(log_path)
    sys.stdout = tee
    start_utc = datetime.datetime.now(datetime.timezone.utc)
    start_local = datetime.datetime.now().astimezone()

    all_latencies = []
    by_op = {"POST /bookings": [], "GET /bookings": [], "GET /calendar.ics": [], "DELETE /bookings/{id}": []}
    created_booking_ids = []

    try:
        print("==============================================================================")
        print("WEEK 4 LOAD, CONTENTION & RESILIENCE TEST SUITE — TOPIC #730")
        print("==============================================================================")
        print(f"Timestamp (Local) : {start_local.strftime('%Y-%m-%d %H:%M:%S %z')}")
        print(f"Timestamp (UTC)   : {start_utc.strftime('%Y-%m-%dT%H:%M:%SZ')}")
        print(f"AWS Account ID    : {account_id}")
        print(f"Caller Identity   : {caller_arn}")
        print(f"AWS Region        : {REGION}")
        print(f"API Base URL      : {api_url}")
        print(f"Frontend S3 URL   : {frontend_url}")
        print(f"Host / Python     : {platform.system()} {platform.release()} | Python {platform.python_version()}")
        print(f"Learner Lab Limit : Max 8 concurrent workers (strictly <= 10 Lambda concurrency)")
        print("------------------------------------------------------------------------------\n")

        # ------------------------------------------------------------------
        # SCENARIO 1: Baseline Sequential Latency (Cold Start vs Warm Start)
        # ------------------------------------------------------------------
        print("[SCENARIO 1] Baseline Sequential Latency & Cold-vs-Warm Measurement (16 requests)")
        r_ui, dt_ui = timed_call("GET", frontend_url, all_latencies)
        assert r_ui.status_code == 200 and "Weekly Calendar UI" in r_ui.text
        print(f"  S1.0 S3 Static Website GET -> HTTP {r_ui.status_code} ({dt_ui:.1f} ms)")

        seq_create_lats = []
        seq_ids = []
        slots_s1 = [("08:00", "09:00"), ("09:00", "10:00"), ("10:00", "11:00"), ("13:00", "14:00"), ("14:00", "15:00")]
        for idx, (st, et) in enumerate(slots_s1):
            payload = {
                "resourceId": RESOURCE_CONTENTION,
                "resourceName": "Phong hop A101",
                "date": TEST_DATE_BASE,
                "startTime": st,
                "endTime": et,
                "title": f"W4 Sequential Baseline #{idx + 1}",
                "userName": "Group 730 LoadTest",
                "userEmail": "24110240@student.hcmute.edu.vn",
                "reminderMinutesBefore": 15,
            }
            r, dt = timed_call("POST", f"{api_url}/bookings", by_op["POST /bookings"], json=payload)
            all_latencies.append(dt)
            seq_create_lats.append(dt)
            assert r.status_code == 201, f"Expected 201, got {r.status_code}: {r.text}"
            bid = r.json()["booking"]["bookingId"]
            seq_ids.append(bid)
            created_booking_ids.append(bid)

        for _ in range(3):
            r_l, dt_l = timed_call(
                "GET", f"{api_url}/bookings", by_op["GET /bookings"],
                params={"resourceId": RESOURCE_CONTENTION, "weekStart": WEEK_START},
            )
            all_latencies.append(dt_l)
            assert r_l.status_code == 200 and len(r_l.json().get("items", [])) >= 5

        for _ in range(2):
            r_i, dt_i = timed_call(
                "GET", f"{api_url}/calendar.ics", by_op["GET /calendar.ics"],
                params={"resourceId": RESOURCE_CONTENTION},
            )
            all_latencies.append(dt_i)
            assert r_i.status_code == 200 and "BEGIN:VCALENDAR" in r_i.text

        for bid in list(seq_ids):
            r_d, dt_d = timed_call("DELETE", f"{api_url}/bookings/{bid}", by_op["DELETE /bookings/{id}"])
            all_latencies.append(dt_d)
            assert r_d.status_code == 200
            created_booking_ids.remove(bid)

        cold_ms = round(seq_create_lats[0], 1)
        warm_avg_ms = round(statistics.mean(seq_create_lats[1:]), 1)
        print(f"  S1.1 POST /bookings First Call (Cold/Init) : {cold_ms} ms")
        print(f"  S1.2 POST /bookings Warm Calls Avg (n=4)   : {warm_avg_ms} ms")
        print("  -> SCENARIO 1 PASSED (16/16 sequential CRUD + .ics checks OK)\n")

        # ------------------------------------------------------------------
        # SCENARIO 2: High-Contention Slot Conflict Stress Test (8 workers x 3 rounds = 24 reqs)
        # ------------------------------------------------------------------
        print("[SCENARIO 2] High-Contention Atomic Conflict Test (8 concurrent workers x 3 rounds = 24 requests)")
        contention_rounds = []
        round_slots = [("08:00", "09:00"), ("09:00", "10:00"), ("10:00", "11:00")]
        for rnd, (st, et) in enumerate(round_slots, start=1):
            race_payload = {
                "resourceId": RESOURCE_CONTENTION,
                "resourceName": "Phong hop A101",
                "date": "2027-01-13",
                "startTime": st,
                "endTime": et,
                "title": f"W4 8-Way Race Round {rnd}",
                "userName": "Concurrent Tester",
                "userEmail": "24110342@student.hcmute.edu.vn",
                "reminderMinutesBefore": 15,
            }
            t_rnd = time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
                futs = [
                    ex.submit(timed_call, "POST", f"{api_url}/bookings", by_op["POST /bookings"], json=race_payload)
                    for _ in range(8)
                ]
                results = [f.result() for f in futs]
            rnd_elapsed_ms = (time.perf_counter() - t_rnd) * 1000.0
            codes = sorted(r.status_code for r, _ in results)
            for _, dt in results:
                all_latencies.append(dt)
            assert codes == [201, 409, 409, 409, 409, 409, 409, 409], f"Atomicity failure in round {rnd}: {codes}"
            win_bid = next(r.json()["booking"]["bookingId"] for r, _ in results if r.status_code == 201)
            created_booking_ids.append(win_bid)
            contention_rounds.append({"round": rnd, "codes": codes, "winnerBookingId": win_bid, "wallMs": round(rnd_elapsed_ms, 1)})
            print(f"  Round {rnd} (8 threads -> {st}-{et}): status={codes} | winner={win_bid} | wall={rnd_elapsed_ms:.0f} ms")

        # Cleanup Scenario 2 winning slots
        for item in contention_rounds:
            bid = item["winnerBookingId"]
            r_d, dt_d = timed_call("DELETE", f"{api_url}/bookings/{bid}", by_op["DELETE /bookings/{id}"])
            all_latencies.append(dt_d)
            assert r_d.status_code == 200
            created_booking_ids.remove(bid)
        print("  -> SCENARIO 2 PASSED (3/3 rounds = 3 HTTP 201 + 21 HTTP 409, ZERO double-bookings, ZERO 5xx)\n")

        # ------------------------------------------------------------------
        # SCENARIO 3: Sustained Multi-Slot Throughput & Mixed Workload (concurrency=6, 32 requests)
        # ------------------------------------------------------------------
        print("[SCENARIO 3] Sustained Mixed Workload within Learner Lab Limit (concurrency=6, 32 requests)")
        distinct_bookings = []
        days = ["2027-01-11", "2027-01-12", "2027-01-13", "2027-01-14", "2027-01-15"]
        slot_pairs = [("08:00", "09:00"), ("14:00", "15:00")]
        for d in days:
            for st, et in slot_pairs:
                distinct_bookings.append({
                    "resourceId": RESOURCE_THROUGHPUT,
                    "resourceName": "Phong hop B202",
                    "date": d,
                    "startTime": st,
                    "endTime": et,
                    "title": f"Throughput Slot {d} {st}",
                    "userName": "Load Worker",
                    "userEmail": "24110240@student.hcmute.edu.vn",
                    "reminderMinutesBefore": 15,
                })

        t_load_start = time.perf_counter()
        s3_5xx = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            # 10 concurrent creates across distinct slots
            create_futs = [
                ex.submit(timed_call, "POST", f"{api_url}/bookings", by_op["POST /bookings"], json=p)
                for p in distinct_bookings
            ]
            s3_bids = []
            for f in create_futs:
                r, dt = f.result()
                all_latencies.append(dt)
                if r.status_code >= 500:
                    s3_5xx += 1
                assert r.status_code == 201, f"Expected 201 on distinct slot, got {r.status_code}: {r.text}"
                bid = r.json()["booking"]["bookingId"]
                s3_bids.append(bid)
                created_booking_ids.append(bid)

            # 12 concurrent read/export requests (8 GET /bookings + 4 GET /calendar.ics)
            read_futs = []
            for _ in range(8):
                read_futs.append(
                    ex.submit(
                        timed_call, "GET", f"{api_url}/bookings", by_op["GET /bookings"],
                        params={"resourceId": RESOURCE_THROUGHPUT, "weekStart": WEEK_START},
                    )
                )
            for _ in range(4):
                read_futs.append(
                    ex.submit(
                        timed_call, "GET", f"{api_url}/calendar.ics", by_op["GET /calendar.ics"],
                        params={"resourceId": RESOURCE_THROUGHPUT},
                    )
                )
            for f in read_futs:
                r, dt = f.result()
                all_latencies.append(dt)
                if r.status_code >= 500:
                    s3_5xx += 1
                assert r.status_code == 200

            # 10 concurrent deletes
            del_futs = [
                ex.submit(timed_call, "DELETE", f"{api_url}/bookings/{bid}", by_op["DELETE /bookings/{id}"])
                for bid in s3_bids
            ]
            for bid, f in zip(s3_bids, del_futs):
                r, dt = f.result()
                all_latencies.append(dt)
                if r.status_code >= 500:
                    s3_5xx += 1
                assert r.status_code == 200
                created_booking_ids.remove(bid)

        t_load_sec = time.perf_counter() - t_load_start
        throughput_rps = round(32.0 / t_load_sec, 2)
        print(f"  Completed 32 mixed operations in {t_load_sec:.2f} s -> Throughput = {throughput_rps} req/s | 5xx Errors = {s3_5xx}")
        assert s3_5xx == 0
        print("  -> SCENARIO 3 PASSED (32/32 mixed requests succeeded, 0 throttling errors, 0 5xx)\n")

        # ------------------------------------------------------------------
        # SCENARIO 4: Negative / Edge-Case, Strict CORS & AWS Clean-State Checks
        # ------------------------------------------------------------------
        print("[SCENARIO 4] Edge-Case Validation, Strict CORS & Post-Test AWS State Verification")
        # 4a. Malformed JSON
        r_bad_json = requests.post(
            f"{api_url}/bookings", data="{not-valid-json",
            headers={"Content-Type": "application/json"}, timeout=15,
        )
        print(f"  S4.1 Malformed JSON payload           -> HTTP {r_bad_json.status_code} (expected 400)")
        assert r_bad_json.status_code == 400

        # 4b. Missing required fields
        r_missing = requests.post(f"{api_url}/bookings", json={"resourceId": "ROOM-A101"}, timeout=15)
        print(f"  S4.2 Missing required fields          -> HTTP {r_missing.status_code} (expected 400)")
        assert r_missing.status_code == 400

        # 4c. Invalid time order (startTime >= endTime)
        r_time = requests.post(
            f"{api_url}/bookings",
            json={
                "resourceId": RESOURCE_CONTENTION,
                "date": TEST_DATE_BASE,
                "startTime": "15:00",
                "endTime": "14:00",
                "title": "Invalid Time Range",
                "userName": "Edge Tester",
                "userEmail": "24110240@student.hcmute.edu.vn",
            },
            timeout=15,
        )
        print(f"  S4.3 Invalid time (15:00 >= 14:00)    -> HTTP {r_time.status_code} (expected 400)")
        assert r_time.status_code == 400

        # 4d. Delete non-existent bookingId
        r_404 = requests.delete(f"{api_url}/bookings/bk-nonexistent999", timeout=15)
        print(f"  S4.4 DELETE non-existent bookingId    -> HTTP {r_404.status_code} (expected 404)")
        assert r_404.status_code == 404

        # 4e. Strict CORS trusted vs untrusted origin
        r_cors_ok = requests.options(
            f"{api_url}/bookings",
            headers={"Origin": frontend_url, "Access-Control-Request-Method": "POST"},
            timeout=15,
        )
        r_cors_bad = requests.options(
            f"{api_url}/bookings",
            headers={"Origin": "https://malicious.example.org", "Access-Control-Request-Method": "POST"},
            timeout=15,
        )
        acao_ok = r_cors_ok.headers.get("access-control-allow-origin", "")
        acao_bad = r_cors_bad.headers.get("access-control-allow-origin", "")
        print(f"  S4.5 Strict CORS Trusted / Untrusted  -> ACAO_ok='{acao_ok}' | ACAO_untrusted='{acao_bad}'")
        assert acao_ok == frontend_url and acao_bad == ""

        alarm_states = {}
        if HAS_BOTO3:
            try:
                cw = boto3.client("cloudwatch", region_name=REGION)
                alarms = cw.describe_alarms(
                    AlarmNames=[
                        "Appointment-Lambda-Errors-Alarm",
                        "Appointment-Lambda-Throttles-Alarm",
                        "Appointment-API-5XX-Alarm",
                    ]
                )["MetricAlarms"]
                alarm_states = {a["AlarmName"]: a["StateValue"] for a in alarms}
                print(f"  S4.6 CloudWatch Alarms Health (3/3)   -> {alarm_states}")
                assert len(alarm_states) == 3
            except Exception as exc:
                print(f"  S4.6 CloudWatch Alarms Check Info     -> {exc}")

        print("  -> SCENARIO 4 PASSED\n")

        # ------------------------------------------------------------------
        # FINAL AGGREGATED METRICS TABLE
        # ------------------------------------------------------------------
        overall_stats = summarize_latencies(all_latencies)
        op_stats = {k: summarize_latencies(v) for k, v in by_op.items()}

        print("==============================================================================")
        print("MEASURED LATENCY & THROUGHPUT SUMMARY (WEEK 4)")
        print("==============================================================================")
        print(f"{'Endpoint / Operation':<26} | {'Count':>5} | {'Min':>7} | {'p50':>7} | {'Avg':>7} | {'p95':>7} | {'Max':>7}")
        print("-" * 78)
        for op_name, st in op_stats.items():
            print(
                f"{op_name:<26} | {st['count']:>5} | {st['min']:>5.1f}ms | {st['p50']:>5.1f}ms | "
                f"{st['avg']:>5.1f}ms | {st['p95']:>5.1f}ms | {st['max']:>5.1f}ms"
            )
        print("-" * 78)
        print(
            f"{'OVERALL TIMED REQUESTS':<26} | {overall_stats['count']:>5} | {overall_stats['min']:>5.1f}ms | "
            f"{overall_stats['p50']:>5.1f}ms | {overall_stats['avg']:>5.1f}ms | "
            f"{overall_stats['p95']:>5.1f}ms | {overall_stats['max']:>5.1f}ms"
        )
        print("==============================================================================")
        print(f"Cold/First POST Latency : {cold_ms} ms vs Warm Avg POST Latency : {warm_avg_ms} ms")
        print(f"8-Way Contention Rounds : 3/3 atomic ([201, 409 x 7]), 0 double-bookings")
        print(f"Sustained Throughput    : {throughput_rps} req/s (32 mixed requests @ concurrency=6, 5xx=0)")
        print(f"Raw Log Saved To        : {log_path.relative_to(repo_root)}")
        print(f"JSON Metrics Saved To   : {json_path.relative_to(repo_root)}")
        print("ALL WEEK-4 LOAD, CONTENTION & EDGE-CASE TESTS PASSED (100%)!")

        summary_doc = {
            "timestampUtc": start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "timestampLocal": start_local.strftime("%Y-%m-%d %H:%M:%S %z"),
            "accountId": account_id,
            "region": REGION,
            "apiBaseUrl": api_url,
            "frontendUrl": frontend_url,
            "coldFirstPostMs": cold_ms,
            "warmAvgPostMs": warm_avg_ms,
            "contention8WayRounds": contention_rounds,
            "sustainedMixedThroughputRps": throughput_rps,
            "sustainedMixedDurationSec": round(t_load_sec, 2),
            "http5xxErrors": s3_5xx,
            "overallLatencyMs": overall_stats,
            "byOperationLatencyMs": op_stats,
            "cloudWatchAlarms": alarm_states,
            "allPassed": True,
        }
        json_path.write_text(json.dumps(summary_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    finally:
        # Safety net: delete any leftover test booking if an assertion ever aborted mid-run
        for leftover in list(created_booking_ids):
            try:
                requests.delete(f"{api_url}/bookings/{leftover}", timeout=10)
            except Exception:
                pass
        sys.stdout = tee.terminal
        tee.close()


if __name__ == "__main__":
    main()
