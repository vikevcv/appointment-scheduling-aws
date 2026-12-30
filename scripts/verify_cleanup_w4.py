"""
Week 4 Post-Cleanup Zero-Residue Verification Script
Runs AFTER scripts/cleanup_all.{ps1,sh} to prove that ALL project resources
have been deleted ($0.00 idle burn rate) and writes a verbatim raw terminal log
to evidence/w4/cleanup-verify-<ACCOUNT_ID>.log for committing into Git.

Usage:
    python3 scripts/verify_cleanup_w4.py
"""
import datetime
import pathlib
import sys
import boto3

REGION = "us-east-1"


def main():
    repo_root = pathlib.Path(__file__).resolve().parent.parent
    sts = boto3.client("sts", region_name=REGION)
    ident = sts.get_caller_identity()
    account_id = ident["Account"]
    arn = ident["Arn"]

    log_path = repo_root / "evidence" / "w4" / f"cleanup-verify-{account_id}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []

    def out(msg: str):
        print(msg)
        lines.append(msg)

    now_local = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out("==============================================================================")
    out("WEEK 4 POST-CLEANUP ZERO-RESIDUE VERIFICATION — TOPIC #730")
    out("==============================================================================")
    out(f"Timestamp (Local) : {now_local}")
    out(f"Timestamp (UTC)   : {now_utc}")
    out(f"AWS Account ID    : {account_id}")
    out(f"Caller Identity   : {arn}")
    out(f"AWS Region        : {REGION}")
    out("------------------------------------------------------------------------------")

    remaining = 0

    # 1. CloudFormation project stacks
    cfn = boto3.client("cloudformation", region_name=REGION)
    active_stacks = [
        s["StackName"]
        for s in cfn.list_stacks(
            StackStatusFilter=[
                "CREATE_IN_PROGRESS", "CREATE_COMPLETE", "ROLLBACK_IN_PROGRESS",
                "ROLLBACK_COMPLETE", "UPDATE_IN_PROGRESS", "UPDATE_COMPLETE",
                "DELETE_FAILED", "REVIEW_IN_PROGRESS",
            ]
        )["StackSummaries"]
        if s["StackName"].startswith("appointment-")
    ]
    out(f"[1/8] CloudFormation stacks ('appointment-*') : {len(active_stacks)} remaining -> {active_stacks}")
    remaining += len(active_stacks)

    # 2. S3 buckets
    s3 = boto3.client("s3", region_name=REGION)
    proj_buckets = [b["Name"] for b in s3.list_buckets().get("Buckets", []) if b["Name"].startswith("appointment-")]
    out(f"[2/8] S3 Buckets ('appointment-*')            : {len(proj_buckets)} remaining -> {proj_buckets}")
    remaining += len(proj_buckets)

    # 3. DynamoDB tables
    ddb = boto3.client("dynamodb", region_name=REGION)
    proj_tables = [t for t in ddb.list_tables().get("TableNames", []) if t == "Appointments"]
    out(f"[3/8] DynamoDB Tables ('Appointments')        : {len(proj_tables)} remaining -> {proj_tables}")
    remaining += len(proj_tables)

    # 4. Lambda functions
    lam = boto3.client("lambda", region_name=REGION)
    proj_fns = [
        f["FunctionName"]
        for f in lam.list_functions().get("Functions", [])
        if f["FunctionName"].startswith("appointment-")
    ]
    out(f"[4/8] Lambda Functions ('appointment-*')      : {len(proj_fns)} remaining -> {proj_fns}")
    remaining += len(proj_fns)

    # 5. API Gateway HTTP APIs
    apigw = boto3.client("apigatewayv2", region_name=REGION)
    proj_apis = [a["Name"] for a in apigw.get_apis().get("Items", []) if a["Name"] == "AppointmentSchedulingAPI"]
    out(f"[5/8] HTTP APIs ('AppointmentSchedulingAPI')  : {len(proj_apis)} remaining -> {proj_apis}")
    remaining += len(proj_apis)

    # 6. SNS Topics & EventBridge Schedules
    sns = boto3.client("sns", region_name=REGION)
    proj_topics = [
        t["TopicArn"].split(":")[-1]
        for t in sns.list_topics().get("Topics", [])
        if t["TopicArn"].endswith(":AppointmentReminders")
    ]
    sched = boto3.client("scheduler", region_name=REGION)
    proj_scheds = [
        s["Name"]
        for s in sched.list_schedules(GroupName="default", NamePrefix="reminder-").get("Schedules", [])
    ]
    out(f"[6/8] SNS Topics & EventBridge Schedules      : topics={proj_topics}, schedules={proj_scheds}")
    remaining += len(proj_topics) + len(proj_scheds)

    # 7. SSM Parameters
    ssm = boto3.client("ssm", region_name=REGION)
    proj_params = [
        p["Name"]
        for p in ssm.describe_parameters(
            ParameterFilters=[{"Key": "Name", "Option": "BeginsWith", "Values": ["/appointment-scheduling/"]}]
        ).get("Parameters", [])
    ]
    out(f"[7/8] SSM Parameters ('/appointment-*')       : {len(proj_params)} remaining -> {proj_params}")
    remaining += len(proj_params)

    # 8. CloudWatch Alarms, Dashboard & Log Groups
    cw = boto3.client("cloudwatch", region_name=REGION)
    proj_alarms = [
        a["AlarmName"]
        for a in cw.describe_alarms(AlarmNamePrefix="Appointment-").get("MetricAlarms", [])
    ]
    proj_dashes = [
        d["DashboardName"]
        for d in cw.list_dashboards(DashboardNamePrefix="AppointmentScheduling").get("DashboardEntries", [])
    ]
    logs = boto3.client("logs", region_name=REGION)
    proj_logs = [
        lg["logGroupName"]
        for lg in logs.describe_log_groups(logGroupNamePrefix="/aws/lambda/appointment-").get("logGroups", [])
    ]
    out(f"[8/8] CloudWatch Alarms/Dashboards/LogGroups  : alarms={proj_alarms}, dashboards={proj_dashes}, logs={proj_logs}")
    remaining += len(proj_alarms) + len(proj_dashes) + len(proj_logs)

    out("------------------------------------------------------------------------------")
    if remaining == 0:
        out("CLEANUP VERIFICATION RESULT: PASS (0 project resources remaining, $0.00 idle cost)")
    else:
        out(f"CLEANUP VERIFICATION RESULT: WARNING ({remaining} resources still present)")
    out(f"Raw Log Saved To: {log_path.relative_to(repo_root)}")
    out("==============================================================================")

    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if remaining != 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
