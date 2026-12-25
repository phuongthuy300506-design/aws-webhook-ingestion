import concurrent.futures
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request
import uuid

import boto3

REGION = os.environ.get("AWS_REGION", "us-east-1")
API_URL = os.environ.get("API_URL", "https://aaevrfc8cd.execute-api.us-east-1.amazonaws.com").rstrip("/")
SECRET_ID = os.environ.get("SECRET_ID", "webhook/shared-secret")
DDB_TABLE = os.environ.get("DDB_TABLE", "WebhookEvents")

sm_client = boto3.client("secretsmanager", region_name=REGION)
ddb = boto3.resource("dynamodb", region_name=REGION).Table(DDB_TABLE)


def _pick_source_secret(data: dict, source: str) -> str:
    keys = (f"{source}_webhook_secret", f"{source}_secret", source, "webhook_secret", "shared_secret", "hmac_secret", "secret")
    found = next((str(data[k]) for k in keys if data.get(k)), "")
    if found:
        return found
    return next((str(v) for k, v in data.items() if k not in ("replay_token", "admin_token") and v), "")


def load_secrets() -> tuple[str, str, str]:
    raw = sm_client.get_secret_value(SecretId=SECRET_ID)["SecretString"]
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            gh = _pick_source_secret(data, "github")
            pay = _pick_source_secret(data, "payment")
            rt = next((str(data[k]) for k in ("replay_token", "admin_token") if data.get(k)), "")
            return gh, pay, rt
    except json.JSONDecodeError:
        pass
    return raw, raw, ""


def send_request(path: str, raw_body: bytes, headers: dict) -> tuple[int, str]:
    req = urllib.request.Request(f"{API_URL}{path}", data=raw_body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8")


def sign(secret: str, raw_body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def main():
    gh_secret, pay_secret, replay_token = load_secrets()
    assert gh_secret, "Missing github webhook secret in Secrets Manager"
    assert pay_secret, "Missing payment webhook secret in Secrets Manager"
    assert replay_token, "Missing replay_token in Secrets Manager"

    # 1a. Valid GitHub webhook (202)
    delivery_id = str(uuid.uuid4())
    body_ok = json.dumps({"repo": "webhook-sandbox-test", "event": "w3-security-check"}).encode("utf-8")
    headers_ok = {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": sign(gh_secret, body_ok),
        "X-GitHub-Event": "push",
        "X-GitHub-Delivery": delivery_id,
    }
    code, text = send_request("/webhook/github", body_ok, headers_ok)
    print(f"[TEST 1a] Valid GitHub webhook -> {code} {text}")

    # 1b. Valid Sandbox Payment webhook (202)
    pay_id = str(uuid.uuid4())
    body_pay = json.dumps({"order_id": "sandbox-ord-001", "amount": 150000, "currency": "VND", "sandbox": True}).encode("utf-8")
    code, text = send_request("/webhook/payment", body_pay, {
        "Content-Type": "application/json",
        "X-Webhook-Signature": sign(pay_secret, body_pay),
        "X-Event-Type": "payment.succeeded",
        "X-Event-Id": pay_id,
    })
    print(f"[TEST 1b] Sandbox Payment      -> {code} {text}")

    # 2. Duplicate X-GitHub-Delivery (200 Idempotency)
    code, text = send_request("/webhook/github", body_ok, headers_ok)
    print(f"[TEST 2]  Duplicate delivery   -> {code} {text}")

    # 3. Invalid HMAC signature (401)
    code, text = send_request("/webhook/github", body_ok, {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": "sha256=deadbeef",
        "X-GitHub-Event": "push",
    })
    print(f"[TEST 3]  Invalid signature    -> {code} {text}")

    # 4a. Unsupported source (400)
    code, text = send_request("/webhook/unknown", body_ok, headers_ok)
    print(f"[TEST 4a] Unsupported source   -> {code} {text}")

    # 4b. Malformed JSON with valid HMAC (400)
    bad_json = b"{not-valid-json"
    code, text = send_request("/webhook/github", bad_json, {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": sign(gh_secret, bad_json),
        "X-GitHub-Event": "push",
    })
    print(f"[TEST 4b] Malformed JSON       -> {code} {text}")

    # 5. Replay without token (401)
    code, text = send_request(f"/replay/{delivery_id}", b"", {"Content-Type": "application/json"})
    print(f"[TEST 5]  Replay no token      -> {code} {text}")

    # 6. Burst test for API Gateway Throttling (429) using invalid signature so DB/SQS stay clean
    def burst_call(_):
        c, _ = send_request("/webhook/github", b'{"burst":true}', {
            "Content-Type": "application/json",
            "X-Hub-Signature-256": "sha256=deadbeef",
        })
        return c

    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as pool:
        burst_codes = list(pool.map(burst_call, range(25)))
    counts = {c: burst_codes.count(c) for c in sorted(set(burst_codes))}
    print(f"[TEST 6]  Throttling burst 25  -> status counts: {counts}")
    time.sleep(2)

    # 7. DLQ + Alarm + Authorized Replay flow
    fail_id = str(uuid.uuid4())
    body_fail = json.dumps({"order_id": "w3-dlq-alarm-test", "simulate_fail": True}).encode("utf-8")
    code, text = send_request("/webhook/github", body_fail, {
        "Content-Type": "application/json",
        "X-Hub-Signature-256": sign(gh_secret, body_fail),
        "X-GitHub-Event": "order.failed",
        "X-GitHub-Delivery": fail_id,
    })
    print(f"[TEST 7a] Trigger DLQ event    -> {code} {text}")
    print("Waiting 75s for 3 SQS retries -> DLQ & CloudWatch Alarm...")
    time.sleep(75)

    item_fail = ddb.get_item(Key={"event_id": fail_id}).get("Item", {})
    print(f"[TEST 7b] DynamoDB after DLQ   -> status={item_fail.get('status')} error={item_fail.get('error_message')}")

    code, text = send_request(f"/replay/{fail_id}?fix=true", b"", {
        "Content-Type": "application/json",
        "X-Replay-Token": replay_token,
    })
    print(f"[TEST 7c] Authorized Replay    -> {code} {text}")
    time.sleep(5)

    item_ok = ddb.get_item(Key={"event_id": fail_id}).get("Item", {})
    print(f"[TEST 7d] DynamoDB replayed    -> status={item_ok.get('status')} replay_count={int(item_ok.get('replay_count', 0))}")


if __name__ == "__main__":
    main()
