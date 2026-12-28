# BÁO CÁO TUẦN 3 (19/12/2026 – 25/12/2026)

- **Đề tài:** Webhook Ingestion Service with Signature Verification and Queuing (Group: Serverless)
- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **AWS Account ID:** `3210-2832-3624` | **Region:** `us-east-1`

---

## 1. ĐÃ LÀM ĐƯỢC NHỮNG GÌ TRONG TUẦN 3

Bám sát đề cương Tuần 3 (*integration, security, monitoring (CloudWatch), automation/IaC*) và góp ý của **GVHD Huỳnh Xuân Phụng** từ Tuần 2:

1. **Tích hợp dịch vụ bên ngoài thực tế (Sandbox Integration):**
   - Tạo **GitHub Test Repository** (`tailoi1606-alt/webhook-sandbox-test`), cấu hình Webhook thật trỏ về `https://aaevrfc8cd.execute-api.us-east-1.amazonaws.com/webhook/github` với `Content-Type: application/json` và secret khớp `github_webhook_secret` trong AWS Secrets Manager. Kiểm chứng cả 2 sự kiện thật (`ping` và `push`) đều trả `202 Accepted` và lưu `PROCESSED` trong DynamoDB `WebhookEvents`.
   - Kiểm thử thêm luồng **Sandbox Payment Gateway** tại endpoint `POST /webhook/payment` sử dụng header `X-Webhook-Signature`, `X-Event-Type: payment.succeeded`, `X-Event-Id` → trả `202 Accepted` và xử lý `PROCESSED`.

2. **Tăng cường Bảo mật & Idempotency (Security):**
   - **API Gateway Throttling (Rate Limiting):** Bật giới hạn tốc độ trên stage `$default` của `webhook-ingestion-api` (`aaevrfc8cd`) với **`Rate limit = 5 req/s`**, **`Burst limit = 5`**; bắn burst test 25 request đồng thời ghi nhận API Gateway chặn ngay bằng **`429 Too Many Requests`** (`{401: 11, 429: 14}`).
   - **Khóa route nội bộ `POST /replay/{event_id}`:** Bổ sung kiểm tra token quản trị (`X-Replay-Token` so sánh `hmac.compare_digest` với `replay_token` trong Secrets Manager); gọi không có token trả `401 Unauthorized`, có token hợp lệ trả `200 OK` và giữ nguyên payload gốc trong DynamoDB.
   - **Chống trùng lặp (Idempotency) & Kiểm soát đầu vào (`webhook-ingest-fn`):** Thêm `ConditionExpression="attribute_not_exists(event_id)"` khi `put_item` vào `WebhookEvents` (gửi trùng `X-GitHub-Delivery` trả `200 Duplicate event ignored`, không đẩy lặp vào SQS); giới hạn `ALLOWED_SOURCES = {"github", "payment"}`, kiểm tra payload JSON object `<= 256 KB` (vi phạm trả `400 Bad Request`) và đặt TTL cache secret `300s`.

3. **Giám sát & Cảnh báo với Amazon CloudWatch (Monitoring):**
   - Tạo **CloudWatch Dashboard** tên `webhook-ingestion-dashboard` gồm 4 biểu đồ theo dõi: API Gateway (`Count`, `4xx`, `5xx`), SQS + DLQ (`NumberOfMessagesSent`, `ApproximateNumberOfMessagesVisible`), và 3 hàm Lambda (`Invocations`, `Errors`, `Duration`).
   - Tạo **2 CloudWatch Alarms**: `webhook-dlq-not-empty` (`ApproximateNumberOfMessagesVisible >= 1` trên `webhook-events-dlq`) và `webhook-lambda-errors` (`Errors >= 1` trên `webhook-processor-fn`). Khi test `simulate_fail: true`, alarm `webhook-dlq-not-empty` chuyển sang trạng thái **`ALARM` (`In alarm`)**.

4. **Tự động hóa bằng Infrastructure as Code (IaC) & Kiểm toán Tagging / `LabRole`:**
   - Hoàn thiện template **`iac/template.yaml`** (CloudFormation thuần tương thích `LabRole`, S3 `webhook-ingestion-artifacts-24110058`, không tạo IAM User/Role mới) và **`iac/cloudwatch-dashboard.json`**.
   - Chạy `aws cloudformation validate-template` thành công và deploy kiểm chứng stack thử nghiệm **`w3test-webhook-stack`** đạt trạng thái **`CREATE_COMPLETE`**, sau đó chạy `delete-stack` dọn sạch stack thử nghiệm để giữ gọn ngân sách Learner Lab.
   - Bổ sung Tag `Project=webhook-ingestion`, `Owner=le-phuong-thuy` cho `webhook-ingest-fn`, `webhook-replay-fn` và 2 CloudWatch Alarms; xác nhận toàn bộ 9 tài nguyên chính và 3 hàm Lambda đều dùng `LabRole`.

