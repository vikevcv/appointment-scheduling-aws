"""
Week 4 Cost Explorer (by Service & Tag) + Resource Tag Compliance Audit Script
Queries AWS Cost Explorer API (grouped by SERVICE and by Tag 'Project') for Dec 2026 - Jan 2027,
and audits live tagged resources via AWS Resource Groups Tagging API.
Saves verbatim raw terminal log to evidence/w4/cost-audit-<ACCOUNT_ID>.log.

Note: On some AWS Academy Learner Lab ('voclabs') accounts, Cost Explorer API (ce:GetCostAndUsage)
is restricted by the sandbox IAM policy; if so, this script records the exact policy response
cleanly and completes the Resource Tagging & Serverless Free-Tier usage audit.

Usage (run WHILE appointment-full-stack is deployed, BEFORE cleanup_all):
    python3 scripts/collect_cost_w4.py
"""
import datetime
import pathlib
import boto3
from botocore.exceptions import ClientError

REGION = "us-east-1"
START_DATE = "2026-12-01"


def main():
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    sts = boto3.client("sts", region_name=REGION)
    ident = sts.get_caller_identity()
    account_id = ident["Account"]
    arn = ident["Arn"]

    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    end_date = max(tomorrow, "2026-12-28")

    log_path = repo_root / "evidence" / "w4" / f"cost-audit-{account_id}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []

    def out(msg: str):
        print(msg)
        lines.append(msg)

    now_local = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    out("==============================================================================")
    out("WEEK 4 COST EXPLORER & TAGGING COMPLIANCE AUDIT — TOPIC #730")
    out("==============================================================================")
    out(f"Timestamp (Local) : {now_local}")
    out(f"AWS Account ID    : {account_id}")
    out(f"Caller Identity   : {arn}")
    out(f"Billing Window    : {START_DATE} -> {end_date}")
    out("Required Tags     : Project=AppointmentScheduling, Owner=24110342-24110240")
    out("------------------------------------------------------------------------------\n")

    # 1. Resource Groups Tagging API Audit
    out("[1/3] Auditing Deployed Resources with Tag Project=AppointmentScheduling ...")
    try:
        tag_client = boto3.client("resourcegroupstaggingapi", region_name=REGION)
        paginator = tag_client.get_paginator("get_resources")
        tagged = []
        for page in paginator.paginate(TagFilters=[{"Key": "Project", "Values": ["AppointmentScheduling"]}]):
            tagged.extend(page.get("ResourceTagMappingList", []))
        out(f"  Found {len(tagged)} tagged resources in {REGION}:")
        for item in sorted(tagged, key=lambda x: x["ResourceARN"]):
            tag_map = {t["Key"]: t["Value"] for t in item.get("Tags", [])}
            out(f"    - {item['ResourceARN']} | Project={tag_map.get('Project')} | Owner={tag_map.get('Owner')}")
    except ClientError as exc:
        out(f"  [INFO] Tagging API response: {exc}")

    # 2. Cost Explorer by SERVICE
    out("\n[2/3] Querying AWS Cost Explorer Grouped by SERVICE ...")
    ce = boto3.client("ce", region_name="us-east-1")
    try:
        res_svc = ce.get_cost_and_usage(
            TimePeriod={"Start": START_DATE, "End": end_date},
            Granularity="MONTHLY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
        )
        total_usd = 0.0
        for period in res_svc.get("ResultsByTime", []):
            out(f"  Period {period['TimePeriod']['Start']} -> {period['TimePeriod']['End']}:")
            for grp in period.get("Groups", []):
                svc = grp["Keys"][0]
                amt = float(grp["Metrics"]["UnblendedCost"]["Amount"])
                total_usd += amt
                out(f"    - {svc:<48}: ${amt:.6f} USD")
        out(f"  Total Unblended Cost (All Services) : ${total_usd:.6f} USD")
    except ClientError as exc:
        out(f"  [LEARNER LAB SANDBOX NOTE] Cost Explorer API (by SERVICE): {exc.response['Error']['Code']} - {exc.response['Error']['Message']}")
        out("  -> Capture Cost Explorer Console screenshot (or Learner Lab 'Used $X of $50' budget bar if Billing Console is sandbox-restricted).")

    # 3. Cost Explorer by TAG (Project)
    out("\n[3/3] Querying AWS Cost Explorer Grouped by TAG (Project) ...")
    try:
        res_tag = ce.get_cost_and_usage(
            TimePeriod={"Start": START_DATE, "End": end_date},
            Granularity="MONTHLY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "TAG", "Key": "Project"}],
        )
        for period in res_tag.get("ResultsByTime", []):
            out(f"  Period {period['TimePeriod']['Start']} -> {period['TimePeriod']['End']}:")
            for grp in period.get("Groups", []):
                tkey = grp["Keys"][0]
                amt = float(grp["Metrics"]["UnblendedCost"]["Amount"])
                out(f"    - {tkey:<48}: ${amt:.6f} USD")
    except ClientError as exc:
        out(f"  [LEARNER LAB SANDBOX NOTE] Cost Explorer API (by TAG): {exc.response['Error']['Code']} - {exc.response['Error']['Message']}")

    out("\n------------------------------------------------------------------------------")
    out(f"Raw Cost & Tag Audit Log Saved To: {log_path.relative_to(repo_root)}")
    out("==============================================================================")
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
