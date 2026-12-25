import hmac
import json
import os
import time
from datetime import datetime, timezone

import boto3

dynamodb = boto3.resource("dynamodb")
sqs_client = boto3.client("sqs")
secrets_client = boto3.client("secretsmanager")

table = dynamodb.Table(os.environ["DDB_TABLE"].strip())
SQS_QUEUE_URL = os.environ["SQS_QUEUE_URL"].strip()
SECRET_ID = os.environ.get("SECRET_ID", "").strip()

SECRET_TTL_SECONDS = 300
_cached_secret = None
_cached_at = 0.0


def _response(status_code: int, payload: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }


def get_replay_token() -> str | None:
    """Retrieve and TTL-cache the admin replay token from AWS Secrets Manager."""
    global _cached_secret, _cached_at
    if not SECRET_ID:
        return None
    now = time.monotonic()
    if _cached_secret is None or (now - _cached_at) > SECRET_TTL_SECONDS:
        resp = secrets_client.get_secret_value(SecretId=SECRET_ID)
        _cached_secret = resp["SecretString"]
        _cached_at = now
    try:
        data = json.loads(_cached_secret)
        if isinstance(data, dict):
            for key in ("replay_token", "admin_token"):
                if data.get(key):
                    return str(data[key])
    except json.JSONDecodeError:
        pass
    return None


def lambda_handler(event, context):
    """Authenticate admin token and replay a stored webhook event back into SQS."""
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    expected_token = get_replay_token()
    if not expected_token:
        print("[ERROR] replay_token missing in Secrets Manager or SECRET_ID unset")
        return _response(500, {"error": "Replay token is not configured"})

    provided_token = (headers.get("x-replay-token") or "").strip()
    if not provided_token:
        auth = (headers.get("authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            provided_token = auth[7:].strip()

    if not provided_token or not hmac.compare_digest(provided_token, expected_token):
        print("[REJECTED] Unauthorized replay attempt")
        return _response(401, {"error": "Unauthorized replay request"})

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
        return _response(400, {"error": "Missing event_id"})

    resp = table.get_item(Key={"event_id": event_id})
    item = resp.get("Item")
    if not item:
        return _response(404, {"error": f"Event {event_id} not found"})

    sqs_payload = item.get("payload", "{}")
    # Only modify the re-queued copy so original webhook payload in DynamoDB stays immutable
    fix_flag = str(query_params.get("fix", "")).lower() == "true" or bool(body_data.get("fix"))
    if fix_flag:
        try:
            p = json.loads(sqs_payload)
            if isinstance(p, dict) and "simulate_fail" in p:
                p["simulate_fail"] = False
                sqs_payload = json.dumps(p)
        except json.JSONDecodeError:
            pass

    now_iso = datetime.now(timezone.utc).isoformat()
    new_count = int(item.get("replay_count", 0)) + 1

    table.update_item(
        Key={"event_id": event_id},
        UpdateExpression="SET #s = :s, replay_count = :c, last_replayed_at = :t",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "REQUEUED", ":c": new_count, ":t": now_iso},
    )

    sqs_client.send_message(
        QueueUrl=SQS_QUEUE_URL,
        MessageBody=json.dumps({
            "event_id": event_id,
            "source": item.get("source", "github"),
            "event_type": item.get("event_type", "webhook.replay"),
            "payload": sqs_payload,
        }),
    )

    print(f"[REPLAYED] event_id={event_id} replay_count={new_count} fix={fix_flag}")
    return _response(200, {
        "message": "Event replayed to SQS",
        "event_id": event_id,
        "replay_count": new_count,
    })