---

## 2. NGUYÊN VĂN OUTPUT KIỂM THỬ, CLOUDWATCH & AWS CLI

### 2.1. Kết quả chạy script kiểm thử tổng hợp (`tests/test_week3_security.py`) trên CloudShell
```text
aws-webhook-ingestion $ python3 tests/test_week3_security.py
[TEST 1a] Valid GitHub webhook -> 202 {"message": "Webhook accepted", "event_id": "f22cbb99-2f91-4ad7-bfb0-024a7cbe9c41"}
[TEST 1b] Sandbox Payment      -> 202 {"message": "Webhook accepted", "event_id": "27cd2f9f-101e-43ed-a883-afafb8d0fefd"}
[TEST 2]  Duplicate delivery   -> 200 {"message": "Duplicate event ignored", "event_id": "f22cbb99-2f91-4ad7-bfb0-024a7cbe9c41", "duplicate": true}
[TEST 3]  Invalid signature    -> 401 {"error": "Invalid signature"}
[TEST 4a] Unsupported source   -> 400 {"error": "Unsupported webhook source: unknown"}
[TEST 4b] Malformed JSON       -> 400 {"error": "Invalid JSON payload"}
[TEST 5]  Replay no token      -> 401 {"error": "Unauthorized replay request"}
[TEST 6]  Throttling burst 25  -> status counts: {401: 11, 429: 14}
[TEST 7a] Trigger DLQ event    -> 202 {"message": "Webhook accepted", "event_id": "a18904da-b46b-421d-9307-c6da0f9b719f"}
Waiting 75s for 3 SQS retries -> DLQ & CloudWatch Alarm...
[TEST 7b] DynamoDB after DLQ   -> status=FAILED error=Simulated processing failure for DLQ test
[TEST 7c] Authorized Replay    -> 200 {"message": "Event replayed to SQS", "event_id": "a18904da-b46b-421d-9307-c6da0f9b719f", "replay_count": 1}
[TEST 7d] DynamoDB replayed    -> status=PROCESSED replay_count=1
```

### 2.2. Nguyên văn CloudWatch Logs (`webhook-ingest-fn` & `webhook-processor-fn`)
```text
=== webhook-ingest-fn ===
[ACCEPTED] event_id=a86e00ae-000f-11f2-9cc8-191a2fbc0eb8 source=github event_type=ping
[ACCEPTED] event_id=18c1fff4-0010-11f2-86a9-866c560236dc source=github event_type=push
[ACCEPTED] event_id=2ef3bd2c-ba0d-44ce-81c2-dcf726990d32 source=github event_type=push
[ACCEPTED] event_id=fadec60f-7eb9-41ae-85ac-6864b9f19af7 source=payment event_type=payment.succeeded
[DUPLICATE] event_id=2ef3bd2c-ba0d-44ce-81c2-dcf726990d32 source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Unsupported source=unknown
[INVALID] Malformed JSON payload for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[ACCEPTED] event_id=ccf1135a-ad1b-4d81-8893-5ec0ef844a84 source=github event_type=order.failed
[ACCEPTED] event_id=f22cbb99-2f91-4ad7-bfb0-024a7cbe9c41 source=github event_type=push
[ACCEPTED] event_id=27cd2f9f-101e-43ed-a883-afafb8d0fefd source=payment event_type=payment.succeeded
[DUPLICATE] event_id=f22cbb99-2f91-4ad7-bfb0-024a7cbe9c41 source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Unsupported source=unknown
[INVALID] Malformed JSON payload for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[REJECTED] Invalid signature for source=github
[ACCEPTED] event_id=a18904da-b46b-421d-9307-c6da0f9b719f source=github event_type=order.failed
=== webhook-processor-fn ===
[PROCESSED] event_id=fadec60f-7eb9-41ae-85ac-6864b9f19af7
[PROCESSED] event_id=ccf1135a-ad1b-4d81-8893-5ec0ef844a84
[PROCESSED] event_id=18c1fff4-0010-11f2-86a9-866c560236dc
[PROCESSED] event_id=a86e00ae-000f-11f2-9cc8-191a2fbc0eb8
[PROCESSED] event_id=2ef3bd2c-ba0d-44ce-81c2-dcf726990d32
[FAILED] msg_id=246e3211-7571-4496-af3f-5cdc48fc67ad event_id=ccf1135a-ad1b-4d81-8893-5ec0ef844a84 err=Simulated processing failure for DLQ test
[FAILED] msg_id=246e3211-7571-4496-af3f-5cdc48fc67ad event_id=ccf1135a-ad1b-4d81-8893-5ec0ef844a84 err=Simulated processing failure for DLQ test
[FAILED] msg_id=246e3211-7571-4496-af3f-5cdc48fc67ad event_id=ccf1135a-ad1b-4d81-8893-5ec0ef844a84 err=Simulated processing failure for DLQ test
[PROCESSED] event_id=f22cbb99-2f91-4ad7-bfb0-024a7cbe9c41
[PROCESSED] event_id=27cd2f9f-101e-43ed-a883-afafb8d0fefd
[FAILED] msg_id=83c49f1c-eb94-48c7-b595-f54493345dff event_id=a18904da-b46b-421d-9307-c6da0f9b719f err=Simulated processing failure for DLQ test
[FAILED] msg_id=83c49f1c-eb94-48c7-b595-f54493345dff event_id=a18904da-b46b-421d-9307-c6da0f9b719f err=Simulated processing failure for DLQ test
[FAILED] msg_id=83c49f1c-eb94-48c7-b595-f54493345dff event_id=a18904da-b46b-421d-9307-c6da0f9b719f err=Simulated processing failure for DLQ test
[PROCESSED] event_id=a18904da-b46b-421d-9307-c6da0f9b719f
```

