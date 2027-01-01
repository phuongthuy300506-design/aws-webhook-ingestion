# Webhook Ingestion Service with Signature Verification and Queuing (Serverless)

- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **Môi trường:** AWS Academy Learner Lab | **Account ID:** `3210-2832-3624` | **Region:** `us-east-1`
- **Video demo (9 phút 21 giây):** https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing
- **Báo cáo cuối kì (Word, cùng thư mục Drive):** [`Bao_cao_AWS_Webhook_Ingestion_cuoi_ki.docx`](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing)
- **Báo cáo & worklog Tuần 4:** [`docs/week4-report-portal.md`](docs/week4-report-portal.md) | [`docs/week4-worklog.md`](docs/week4-worklog.md)
- **Trạng thái:** đã hoàn thành và xóa toàn bộ tài nguyên AWS ngày 01/01/2027 (minh chứng: [`evidence/w4`](evidence/w4))

---

## 1. Giới thiệu đề tài

Hệ thống tiếp nhận webhook bất đồng bộ theo kiến trúc **Serverless** trên AWS:
1. Nhận HTTP POST webhook từ dịch vụ bên ngoài (GitHub Test Repo Webhook, Sandbox Payment Gateway) qua **Amazon API Gateway (HTTP API)** có cấu hình **Throttling / Rate Limiting**.
2. Xác thực `source` hợp lệ (`github`, `payment`), kiểm tra payload JSON (≤ 256 KB), xác thực chữ ký **HMAC-SHA256** (`hmac.compare_digest`) trong **AWS Lambda (`webhook-ingest-fn`)** bằng khóa lưu tại **AWS Secrets Manager (`webhook/shared-secret`)**, và chống trùng lặp (`attribute_not_exists(event_id)`).
3. Ghi log sự kiện vào **Amazon DynamoDB (`WebhookEvents`)** và đẩy vào **Amazon SQS (`webhook-events-queue`)** kèm **Dead-Letter Queue (`webhook-events-dlq`)**.
4. Xử lý sự kiện bất đồng bộ qua **AWS Lambda (`webhook-processor-fn`)**, hỗ trợ **Replay** bảo vệ bằng `X-Replay-Token` (`webhook-replay-fn`), lưu artifact IaC trên **Amazon S3** và giám sát qua **Amazon CloudWatch (Dashboard & Alarms)**.

### Sơ đồ kiến trúc (v2)

![Sơ đồ kiến trúc v2](diagrams/architecture-v2.png)

File gốc: [`architecture-v2.drawio`](diagrams/architecture-v2.drawio). Bản thiết kế ban đầu ở Tuần 1: [`architecture-v1.png`](diagrams/architecture-v1.png).

---

## 2. Cấu trúc thư mục dự án

```text
aws-webhook-ingestion/
├── diagrams/                  # Sơ đồ kiến trúc v1, v2 (.drawio, .png)
├── docs/                      # Worklog hàng tuần, báo cáo nộp portal
├── evidence/
│   ├── w1/                    # Ảnh chụp minh chứng Tuần 1 (01..06)
│   ├── w2/                    # Ảnh chụp minh chứng Tuần 2 (01..08)
│   ├── w3/                    # Ảnh chụp minh chứng Tuần 3 (01..08)
│   └── w4/                    # Ảnh và output Tuần 4 (01..15, .txt)
├── iac/                       # CloudFormation template (LabRole) & CloudWatch Dashboard JSON
│   ├── cloudwatch-dashboard.json
│   └── template.yaml
├── src/                       # Mã nguồn 3 hàm Lambda (Python 3.12)
│   ├── ingest/lambda_function.py
│   ├── processor/lambda_function.py
│   └── replay/lambda_function.py
├── tests/                     # Script kiểm thử
│   ├── measure_latency.py     # Đo độ trễ với 20 webhook
│   └── test_week3_security.py # E2E, bảo mật, throttling & DLQ/Replay
├── .gitignore                 # Chặn lộ credentials, .env, .pem, .ppk, file secret
└── README.md
```

---

## 3. Ràng buộc AWS Academy Learner Lab & Quy ước Tagging

- **Region duy nhất:** `us-east-1` (hoặc `us-west-2`).
- **IAM Role:** Dùng role có sẵn **`LabRole`** (không tạo IAM user/role mới).
- **Quản lý chi phí:** 100% Serverless (`0 EC2 / 0 EBS`), DynamoDB `On-demand`, gộp các khóa HMAC và `replay_token` vào 1 secret JSON duy nhất trong Secrets Manager, S3 bật `Block all public access`.
- **Tags bắt buộc cho mọi tài nguyên:**
  - `Project`: `webhook-ingestion`
  - `Owner`: `le-phuong-thuy`

---

## 4. Tiến độ triển khai (4 tuần)

