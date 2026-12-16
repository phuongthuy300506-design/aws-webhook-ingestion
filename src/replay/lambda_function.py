import json
import os
from datetime import datetime, timezone

import boto3

dynamodb = boto3.resource("dynamodb")
sqs_client = boto3.client("sqs")

table = dynamodb.Table(os.environ["DDB_TABLE"])
SQS_QUEUE_URL = os.environ["SQS_QUEUE_URL"]


def lambda_handler(event, context):
    """Replay a stored webhook event from DynamoDB back into the SQS processing queue."""
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}

    body_data = {}
    if event.get("body"):
        try:
            body_data = json.loads(event["body"])
        except json.JSONDecodeError:
            body_data = {}

    event_id = path_params.get("event_id") or body_data.get("event_id") or event.get("event_id")
    if not event_id:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "Missing event_id"}),
        }

    resp = table.get_item(Key={"event_id": event_id})
    item = resp.get("Item")
    if not item:
        return {
            "statusCode": 404,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": f"Event {event_id} not found"}),
        }

    payload_text = item.get("payload", "{}")
    # Optional ?fix=true query/body flag clears simulate_fail so replayed test events succeed
    fix_flag = str(query_params.get("fix", "")).lower() == "true" or bool(body_data.get("fix"))
    if fix_flag:
        try:
            p = json.loads(payload_text)
            if isinstance(p, dict) and "simulate_fail" in p:
                p["simulate_fail"] = False
                payload_text = json.dumps(p)
        except json.JSONDecodeError:
            pass

    now_iso = datetime.now(timezone.utc).isoformat()
    new_count = int(item.get("replay_count", 0)) + 1

    table.update_item(
        Key={"event_id": event_id},
        UpdateExpression="SET #s = :s, replay_count = :c, last_replayed_at = :t, payload = :p",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "REQUEUED", ":c": new_count, ":t": now_iso, ":p": payload_text},
    )

    sqs_client.send_message(
        QueueUrl=SQS_QUEUE_URL,
        MessageBody=json.dumps({
            "event_id": event_id,
            "source": item.get("source", "github"),
            "event_type": item.get("event_type", "webhook.replay"),
            "payload": payload_text,
        }),
    )

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({
            "message": "Event replayed to SQS",
            "event_id": event_id,
            "replay_count": new_count,
        }),
    }
