import json
import os
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

TABLE_NAME = os.environ.get("TABLE_NAME", "Appointments")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")
SCHEDULER_GROUP = os.environ.get("SCHEDULER_GROUP", "default")
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")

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


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, ensure_ascii=False),
    }


def lambda_handler(event, context):
    path_params = event.get("pathParameters") or {}
    booking_id = (path_params.get("bookingId") or path_params.get("id") or "").strip()
    if not booking_id:
        return response(400, {"error": "MISSING_BOOKING_ID", "message": "Thiếu mã bookingId."})

    # 1. Find booking via bookingId-index GSI
    res = table.query(
        IndexName="bookingId-index",
        KeyConditionExpression=Key("bookingId").eq(booking_id),
    )
    items = res.get("Items", [])
    if not items:
        return response(404, {"error": "NOT_FOUND", "message": f"Không tìm thấy lịch hẹn {booking_id}."})

    item = items[0]
    pk = item["PK"]
    sk = item["SK"]
    schedule_name = item.get("scheduleName", f"reminder-{booking_id}")

    # 2. Delete booking from DynamoDB main table
    table.delete_item(Key={"PK": pk, "SK": sk})

    # 3. Delete EventBridge Scheduler reminder if it still exists
    try:
        scheduler.delete_schedule(Name=schedule_name, GroupName=SCHEDULER_GROUP)
    except ClientError as e:
        if e.response["Error"]["Code"] != "ResourceNotFoundException":
            print(f"[WARN] Could not delete schedule {schedule_name}: {e}")
    except Exception as exc:
        print(f"[WARN] Scheduler delete warning: {exc}")

    # 4. Publish cancellation notification via SNS
    if SNS_TOPIC_ARN:
        try:
            sns.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=f"[Huy lich hen] {item.get('title', booking_id)} - {item.get('resourceId', '')}",
                Message=(
                    f"Lich hen da duoc huy:\n"
                    f"- Ma lich: {booking_id}\n"
                    f"- Tieu de: {item.get('title', '')}\n"
                    f"- Tai nguyen: {item.get('resourceName', item.get('resourceId', ''))}\n"
                    f"- Thoi gian: {item.get('startTime', '')} - {item.get('endTime', '')}, ngay {item.get('date', '')}\n"
                    f"- Nguoi dat: {item.get('userName', '')} ({item.get('userEmail', '')})\n"
                ),
            )
        except Exception as exc:
            print(f"[WARN] SNS publish error: {exc}")

    return response(200, {"message": "Đã hủy lịch hẹn", "bookingId": booking_id})
