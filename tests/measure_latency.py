"""Measure latency of the live system. Run from the repo root in AWS CloudShell:

  python3 tests/measure_latency.py

Sends 20 signed webhooks one by one (below the 5 req/s limit) and reports:
  - response: time until the caller receives 202, measured by the client
  - processing: received_at -> processed_at, read from DynamoDB
"""
import json
import statistics
import time
import uuid
from datetime import datetime

from test_week3_security import ddb, load_secrets, send_request, sign

SAMPLES = 20


def summary(name, values):
    values = sorted(values)
    p95 = values[max(0, round(0.95 * len(values)) - 1)]
    print(f"{name:<11} n={len(values)} min={values[0]:.0f} median={statistics.median(values):.0f} "
          f"p95={p95:.0f} max={values[-1]:.0f} (ms)")


def main():
    secret, _, _ = load_secrets()
    ids, response_ms = [], []
    for i in range(SAMPLES):
        event_id = str(uuid.uuid4())
        body = json.dumps({"latency_test": i}).encode()
        headers = {
            "Content-Type": "application/json",
            "X-Hub-Signature-256": sign(secret, body),
            "X-GitHub-Event": "latency.test",
            "X-GitHub-Delivery": event_id,
        }
        start = time.perf_counter()
        code, text = send_request("/webhook/github", body, headers)
        elapsed = (time.perf_counter() - start) * 1000
        if code == 202:
            ids.append(event_id)
            response_ms.append(elapsed)
        else:
            print(f"request {i}: {code} {text}")
        time.sleep(0.5)

    time.sleep(10)
    processing_ms = []
    for event_id in ids:
        item = ddb.get_item(Key={"event_id": event_id}).get("Item", {})
        if item.get("status") == "PROCESSED":
            delta = datetime.fromisoformat(item["processed_at"]) - datetime.fromisoformat(item["received_at"])
            processing_ms.append(delta.total_seconds() * 1000)

    print(f"sent={SAMPLES} accepted={len(ids)} processed={len(processing_ms)}")
    if response_ms:
        summary("response", response_ms)
    if processing_ms:
        summary("processing", processing_ms)


if __name__ == "__main__":
    main()