- **Tuần 1 (04/12 – 11/12):** Thiết kế kiến trúc v1 (`diagrams/architecture-v1.png`), khởi tạo Git repo, kiểm tra `LabRole`, tạo nền tảng `DynamoDB (WebhookEvents)`, `Secrets Manager (webhook/shared-secret)`, `SQS + DLQ`, `S3`, kiểm chứng Tag via CloudShell CLI.
- **Tuần 2 (12/12 – 18/12):** Triển khai Lambda Verify HMAC, Lambda Consumer, Lambda Replay, API Gateway và kiểm thử từng thành phần (`202`, `401`, `DLQ`, `Replay`).
- **Tuần 3 (19/12 – 25/12):** Tích hợp GitHub Test Repo Webhook thật & Sandbox Payment, vá bảo mật (chống trùng `attribute_not_exists(event_id)`, khóa `/replay` bằng `X-Replay-Token`, validate payload, bật API Gateway Throttling), dựng CloudWatch Dashboard + 2 Alarms (`webhook-dlq-not-empty`, `webhook-lambda-errors`), và đóng gói IaC (`iac/template.yaml`) kiểm chứng deploy stack thử nghiệm `w3test`.
- **Tuần 4 (26/12 – 01/01):** Kiểm thử tổng thể, đo độ trễ, kiểm chứng với webhook GitHub thật, triển khai lại bằng CloudFormation, đặt thời hạn lưu log 14 ngày, cập nhật sơ đồ v2, quay video demo và dọn dẹp toàn bộ tài nguyên.

### Kết quả chính

| Hạng mục | Kết quả | Minh chứng |
|---|---|---|
| Kiểm thử tổng thể (28/12) | Đạt cả 7 nhóm kịch bản: `202`, trùng `200`, sai chữ ký `401`, sai source/JSON `400`, throttling `429`, DLQ và Replay | [`final-test.txt`](evidence/w4/final-test.txt) |
| Webhook GitHub thật | `202`, bản ghi trong DynamoDB ở trạng thái `PROCESSED` | [`02a`](evidence/w4/02a-github-delivery.jpg), [`02b`](evidence/w4/02b-dynamodb.jpg) |
| Độ trễ (20 webhook) | Phản hồi: median 90 ms, p95 142 ms. Xử lý: median 44 ms, p95 109 ms | [`latency.txt`](evidence/w4/latency.txt) |
| Triển khai lại bằng IaC | `CREATE_COMPLETE` | [`describe-stacks.txt`](evidence/w4/describe-stacks.txt) |
| Chi phí | $1 / $50 (Learner Lab, 01/01/2027 10:45) | [`09`](evidence/w4/09-final-cost-after-cleanup.png) |
| Dọn dẹp | `get-resources` trả về `[]` | [`08`](evidence/w4/08-get-resources-empty.png) |

---

## 5. Hướng dẫn Deploy & Dọn dẹp tài nguyên (Cleanup)

### 5.1 Kiểm tra tài nguyên theo Tag bằng AWS CLI (CloudShell)
```bash
aws resourcegroupstaggingapi get-resources \
  --region us-east-1 \
  --tag-filters Key=Project,Values=webhook-ingestion \
  --query "ResourceTagMappingList[].{ARN:ResourceARN, Project:Tags[?Key=='Project'].Value|[0], Owner:Tags[?Key=='Owner'].Value|[0]}" \
  --output table
```

### 5.2 Triển khai bằng IaC (`iac/template.yaml`)
S3 bucket chứa mã nguồn đã bị xóa khi dọn dẹp, nên cần tạo lại trước khi triển khai (bỏ qua dòng `aws s3 mb` nếu bucket đang có).
```bash
aws s3 mb s3://webhook-ingestion-artifacts-24110058 --region us-east-1
mkdir -p /tmp/pkg
python3 -c "import zipfile; [zipfile.ZipFile(f'/tmp/pkg/{n}.zip','w').write(f'src/{n}/lambda_function.py','lambda_function.py') for n in ('ingest','processor','replay')]"
aws s3 cp /tmp/pkg/ s3://webhook-ingestion-artifacts-24110058/iac/ --recursive --region us-east-1
aws cloudformation validate-template --region us-east-1 --template-body file://iac/template.yaml
aws cloudformation deploy --region us-east-1 --stack-name w3test-webhook-stack --template-file iac/template.yaml
```

### 5.3 Dọn dẹp tài nguyên (Cleanup)
Nhóm đã thực hiện ngày 01/01/2027 theo các bước:
1. Xóa stack IaC (nếu tạo qua CloudFormation): `aws cloudformation delete-stack --region us-east-1 --stack-name <stack-name>`.
2. Xóa API Gateway (`webhook-ingestion-api`), Event Source Mapping và 3 hàm Lambda (`webhook-ingest-fn`, `webhook-processor-fn`, `webhook-replay-fn`).
3. Xóa CloudWatch Dashboard (`webhook-ingestion-dashboard`) và Alarms (`webhook-dlq-not-empty`, `webhook-lambda-errors`).
4. Xóa các hàng đợi SQS (`webhook-events-queue`, `webhook-events-dlq`).
5. Xóa 3 log group CloudWatch Logs, làm trống và xóa S3 bucket (`webhook-ingestion-artifacts-24110058`).
6. Xóa bảng DynamoDB (`WebhookEvents`) và secret trong Secrets Manager (`webhook/shared-secret`, chờ xóa và tự xóa hẳn ngày 08/01/2027).
7. Kiểm tra lại bằng lệnh `get-resources` ở mục 5.1 để xác nhận không còn tài nguyên tồn đọng.