### 2.3. Nguyên văn trạng thái CloudWatch Alarms (`describe-alarms`)
```text
=== 3. ALARMS ===
-------------------------------------------------------------------------------------------------------------------------------------------
|                                                             DescribeAlarms                                                              |
+------------------------+--------------------------------------------------------------------------------------------------------+-------+
|          Name          |                                                 Reason                                                 | State |
+------------------------+--------------------------------------------------------------------------------------------------------+-------+
|  webhook-dlq-not-empty |  Threshold Crossed: 1 datapoint [1.0 (25/12/26 03:29:00)] was greater than or equal to the threshold (1.0). |  ALARM |
|  webhook-lambda-errors |  Threshold Crossed: no datapoints were received for 1 period and 1 missing datapoint was treated as [NonBreaching]. |  OK    |
+------------------------+--------------------------------------------------------------------------------------------------------+-------+
```

### 2.4. Nguyên văn kiểm toán Tags (`get-resources`), `LabRole` (`list-functions`) & IaC (`describe-stacks`)
```text
=== 4. TAGS & LABROLE ===
---------------------------------------------------------------------------------------------------
|                                          GetResources                                           |
+--------------------------------------------------------------------------+----------------+-------------------+
|                                   ARN                                    |     Owner      |      Project      |
+--------------------------------------------------------------------------+----------------+-------------------+
| arn:aws:dynamodb:us-east-1:321028323624:table/WebhookEvents            | le-phuong-thuy | webhook-ingestion |
| arn:aws:cloudwatch:us-east-1:321028323624:alarm:webhook-lambda-errors    | le-phuong-thuy | webhook-ingestion |
| arn:aws:lambda:us-east-1:321028323624:function:webhook-ingest-fn         | le-phuong-thuy | webhook-ingestion |
| arn:aws:sqs:us-east-1:321028323624:webhook-events-queue                  | le-phuong-thuy | webhook-ingestion |
| arn:aws:cloudwatch:us-east-1:321028323624:alarm:webhook-dlq-not-empty    | le-phuong-thuy | webhook-ingestion |
| arn:aws:sqs:us-east-1:321028323624:webhook-events-dlq                    | le-phuong-thuy | webhook-ingestion |
| arn:aws:lambda:us-east-1:321028323624:function:webhook-processor-fn      | le-phuong-thuy | webhook-ingestion |
| arn:aws:lambda:us-east-1:321028323624:function:webhook-replay-fn         | le-phuong-thuy | webhook-ingestion |
| arn:aws:s3:::webhook-ingestion-artifacts-24110058                        | le-phuong-thuy | webhook-ingestion |
+--------------------------------------------------------------------------+----------------+-------------------+

-------------------------------------------------------------------
|                          ListFunctions                          |
+----------------------+------------------------------------------+
|         Name         |                   Role                   |
+----------------------+------------------------------------------+
| webhook-processor-fn | arn:aws:iam::321028323624:role/LabRole   |
| webhook-ingest-fn    | arn:aws:iam::321028323624:role/LabRole   |
| webhook-replay-fn    | arn:aws:iam::321028323624:role/LabRole   |
+----------------------+------------------------------------------+
```

