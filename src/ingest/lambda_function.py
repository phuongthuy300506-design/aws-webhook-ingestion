import base64
import hashlib
import hmac
import json
import os
import uuid
from datetime import datetime, timezone

import boto3

secrets_client = boto3.client("secretsmanager")
sqs_client = boto3.client("sqs")
dynamodb = boto3.resource("dynamodb")

SECRET_ID = os.environ["SECRET_ID"]
SQS_QUEUE_URL = os.environ["SQS_QUEUE_URL"]
DDB_TABLE = os.environ["DDB_TABLE"]

_cached_secret = None


def get_secret_value(source: str) -> str:
    """Retrieve and cache the webhook HMAC secret from AWS Secrets Manager."""
    global _cached_secret
    if _cached_secret is None:
        resp = secrets_client.get_secret_value(SecretId=SECRET_ID)
        _cached_secret = resp["SecretString"]

    try:
        data = json.loads(_cached_secret)
        if isinstance(data, dict):
            for candidate in (f"{source}_webhook_secret", f"{source}_secret", "secret", "webhook_secret"):
                if candidate in data:
                    return str(data[candidate])
            return str(next(iter(data.values())))
    except json.JSONDecodeError:
        pass
    return _cached_secret


def verify_hmac_sha256(raw_body: bytes, signature_header: str, secret: str) -> bool:
    """Verify HMAC-SHA256 signature using constant-time comparison."""
    if not signature_header:
        return False
    sig = signature_header.strip()
    if sig.startswith("sha256="):
        sig = sig[len("sha256="):]
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig.lower())


def lambda_handler(event, context):
    """Validate incoming webhook signature, log event to DynamoDB, and enqueue to SQS."""
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    path_params = event.get("pathParameters") or {}
    source = path_params.get("source", "github")

    body_str = event.get("body") or ""
    raw_body = base64.b64decode(body_str) if event.get("isBase64Encoded") else body_str.encode("utf-8")

    signature = headers.get("x-hub-signature-256") or headers.get("x-webhook-signature", "")
    secret = get_secret_value(source)

    if not verify_hmac_sha256(raw_body, signature, secret):
        print(f"[REJECTED] Invalid signature for source={source}")
        return {
            "statusCode": 401,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "Invalid signature"}),
        }

    event_id = headers.get("x-github-delivery") or str(uuid.uuid4())
    event_type = headers.get("x-github-event") or headers.get("x-event-type") or "webhook.event"
    now_iso = datetime.now(timezone.utc).isoformat()
    payload_text = raw_body.decode("utf-8", errors="replace")

    table = dynamodb.Table(DDB_TABLE)
    table.put_item(
        Item={
            "event_id": event_id,
            "source": source,
            "event_type": event_type,
            "status": "QUEUED",
            "payload": payload_text,
            "received_at": now_iso,
            "replay_count": 0,
        }
    )

    sqs_client.send_message(
        QueueUrl=SQS_QUEUE_URL,
        MessageBody=json.dumps({
            "event_id": event_id,
            "source": source,
            "event_type": event_type,
            "payload": payload_text,
        }),
    )

    print(f"[ACCEPTED] event_id={event_id} source={source}")
    return {
        "statusCode": 202,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"message": "Webhook accepted", "event_id": event_id}),
    }
