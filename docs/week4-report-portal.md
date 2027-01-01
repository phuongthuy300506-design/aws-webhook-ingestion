# BÁO CÁO TUẦN 4 – TỔNG KẾT (26/12/2026 – 01/01/2027)

- **Đề tài:** Webhook Ingestion Service with Signature Verification and Queuing (Group: Serverless)
- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **AWS Account ID:** `3210-2832-3624` | **Region:** `us-east-1`
- **Video demo (≤ 10 phút):** https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing
- **Báo cáo cuối kì (Word, cùng thư mục Drive):** [`Bao_cao_AWS_Webhook_Ingestion_cuoi_ki.docx`](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing)

---

## 1. ĐÃ LÀM ĐƯỢC NHỮNG GÌ TRONG TUẦN 4

Bám sát đề cương *"Week 4: overall testing, cost optimization, resource cleanup, and writing the report and demo"* và góp ý Tuần 3 của **GVHD Huỳnh Xuân Phụng**:

1. **Xử lý góp ý Tuần 3:**
   - Bổ sung nguyên văn output còn thiếu của Tuần 3 (mục 2.1 – 2.3 dưới đây, và `docs/week3-report-portal.md`, commit `beae3eb`).
   - Mã commit còn trống ở báo cáo Tuần 3: tài liệu là `7c177e1`, `12a72db`, `57c1d2c`; bộ 8 ảnh là `42356bf`.
   - Đưa `cloudwatch-dashboard.json` về đúng thư mục `iac/` (tên cũ dư dấu cách): commit `8407789`.

2. **Kiểm thử tổng thể (Overall testing):**
   - Chạy lại `tests/test_week3_security.py` trên hệ thống chính ngày 28/12 (08:50:55 UTC): đạt cả 7 nhóm kịch bản. Burst 25 request trả `{401: 12, 429: 13}`; event lỗi chuyển `FAILED`, sau khi replay thành `PROCESSED` với `replay_count=1`.
   - GitHub test repo `webhook-sandbox-test` gửi `push` thật: trả `202`, `event_id` = `361c26f6-029f-11f2-887e-2f0030c33e72` (trùng Delivery ID của GitHub), trạng thái `PROCESSED` trong `WebhookEvents`.
   - Đo độ trễ với 20 webhook tuần tự bằng `tests/measure_latency.py`: 20/20 được nhận và xử lý; phản hồi median 90 ms, p95 142 ms; xử lý median 44 ms, p95 109 ms.
   - Triển khai lại hệ thống từ `iac/template.yaml` (stack `w3test-webhook-stack`): `CREATE_COMPLETE`, sau đó đã xóa stack.

3. **Giám sát:** trạng thái Dashboard và alarm `webhook-dlq-not-empty` trong lúc kiểm thử: Dashboard `webhook-ingestion-dashboard` có số liệu; `webhook-dlq-not-empty` ở trạng thái `ALARM` do DLQ còn message, `webhook-lambda-errors` ở trạng thái `OK`.

4. **Tối ưu & thống kê chi phí:** thời hạn lưu CloudWatch Logs của 3 Lambda: 14 ngày. Chi phí trước khi dọn dẹp (28/12): $0.5 / $50. Tổng chi phí cuối đợt sau dọn dẹp: $1 / $50 (01/01/2027 10:45).

5. **Dọn dẹp tài nguyên:** kết quả `get-resources` sau khi xóa: `[]` (01/01/2027 03:42:08 UTC). Secret `webhook/shared-secret` ở trạng thái chờ xóa, tự xóa hẳn ngày 08/01/2027.

6. **Demo:** video 9 phút 21 giây, thể hiện Account ID, Region và thời gian.

---

## 2. NGUYÊN VĂN OUTPUT

### A. Bổ sung cho Tuần 3 (theo góp ý GVHD)

#### 2.1. Output `tests/test_week3_security.py` ngày 25/12/2026
*Chép lại từ ảnh [`evidence/w3/04-security-tests-cli.png`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/04-security-tests-cli.png).*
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

#### 2.2. CloudWatch Logs `webhook-ingest-fn` & `webhook-processor-fn` ngày 25/12/2026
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

#### 2.3. Output `describe-stacks` của `w3test-webhook-stack` ngày 25/12/2026
*Chép lại từ ảnh [`evidence/w3/07-iac-validate-deploy.png`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w3/07-iac-validate-deploy.png).*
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

### B. Output Tuần 4

