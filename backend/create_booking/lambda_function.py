import json
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
import boto3
from botocore.exceptions import ClientError

TABLE_NAME = os.environ.get("TABLE_NAME", "Appointments")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")
LAB_ROLE_ARN = os.environ.get("LAB_ROLE_ARN", "")
SCHEDULER_GROUP = os.environ.get("SCHEDULER_GROUP", "default")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
TZ_VN = timezone(timedelta(hours=7))

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)
sns = boto3.client("sns")
scheduler = boto3.client("scheduler")

CORS_HEADERS = {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, ensure_ascii=False),
    }


def lambda_handler(event, context):
    try:
        raw_body = event.get("body") or "{}"
        data = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
    except json.JSONDecodeError:
        return response(400, {"error": "INVALID_JSON", "message": "Body phải là JSON hợp lệ."})

    required = ["resourceId", "date", "startTime", "endTime", "title", "userName", "userEmail"]
    missing = [k for k in required if not str(data.get(k, "")).strip()]
    if missing:
        return response(400, {"error": "MISSING_FIELDS", "message": f"Thiếu trường bắt buộc: {', '.join(missing)}"})

    resource_id = str(data["resourceId"]).strip()
    resource_name = str(data.get("resourceName") or resource_id).strip()
    date_str = str(data["date"]).strip()
    start_time = str(data["startTime"]).strip()
    end_time = str(data["endTime"]).strip()
    title = str(data["title"]).strip()
    user_name = str(data["userName"]).strip()
    user_email = str(data["userEmail"]).strip().lower()
    reminder_minutes = int(data.get("reminderMinutesBefore", 15))

    if not DATE_RE.match(date_str) or not TIME_RE.match(start_time) or not TIME_RE.match(end_time):
        return response(400, {"error": "INVALID_DATETIME", "message": "Định dạng date (YYYY-MM-DD) hoặc time (HH:MM) không hợp lệ."})
    if start_time >= end_time:
        return response(400, {"error": "INVALID_TIME_RANGE", "message": "startTime phải nhỏ hơn endTime."})
    if not EMAIL_RE.match(user_email):
        return response(400, {"error": "INVALID_EMAIL", "message": "Email không đúng định dạng."})

    booking_id = f"bk-{uuid.uuid4().hex[:8]}"
    schedule_name = f"reminder-{booking_id}"
    pk = f"RESOURCE#{resource_id}"
    sk = f"SLOT#{date_str}#{start_time}"
    now_vn = datetime.now(TZ_VN)

    item = {
        "PK": pk,
        "SK": sk,
        "bookingId": booking_id,
        "resourceId": resource_id,
        "resourceName": resource_name,
        "date": date_str,
        "startTime": start_time,
        "endTime": end_time,
        "title": title,
        "userName": user_name,
        "userEmail": user_email,
        "scheduleName": schedule_name,
        "status": "CONFIRMED",
        "createdAt": now_vn.isoformat(timespec="seconds"),
    }

    # 1. Conditional Write in DynamoDB to prevent slot conflicts atomically
    try:
        table.put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(PK) AND attribute_not_exists(SK)",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return response(
                409,
                {
                    "error": "SLOT_CONFLICT",
                    "message": f"Khung giờ {start_time} ngày {date_str} tại {resource_id} đã có người đặt.",
                },
            )
        raise

    # 2. Schedule one-time reminder via EventBridge Scheduler -> SNS (if in the future)
    reminder_status = "SKIPPED"
    if SNS_TOPIC_ARN and LAB_ROLE_ARN and reminder_minutes > 0:
        try:
            start_dt = datetime.strptime(f"{date_str} {start_time}", "%Y-%m-%d %H:%M").replace(tzinfo=TZ_VN)
            remind_dt = start_dt - timedelta(minutes=reminder_minutes)
            if remind_dt > now_vn + timedelta(minutes=1):
                at_expr = f"at({remind_dt.strftime('%Y-%m-%dT%H:%M:%S')})"
                scheduler.create_schedule(
                    Name=schedule_name,
                    GroupName=SCHEDULER_GROUP,
                    ScheduleExpression=at_expr,
                    ScheduleExpressionTimezone="Asia/Ho_Chi_Minh",
                    FlexibleTimeWindow={"Mode": "OFF"},
                    ActionAfterCompletion="DELETE",
                    Target={
                        "Arn": SNS_TOPIC_ARN,
                        "RoleArn": LAB_ROLE_ARN,
                        "Input": json.dumps(
                            {
                                "type": "REMINDER",
                                "bookingId": booking_id,
                                "title": title,
                                "resourceName": resource_name,
                                "date": date_str,
                                "startTime": start_time,
                                "endTime": end_time,
                                "userName": user_name,
                                "userEmail": user_email,
                                "message": f"[Nhac lich] Con {reminder_minutes} phut den lich '{title}' tai {resource_name} ({start_time}-{end_time} ngay {date_str}).",
                            },
                            ensure_ascii=False,
                        ),
                    },
                )
                reminder_status = f"SCHEDULED ({at_expr})"
            else:
                reminder_status = "PAST_REMINDER_TIME"
        except Exception as exc:
            print(f"[WARN] EventBridge Scheduler error: {exc}")
            reminder_status = f"WARN: {str(exc)[:120]}"

    # 3. Publish confirmation notification via SNS
    if SNS_TOPIC_ARN:
        try:
            sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=f"[Xac nhan dat lich] {title} - {resource_id}",
                Message=(
                    f"Dat lich thanh cong!\n"
                    f"- Ma lich: {booking_id}\n"
                    f"- Tieu de: {title}\n"
                    f"- Tai nguyen: {resource_name} ({resource_id})\n"
                    f"- Thoi gian: {start_time} - {end_time}, ngay {date_str} (Asia/Ho_Chi_Minh)\n"
                    f"- Nguoi dat: {user_name} ({user_email})\n"
                    f"- Nhac lich: {reminder_status}\n"
                ),
            )
        except Exception as exc:
            print(f"[WARN] SNS publish error: {exc}")

    return response(
        201,
        {
            "message": "Đặt lịch thành công",
            "booking": {
                "bookingId": booking_id,
                "resourceId": resource_id,
                "resourceName": resource_name,
                "date": date_str,
                "startTime": start_time,
                "endTime": end_time,
                "title": title,
                "userName": user_name,
                "userEmail": user_email,
                "status": "CONFIRMED",
                "reminder": reminder_status,
            },
        },
    )
