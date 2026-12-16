import json
import os
from datetime import datetime, timezone

import boto3

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["DDB_TABLE"])


def lambda_handler(event, context):
    """Consume webhook messages from SQS, update DynamoDB status, and report batch item failures."""
    batch_item_failures = []

    for record in event.get("Records", []):
        msg_id = record["messageId"]
        event_id = None
        try:
            body = json.loads(record["body"])
            event_id = body["event_id"]
            payload_obj = json.loads(body.get("payload") or "{}")

            # Simulation flag to test SQS retry -> Dead-Letter Queue flow
            if isinstance(payload_obj, dict) and payload_obj.get("simulate_fail") is True:
                raise RuntimeError("Simulated processing failure for DLQ test")

            now_iso = datetime.now(timezone.utc).isoformat()
            table.update_item(
                Key={"event_id": event_id},
                UpdateExpression="SET #s = :s, processed_at = :t REMOVE error_message",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":s": "PROCESSED", ":t": now_iso},
            )
            print(f"[PROCESSED] event_id={event_id}")

        except Exception as exc:
            print(f"[FAILED] msg_id={msg_id} event_id={event_id} err={exc}")
            if event_id:
                table.update_item(
                    Key={"event_id": event_id},
                    UpdateExpression="SET #s = :s, error_message = :e",
                    ExpressionAttributeNames={"#s": "status"},
                    ExpressionAttributeValues={":s": "FAILED", ":e": str(exc)},
                )
            batch_item_failures.append({"itemIdentifier": msg_id})

    return {"batchItemFailures": batch_item_failures}
