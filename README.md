# Webhook Ingestion Service with Signature Verification and Queuing (Serverless)

- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **Môi trường:** AWS Academy Learner Lab | **Account ID:** `3210-2832-3624` | **Region:** `us-east-1`

---

## 1. Giới thiệu đề tài

Hệ thống tiếp nhận webhook bất đồng bộ theo kiến trúc **Serverless** trên AWS:
1. Nhận HTTP POST webhook từ dịch vụ bên ngoài (GitHub Webhook, Sandbox Payment Gateway) qua **Amazon API Gateway (HTTP API)**.
2. Xác thực chữ ký **HMAC-SHA256** trong **AWS Lambda (`webhook-ingest-fn`)** bằng khóa lưu tại **AWS Secrets Manager (`webhook/shared-secret`)**.
3. Ghi log sự kiện vào **Amazon DynamoDB (`WebhookEvents`)** và đẩy vào **Amazon SQS (`webhook-events-queue`)** kèm **Dead-Letter Queue (`webhook-events-dlq`)**.
4. Xử lý sự kiện bất đồng bộ qua **AWS Lambda (`webhook-processor-fn`)**, hỗ trợ **Replay** sự kiện lỗi (`webhook-replay-fn` / SQS DLQ Redrive), lưu artifact trên **Amazon S3** và giám sát qua **Amazon CloudWatch**.

---

## 2. Cấu trúc thư mục dự án

```text
aws-webhook-ingestion/
├── diagrams/                  # Sơ đồ kiến trúc (.drawio, .png)
├── docs/                      # Worklog hàng tuần & tài liệu báo cáo
├── evidence/
│   └── w1/                    # Ảnh chụp minh chứng Tuần 1 (01..06)
├── iac/                       # Template IaC (CloudFormation / AWS SAM - Tuần 3)
├── src/                       # Mã nguồn các hàm Lambda (Tuần 2)
├── .gitignore                 # Chặn lộ credentials, .env, .pem, .ppk, file secret
└── README.md
```

---

## 3. Ràng buộc AWS Academy Learner Lab & Quy ước Tagging

- **Region duy nhất:** `us-east-1` (hoặc `us-west-2`).
- **IAM Role:** Dùng role có sẵn **`LabRole`** (không tạo IAM user/role mới).
- **Quản lý chi phí:** DynamoDB chạy chế độ `On-demand`, gộp các khóa HMAC vào 1 secret JSON duy nhất trong Secrets Manager, S3 bật `Block all public access`.
- **Tags bắt buộc cho mọi tài nguyên:**
  - `Project`: `webhook-ingestion`
  - `Owner`: `le-phuong-thuy`

---

## 4. Tiến độ triển khai (4 tuần)

- **Tuần 1 (04/12 – 11/12):** Thiết kế kiến trúc v1 (`diagrams/architecture-v1.png`), khởi tạo Git repo, kiểm tra `LabRole`, tạo nền tảng `DynamoDB (WebhookEvents)`, `Secrets Manager (webhook/shared-secret)`, `SQS + DLQ`, `S3`, kiểm chứng Tag via CloudShell CLI.
- **Tuần 2 (12/12 – 18/12):** Triển khai Lambda Verify HMAC, Lambda Consumer, Lambda Replay, API Gateway và kiểm thử từng thành phần.
- **Tuần 3 (19/12 – 25/12):** Tích hợp end-to-end với GitHub/Sandbox Webhook, cấu hình CloudWatch Metrics/Alarms/Dashboard và đóng gói IaC (`iac/`).
- **Tuần 4 (26/12 – 01/01):** Kiểm thử tổng thể, thống kê Cost Explorer, tối ưu & dọn dẹp tài nguyên, hoàn thiện báo cáo và quay video demo (≤ 10 phút).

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

### 5.2 Triển khai (Deploy)
- **Tuần 1 (nền tảng):** Tạo `DynamoDB WebhookEvents` (PK: `event_id` String, `On-demand`), `Secrets Manager webhook/shared-secret`, `SQS webhook-events-dlq` & `webhook-events-queue` (`maxReceiveCount=3`), `S3` private bucket, gắn đủ 2 tag `Project` & `Owner`.
- **Tuần 2–3 (hệ thống hoàn chỉnh):** Sẽ cập nhật lệnh triển khai tự động qua template trong thư mục `iac/`.

### 5.3 Dọn dẹp tài nguyên (Cleanup khi kết thúc đợt học)
Để bảo toàn ngân sách Learner Lab và hoàn tất yêu cầu Tuần 4, xóa tài nguyên theo thứ tự ngược lại:
1. Xóa stack IaC (nếu triển khai qua CloudFormation/SAM) hoặc xóa API Gateway, Event Source Mapping và các hàm Lambda.
2. Xóa các hàng đợi SQS (`webhook-events-queue`, `webhook-events-dlq`).
3. Làm trống và xóa S3 bucket (`webhook-ingestion-artifacts-24110058`).
4. Xóa bảng DynamoDB (`WebhookEvents`) và secret trong Secrets Manager (`webhook/shared-secret`).
5. Kiểm tra lại bằng lệnh `get-resources` ở mục 5.1 để xác nhận không còn tài nguyên tồn đọng.