```text
aws-webhook-ingestion $ aws cloudformation describe-stacks --region us-east-1 --stack-name w3test-webhook-stack --query "Stacks[0].{StackName:StackName, Status:StackStatus, Outputs:Outputs}" --output json
{
    "StackName": "w3test-webhook-stack",
    "Status": "CREATE_COMPLETE",
    "Outputs": [
        {
            "OutputKey": "ApiInvokeUrl",
            "OutputValue": "https://g1mfvezclc.execute-api.us-east-1.amazonaws.com",
            "Description": "Invoke URL of HTTP API Gateway"
        },
        {
            "OutputKey": "DlqUrl",
            "OutputValue": "https://sqs.us-east-1.amazonaws.com/321028323624/w3test-webhook-events-dlq"
        },
        {
            "OutputKey": "DynamoDBTableName",
            "OutputValue": "w3test-WebhookEvents"
        },
        {
            "OutputKey": "QueueUrl",
            "OutputValue": "https://sqs.us-east-1.amazonaws.com/321028323624/w3test-webhook-events-queue"
        }
    ]
}
```

---

## 3. LIÊN KẾT GITHUB CHỨNG MINH VÀ MÃ COMMIT TUẦN 3

### 3.1. Các liên kết Commit nộp bài Tuần 3:
- **Các commit của `24110276` (`tailoi1606-alt`) — Vá bảo mật Lambda, Script Test, IaC (`iac/`):**
  - Cập nhật `src/ingest/lambda_function.py` (`0a19fcc`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/0a19fcc
  - Cập nhật `src/replay/lambda_function.py` (`f0cb9a5`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/f0cb9a5
  - Thêm script kiểm thử `tests/test_week3_security.py` (`0cfa749`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/0cfa749
  - Thêm template IaC `iac/template.yaml` (`a31b07b`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/a31b07b
  - Thêm cấu hình `iac/cloudwatch-dashboard.json` (`485d5fa`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/485d5fa
- **Các commit của `24110058` (`phuongthuy300506-design`) — 8 ảnh `evidence/w3/` & Tài liệu:**
  - 8 ảnh minh chứng Tuần 3 `evidence/w3/01..08.png` (`42356bf`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/42356bf
  - Báo cáo Tuần 3 `docs/week3-report-portal.md` (`7c177e1`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/7c177e1
  - Worklog Tuần 3 `docs/week3-worklog.md` (`12a72db`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/12a72db
  - Cập nhật `README.md` (`57c1d2c`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/57c1d2c
- **Lịch sử toàn bộ commit trên nhánh `main`:**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commits/main

### 3.2. Danh mục 8 ảnh minh chứng & các file mã nguồn / IaC Tuần 3 trên GitHub:

| STT | Tên file | Mô tả nội dung kiểm chứng | Đường dẫn trên GitHub |
|---|---|---|---|
| **01** | `01-apigw-throttling.png` | API Gateway `aaevrfc8cd` stage `$default` bật Throttling `Burst=5`, `Rate=5` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/01-apigw-throttling.png |
| **02** | `02-github-webhook-delivery.png` | GitHub Test Repo (`webhook-sandbox-test`) bắn `push` thật nhận tick xanh `202` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/02-github-webhook-delivery.png |
| **03** | `03-github-dynamodb-logs.png` | Bảng `WebhookEvents` ghi nhận đủ sự kiện GitHub `ping`/`push`, `payment`, Replay `PROCESSED` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/03-github-dynamodb-logs.png |
| **04** | `04-security-tests-cli.png` | Kết quả chạy `tests/test_week3_security.py` trên CloudShell (`202`, `200 duplicate`, `401`, `400`, `429`, `DLQ`, `Replay`) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/04-security-tests-cli.png |
| **05** | `05-cloudwatch-dashboard.png` | Dashboard `webhook-ingestion-dashboard` hiển thị đủ 4 biểu đồ API Gateway, SQS/DLQ, Lambda | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/05-cloudwatch-dashboard.png |
| **06** | `06-cloudwatch-alarms.png` | CloudWatch Alarms hiển thị `webhook-dlq-not-empty` ở trạng thái đỏ `In alarm` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/06-cloudwatch-alarms.png |
| **07** | `07-iac-validate-deploy.png` | Kiểm tra & deploy stack IaC thử nghiệm `w3test-webhook-stack` (`CREATE_COMPLETE`) dùng `LabRole` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/07-iac-validate-deploy.png |
| **08** | `08-tags-and-labrole-audit.png` | CloudShell CLI xác nhận đủ 9 tài nguyên gắn Tag và 3 hàm Lambda dùng `LabRole` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/08-tags-and-labrole-audit.png |
| **09** | `iac/template.yaml` | Template CloudFormation triển khai toàn bộ hạ tầng trên Learner Lab (`LabRole`) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/iac/template.yaml |
| **10** | `iac/cloudwatch-dashboard.json` | Cấu hình JSON của CloudWatch Dashboard `webhook-ingestion-dashboard` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/iac/cloudwatch-dashboard.json |
| **11** | `tests/test_week3_security.py` | Script kiểm thử tích hợp Sandbox Payment, bảo mật, throttling và DLQ/Replay | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/tests/test_week3_security.py |

---

## 4. BẢNG PHÂN CÔNG NHIỆM VỤ & SỐ GIỜ THỰC HIỆN TUẦN 3

| MSSV | Vai trò | Nhiệm vụ chính phụ trách trong Tuần 3 | Tổng số giờ |
|---|---|---|---|
| **`24110276`** *(Trưởng nhóm)* | Security Hardening, GitHub Webhook, IaC & Docs | Nâng cấp `src/ingest/` & `src/replay/` (idempotency, `X-Replay-Token`, validate JSON/`source`), viết `tests/test_week3_security.py`, viết `iac/template.yaml` & `iac/cloudwatch-dashboard.json`; tạo GitHub Test Repo Webhook thật; vận hành CloudShell xử lý lỗi SQS Trigger/Tags/CLI & test deploy IaC; hoàn thiện `docs/week3-*`, `README.md` và nộp ảnh `02, 04, 07, 08` | **10.0 giờ** |
| **`24110058`** | AWS Console Verification & Monitoring Evidence | Chuẩn hóa cấu trúc `webhook/shared-secret` (`replay_token`, `payment_webhook_secret`), kiểm tra Throttling stage `$default` trên API Gateway (`5/5`), đối soát dữ liệu `WebhookEvents`, theo dõi Dashboard & Alarm `In alarm` trên CloudWatch Console; chuẩn hóa & commit 4 ảnh Console (`01, 03, 05, 06`) | **8.5 giờ** |

*(Chi tiết nhật ký từng ngày và khai báo AI Usage Declaration được lưu đầy đủ tại [docs/week3-worklog.md](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/docs/week3-worklog.md).)*

---

## 5. KẾ HOẠCH TUẦN CUỐI (TUẦN 4: 26/12/2026 – 01/01/2027)

Bám sát đề cương *"Week 4: overall testing, cost optimization, resource cleanup, and writing the report and demo"*:
1. **Kiểm thử tổng thể & thu thập số liệu Research:** Chạy thử nghiệm tải & đo đạc độ trễ, đối chiếu cơ chế deduplication (`attribute_not_exists`) so sánh với hướng mở rộng SQS FIFO / EventBridge.
2. **Tối ưu & Thống kê chi phí cuối kỳ:** Kiểm tra AWS Billing / Cost Explorer, ghi nhận tổng chi phí toàn đợt học.
3. **Dọn dẹp tài nguyên (Resource Cleanup):** Xóa sạch toàn bộ tài nguyên (API Gateway, 3 Lambda, CloudWatch, SQS+DLQ, S3, DynamoDB, Secrets Manager) và chạy `get-resources` chứng minh tài khoản sạch hoàn toàn.
4. **Hoàn thiện Báo cáo tổng kết & Quay Video Demo (≤ 10 phút):** Tổng hợp báo cáo cuối kỳ (kèm đề tài lớn Phase 2/3/Research, sơ đồ kiến trúc, worklog 4 tuần, AI disclosure) và quay video demo đầy đủ Account ID, Region, thời gian.