#### 2.4. Kiểm thử tổng thể (`final-test.txt`)
```text
Mon Dec 28 08:50:55 AM UTC 2026
321028323624
[TEST 1a] Valid GitHub webhook -> 202 {"message": "Webhook accepted", "event_id": "48501d1a-798e-41aa-8d1b-a83379bd05bc"}
[TEST 1b] Sandbox Payment      -> 202 {"message": "Webhook accepted", "event_id": "9eae3005-02ca-4fc6-9c51-ff22bc6c6664"}
[TEST 2]  Duplicate delivery   -> 200 {"message": "Duplicate event ignored", "event_id": "48501d1a-798e-41aa-8d1b-a83379bd05bc", "duplicate": true}
[TEST 3]  Invalid signature    -> 401 {"error": "Invalid signature"}
[TEST 4a] Unsupported source   -> 400 {"error": "Unsupported webhook source: unknown"}
[TEST 4b] Malformed JSON       -> 400 {"error": "Invalid JSON payload"}
[TEST 5]  Replay no token      -> 401 {"error": "Unauthorized replay request"}
[TEST 6]  Throttling burst 25  -> status counts: {401: 12, 429: 13}
[TEST 7a] Trigger DLQ event    -> 202 {"message": "Webhook accepted", "event_id": "e5f5625f-245c-40e3-bd0a-2e77ebf1a3f9"}
Waiting 75s for 3 SQS retries -> DLQ & CloudWatch Alarm...
[TEST 7b] DynamoDB after DLQ   -> status=FAILED error=Simulated processing failure for DLQ test
[TEST 7c] Authorized Replay    -> 200 {"message": "Event replayed to SQS", "event_id": "e5f5625f-245c-40e3-bd0a-2e77ebf1a3f9", "replay_count": 1}
[TEST 7d] DynamoDB replayed    -> status=PROCESSED replay_count=1
```

#### 2.5. Đo độ trễ (`latency.txt`)
```text
sent=20 accepted=20 processed=20
response    n=20 min=60 median=90 p95=142 max=699 (ms)
processing  n=20 min=21 median=44 p95=109 max=461 (ms)
```

