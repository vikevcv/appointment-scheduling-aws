import os
from datetime import datetime, timezone
import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get("TABLE_NAME", "Appointments")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)


def escape_ics(value):
    text = str(value or "")
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def format_local_dt(date_str, time_str):
    """Convert YYYY-MM-DD and HH:MM to RFC 5545 YYYYMMDDTHHMMSS."""
    return date_str.replace("-", "") + "T" + time_str.replace(":", "") + "00"


def build_ics(items):
    """Generate RFC 5545 iCalendar output matching docs/sample.ics."""
    dtstamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//HCMUTE Cloud Group 24110342-24110240//Appointment Scheduling//VI",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Lich Dat Phong HCMUTE",
        "X-WR-TIMEZONE:Asia/Ho_Chi_Minh",
    ]

    for it in sorted(items, key=lambda x: (x.get("date", ""), x.get("startTime", ""))):
        booking_id = it.get("bookingId", "unknown")
        resource_id = it.get("resourceId", "")
        resource_name = it.get("resourceName", resource_id)
        date_str = it.get("date", "")
        start_time = it.get("startTime", "")
        end_time = it.get("endTime", "")
        title = it.get("title", "Appointment")
        user_name = it.get("userName", "")
        user_email = it.get("userEmail", "")
        status = it.get("status", "CONFIRMED")

        if not (date_str and start_time and end_time):
            continue

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{booking_id}@appointment-scheduling.hcmute.local",
            f"DTSTAMP:{dtstamp}",
            f"DTSTART;TZID=Asia/Ho_Chi_Minh:{format_local_dt(date_str, start_time)}",
            f"DTEND;TZID=Asia/Ho_Chi_Minh:{format_local_dt(date_str, end_time)}",
            f"SUMMARY:{escape_ics(f'{title} ({resource_id})')}",
            f"DESCRIPTION:{escape_ics(f'Nguoi dat: {user_name} ({user_email})')}",
            f"LOCATION:{escape_ics(resource_name)}",
            f"STATUS:{status}",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def lambda_handler(event, context):
    params = event.get("queryStringParameters") or {}
    email = (params.get("email") or "").strip().lower()
    resource_id = (params.get("resourceId") or "").strip()

    if email:
        res = table.query(
            IndexName="userEmail-index",
            KeyConditionExpression=Key("userEmail").eq(email),
        )
        items = res.get("Items", [])
    elif resource_id:
        res = table.query(
            KeyConditionExpression=Key("PK").eq(f"RESOURCE#{resource_id}"),
        )
        items = res.get("Items", [])
    else:
        res = table.scan(Limit=100)
        items = res.get("Items", [])

    ics_body = build_ics(items)
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "text/calendar; charset=utf-8",
            "Content-Disposition": 'attachment; filename="appointments.ics"',
            "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
            "Access-Control-Allow-Methods": "GET,OPTIONS",
        },
        "body": ics_body,
    }
