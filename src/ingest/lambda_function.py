import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

secrets_client = boto3.client("secretsmanager")
sqs_client = boto3.client("sqs")
dynamodb = boto3.resource("dynamodb")

SECRET_ID = os.environ["SECRET_ID"].strip()
SQS_QUEUE_URL = os.environ["SQS_QUEUE_URL"].strip()
DDB_TABLE = os.environ["DDB_TABLE"].strip()

ALLOWED_SOURCES = {"github", "payment"}
MAX_PAYLOAD_BYTES = 256 * 1024
SECRET_TTL_SECONDS = 300

_cached_secret = None
_cached_at = 0.0


def _response(status_code: int, payload: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }


def get_secret_value(source: str) -> str | None:
    """Retrieve and TTL-cache the webhook HMAC secret for an allowed source."""
    global _cached_secret, _cached_at
    now = time.monotonic()
    if _cached_secret is None or (now - _cached_at) > SECRET_TTL_SECONDS:
        resp = secrets_client.get_secret_value(SecretId=SECRET_ID)
        _cached_secret = resp["SecretString"]
        _cached_at = now

    try:
        data = json.loads(_cached_secret)
        if isinstance(data, dict):
            candidates = (
                f"{source}_webhook_secret",
                f"{source}_secret",
                source,
                "webhook_secret",
                "shared_secret",
                "hmac_secret",
                "secret",
            )
            for candidate in candidates:
                if data.get(candidate):
                    return str(data[candidate])
            for key, val in data.items():
                if key not in ("replay_token", "admin_token") and val:
                    return str(val)
            return None
    except json.JSONDecodeError:
        pass
    return _cached_secret


def verify_hmac_sha256(raw_body: bytes, signature_header: str, secret: str) -> bool:
    """Verify HMAC-SHA256 signature using constant-time comparison."""
    if not signature_header or not secret:
        return False
    sig = signature_header.strip().lower()
    if sig.startswith("sha256="):
        sig = sig[len("sha256="):]
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)


def lambda_handler(event, context):
    """Validate source, HMAC signature, JSON payload, deduplicate, log to DynamoDB, and enqueue."""
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    path_params = event.get("pathParameters") or {}
    source = (path_params.get("source") or "github").lower()

    if source not in ALLOWED_SOURCES:
        print(f"[REJECTED] Unsupported source={source}")
        return _response(400, {"error": f"Unsupported webhook source: {source}"})

    body_str = event.get("body") or ""
    raw_body = base64.b64decode(body_str) if event.get("isBase64Encoded") else body_str.encode("utf-8")

    if len(raw_body) > MAX_PAYLOAD_BYTES:
        print(f"[INVALID] Oversized payload size={len(raw_body)} source={source}")
        return _response(400, {"error": "Payload exceeds 256KB limit"})

    secret = get_secret_value(source)
    if not secret:
        print(f"[ERROR] Missing HMAC secret for source={source}")
        return _response(500, {"error": "Webhook secret not configured for source"})

    signature = headers.get("x-hub-signature-256") or headers.get("x-webhook-signature", "")
    if not verify_hmac_sha256(raw_body, signature, secret):
        print(f"[REJECTED] Invalid signature for source={source}")
        return _response(401, {"error": "Invalid signature"})

    if not raw_body:
        print(f"[INVALID] Empty payload for source={source}")
        return _response(400, {"error": "Payload must not be empty"})

    payload_text = raw_body.decode("utf-8", errors="replace")
    try:
        parsed = json.loads(payload_text)
        if not isinstance(parsed, dict):
            return _response(400, {"error": "Payload must be a JSON object"})
    except json.JSONDecodeError:
        print(f"[INVALID] Malformed JSON payload for source={source}")
        return _response(400, {"error": "Invalid JSON payload"})

    event_id = headers.get("x-github-delivery") or headers.get("x-event-id") or str(uuid.uuid4())
    event_type = headers.get("x-github-event") or headers.get("x-event-type") or "webhook.event"
    now_iso = datetime.now(timezone.utc).isoformat()

    table = dynamodb.Table(DDB_TABLE)
    try:
        table.put_item(
            Item={
                "event_id": event_id,
                "source": source,
                "event_type": event_type,
                "status": "QUEUED",
                "payload": payload_text,
                "received_at": now_iso,
                "replay_count": 0,
            },
            ConditionExpression="attribute_not_exists(event_id)",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            print(f"[DUPLICATE] event_id={event_id} source={source}")
            return _response(200, {"message": "Duplicate event ignored", "event_id": event_id, "duplicate": True})
        raise

    sqs_client.send_message(
        QueueUrl=SQS_QUEUE_URL,
        MessageBody=json.dumps({
            "event_id": event_id,
            "source": source,
            "event_type": event_type,
            "payload": payload_text,
        }),
    )

    print(f"[ACCEPTED] event_id={event_id} source={source} event_type={event_type}")
    return _response(202, {"message": "Webhook accepted", "event_id": event_id})