#### 2.6. Triển khai lại bằng CloudFormation (`describe-stacks.txt`)
```text
{
    "StackName": "w3test-webhook-stack",
    "Status": "CREATE_COMPLETE",
    "Outputs": [
        {
            "OutputKey": "ApiInvokeUrl",
            "OutputValue": "https://lwcsffit6j.execute-api.us-east-1.amazonaws.com",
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

#### 2.7. CloudWatch Alarms (`alarms.txt`)
```text
----------------------------------------------------------------------------------------------------------------------------------------------------------
|                                                                     DescribeAlarms                                                                     |
+-----------------------+-----------------------------------------------------------------------------------------------------------------------+--------+
|         Name          |                                                        Reason                                                         | State  |
+-----------------------+-----------------------------------------------------------------------------------------------------------------------+--------+
|  webhook-dlq-not-empty|  Threshold Crossed: 1 datapoint [1.0 (26/12/26 16:53:00)] was greater than or equal to the threshold (1.0).           |  ALARM |
|  webhook-lambda-errors|  Threshold Crossed: no datapoints were received for 1 period and 1 missing datapoint was treated as [NonBreaching].   |  OK    |
+-----------------------+-----------------------------------------------------------------------------------------------------------------------+--------+
```

#### 2.8. Thời hạn lưu log (`cost-optimization.txt`)
```text
----------------------------------------------
|              DescribeLogGroups             |
+------+-------------------------------------+
| Days |                Name                 |
+------+-------------------------------------+
|  14  |  /aws/lambda/webhook-ingest-fn      |
|  14  |  /aws/lambda/webhook-processor-fn   |
|  14  |  /aws/lambda/webhook-replay-fn      |
+------+-------------------------------------+
```

#### 2.9. `get-resources` sau khi dọn dẹp (`get-resources-empty.txt`)
```text
[]
```

---

## 3. CHI PHÍ

### 3.1. Tổng chi phí cuối đợt
| Nguồn số liệu | Ngày xem | Đã dùng / Ngân sách (USD) | Minh chứng |
|---|---|---|---|
| Trang Learner Lab (trước khi dọn dẹp) | 28/12/2026 16:12 | $0.5 / $50 | `evidence/w4/06-final-cost.jpg` |
| Trang Learner Lab (sau khi dọn dẹp) | 01/01/2027 10:45 | $1 / $50 | `evidence/w4/09-final-cost-after-cleanup.png` |

*(Số liệu trên trang Learner Lab cập nhật chậm khoảng 8–12 giờ.)*

### 3.2. Các biện pháp tối ưu
| Biện pháp | Tác dụng | Thực hiện |
|---|---|---|
| Kiến trúc serverless, không dùng EC2/EBS | Không trả tiền máy chủ nhàn rỗi | Tuần 1 |
| DynamoDB `On-demand` | Trả theo số request thực tế | Tuần 1 |
| Gộp khóa HMAC và `replay_token` vào 1 secret | Trả phí 1 secret (`$0.40/tháng`) thay vì nhiều secret | Tuần 1, 3 |
| Throttling API Gateway 5 req/s | Chặn flood trước khi phát sinh lượt gọi Lambda | Tuần 3 |
| Xóa stack thử `w3test` sau khi kiểm chứng | Không giữ tài nguyên trùng lặp | Tuần 3, 4 |
| Thời hạn lưu CloudWatch Logs 14 ngày | Log không tích lũy vô hạn | Tuần 4 |

---

## 4. LIÊN KẾT GITHUB CHỨNG MINH VÀ MÃ COMMIT TUẦN 4

### 4.1. Các liên kết Commit nộp bài Tuần 4
- **Commit của `24110276` (`tailoi1606-alt`):**
  - Sửa thư mục `iac/` (`8407789`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/8407789
  - Ảnh kiểm thử, webhook GitHub thật, triển khai lại CloudFormation `01, 02a, 02b, 03` (`5fc089d`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/5fc089d
  - Output `final-test.txt`, `latency.txt`, `describe-stacks.txt` (`821e601`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/821e601
  - Script đo độ trễ `tests/measure_latency.py` (`2725d76`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/2725d76
  - Sơ đồ kiến trúc v2 (`abb1f0c`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/abb1f0c
  - Báo cáo cuối kì bản Word: [`Bao_cao_AWS_Webhook_Ingestion_cuoi_ki.docx`](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing)
  - Báo cáo tổng kết Tuần 4 (lịch sử commit của file): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commits/main/docs/week4-report-portal.md
- **Commit của `24110058` (`phuongthuy300506-design`):**
  - Sửa báo cáo Tuần 3 (`beae3eb`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/beae3eb
  - Ảnh giám sát, tối ưu và chi phí `04a, 04b, 05, 06` (`81a3917`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/81a3917
  - Output `alarms.txt`, `cost-optimization.txt`, `week3-logs.txt` (`ae27bbb`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/ae27bbb
  - Ảnh và output dọn dẹp `07`, `08`, `09` (`1d2e2a0`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/1d2e2a0
  - Ảnh bổ sung cho báo cáo cuối kì `10` – `15` (`6540a64`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/6540a64
  - Worklog Tuần 4 (lịch sử commit của file): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commits/main/docs/week4-worklog.md
  - README (lịch sử commit của file): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commits/main/README.md
- **Lịch sử toàn bộ commit trên nhánh `main`:**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commits/main

### 4.2. Danh mục minh chứng Tuần 4 (`evidence/w4/`)
Thư mục: https://github.com/phuongthuy300506-design/aws-webhook-ingestion/tree/main/evidence/w4

| STT | Tên file | Nội dung kiểm chứng |
|---|---|---|
| **01** | `01-final-test.png` | Kiểm thử tổng thể trên CloudShell |
| **02** | `02a-github-delivery.jpg`, `02b-dynamodb.jpg` | GitHub gửi `push` thật và bản ghi tương ứng trong `WebhookEvents` |
| **03** | `03-iac-redeploy.jpg` | Stack triển khai lại từ `iac/template.yaml` |
| **04** | `04a-alarms.png`, `04b-dashboard.png` | Alarm và Dashboard khi kiểm thử |
| **05** | `05-cost-optimization.png` | Thời hạn lưu log của 3 Lambda |
| **06** | `06-final-cost.jpg` | Chi phí trước khi dọn dẹp (28/12) |
| **07** | `07-cleanup.png` | Xóa tài nguyên |
| **08** | `08-get-resources-empty.png`, `get-resources-empty.txt` | `get-resources` sau khi xóa |
| **09** | `09-final-cost-after-cleanup.png` | Chi phí sau khi dọn dẹp |
| **10** | `10-secret-tags.png` | Tag `Project`, `Owner` của secret (hình 4.4 trong báo cáo Word) |
| **11** | `11-sqs-redrive.png` | Cấu hình redrive, `maxReceiveCount = 3` (hình 4.6) |
| **12** | `12-s3-block-public-access.png` | S3 bật Block Public Access (hình 4.7) |
| **13** | `13-latency-output.png` | Kết quả đo độ trễ (hình 6.4) |
| **14** | `14-dlq-alarm-history.png` | Lịch sử alarm DLQ (hình 6.8) |
| **15** | `15-resources-before-cleanup.png` | Tài nguyên theo tag trước khi dọn dẹp (hình 7.2) |

*(Ảnh 10 – 15 là ảnh đã cắt, trích từ báo cáo cuối kì bản Word.)*

---

## 5. BẢNG PHÂN CÔNG NHIỆM VỤ & SỐ GIỜ THỰC HIỆN

### 5.1. Tuần 4
| MSSV | Vai trò | Nhiệm vụ chính phụ trách trong Tuần 4 | Tổng số giờ |
|---|---|---|---|
| **`24110276`** *(Trưởng nhóm)* | Testing, IaC & GitHub Integration | Sửa thư mục `iac/`; kiểm thử tổng thể, đo độ trễ; webhook GitHub thật; triển khai lại CloudFormation; sơ đồ kiến trúc v2; demo phần webhook thật, kiểm thử, giám sát, chi phí; hoàn thiện báo cáo cuối kì | **10.1 giờ** |
| **`24110058`** | Monitoring, Cost & Cleanup | Lấy log và sửa báo cáo Tuần 3; đối soát giám sát; tối ưu và thống kê chi phí; kiểm tra cấu hình AWS trước demo; demo phần kiến trúc, tài nguyên AWS, IaC; dọn dẹp tài nguyên; hoàn thiện worklog Tuần 4; cập nhật README | **9.5 giờ** |

### 5.2. Tổng hợp 4 tuần
| MSSV | Tuần 1 | Tuần 2 | Tuần 3 | Tuần 4 | Tổng |
|---|---|---|---|---|---|
| **`24110276`** | 9.0 | 9.5 | 10.0 | 10.1 | 38.6 |
| **`24110058`** | 9.0 | 9.0 | 8.5 | 9.5 | 36.0 |

*(Nhật ký từng ngày và AI Usage Declaration: [docs/week4-worklog.md](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/docs/week4-worklog.md).)*

---

## 6. TỔNG KẾT ĐỀ TÀI (PHASE 1)

### 6.1. Đối chiếu sản phẩm dự kiến
| Yêu cầu đề tài | Thành phần đã triển khai | Minh chứng |
|---|---|---|
| Webhook-receiving API | HTTP API `webhook-ingestion-api`, route `POST /webhook/{source}`, throttling 5/5 | `w2/02`, `w3/01` |
| Lambda signature verification (secret in Secrets Manager) | `webhook-ingest-fn`: HMAC-SHA256, `hmac.compare_digest`, secret `webhook/shared-secret` | `w2/01`, `w3/04` |
| SQS + DLQ | `webhook-events-queue` (`maxReceiveCount = 3`) → `webhook-events-dlq` | `w1/04`, `w2/07` |
| Processing consumer | `webhook-processor-fn`, SQS trigger, `ReportBatchItemFailures` | `w2/03`, `w3/08` |
| Event logging and replay | DynamoDB `WebhookEvents`; `webhook-replay-fn` bảo vệ bằng `X-Replay-Token` | `w2/06`, `w2/08`, `w3/04` |
| Dịch vụ ngoài sandbox | GitHub test repo thật; Payment được giả lập bằng script | `w3/02`, `w3/03` |

### 6.2. Hạn chế
- Dùng SQS Standard nên không đảm bảo thứ tự xử lý event.
- `webhook-ingest-fn` ghi DynamoDB trước rồi mới gửi SQS. Nếu bước gửi SQS lỗi, lần gửi lại cùng `event_id` bị coi là trùng, event nằm ở `QUEUED` và phải replay thủ công.
- Alarm `webhook-lambda-errors` không bật với lỗi mà consumer đã bắt và trả `batchItemFailures`; các lỗi này được theo dõi qua alarm DLQ.
- Alarm chưa gắn hành động gửi thông báo (email/SNS).
- Nguồn Payment mới được giả lập, chưa nối cổng thanh toán sandbox thật.

### 6.3. Hướng phát triển: Enterprise event integration hub
- **Phase 2:** chuyển đổi định dạng và định tuyến event qua Amazon EventBridge, tái sử dụng IaC và mã nguồn Phase 1.
- **Phase 3:** giao diện no-code để cấu hình nguồn, khóa và quy tắc định tuyến.
- **Research:** đảm bảo thứ tự và chống trùng lặp event.
  - *Câu hỏi:* chống trùng ở tầng nào cho kết quả đúng với chi phí và độ trễ thấp nhất?
  - *Phương pháp dự kiến:* gửi cùng một tập event có trùng lặp và đảo thứ tự qua từng phương án trên AWS; đo số event xử lý trùng, số event sai thứ tự, độ trễ p95 và chi phí trên 1.000 event.

So sánh về mặt lý thuyết, chưa đo thực nghiệm:

| Phương án | Chống trùng | Thứ tự |
|---|---|---|
| DynamoDB `attribute_not_exists` + SQS Standard (hiện tại) | Theo `event_id`, trong suốt thời gian bản ghi còn trong bảng | Không đảm bảo |
| SQS FIFO | Theo `MessageDeduplicationId`, trong cửa sổ 5 phút | Đảm bảo trong từng `MessageGroupId` |
| EventBridge | Không có sẵn, consumer phải tự xử lý | Không đảm bảo |
