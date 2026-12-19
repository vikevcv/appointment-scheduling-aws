import json
import os
import re
from datetime import datetime, timedelta
import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get("TABLE_NAME", "Appointments")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)

CORS_HEADERS = {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, ensure_ascii=False),
    }


def lambda_handler(event, context):
    params = event.get("queryStringParameters") or {}
    resource_id = (params.get("resourceId") or "").strip()
    week_start = (params.get("weekStart") or "").strip()

    if not resource_id or not week_start:
        return response(400, {"error": "MISSING_PARAMS", "message": "Cần truyền resourceId và weekStart (YYYY-MM-DD)."})
    if not DATE_RE.match(week_start):
        return response(400, {"error": "INVALID_DATE", "message": "weekStart phải có định dạng YYYY-MM-DD."})

    start_dt = datetime.strptime(week_start, "%Y-%m-%d")
    week_end = (start_dt + timedelta(days=6)).strftime("%Y-%m-%d")

    pk = f"RESOURCE#{resource_id}"
    sk_start = f"SLOT#{week_start}#00:00"
    sk_end = f"SLOT#{week_end}#23:59"

    res = table.query(
        KeyConditionExpression=Key("PK").eq(pk) & Key("SK").between(sk_start, sk_end)
    )

    items = [
        {
            "bookingId": it.get("bookingId"),
            "resourceId": it.get("resourceId"),
            "resourceName": it.get("resourceName", it.get("resourceId")),
            "date": it.get("date"),
            "startTime": it.get("startTime"),
            "endTime": it.get("endTime"),
            "title": it.get("title"),
            "userName": it.get("userName"),
            "userEmail": it.get("userEmail"),
            "status": it.get("status", "CONFIRMED"),
        }
        for it in res.get("Items", [])
    ]

    return response(
        200,
        {
            "resourceId": resource_id,
            "weekStart": week_start,
            "weekEnd": week_end,
            "items": items,
        },
    )
