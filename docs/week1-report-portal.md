## 1. ĐÃ LÀM ĐƯỢC NHỮNG GÌ TRONG TUẦN 1

Toàn bộ nhiệm vụ trọng tâm của Tuần 1 đã được nghiên cứu, thiết kế và triển khai nền tảng thực tế trên môi trường **AWS Academy Learner Lab** (`Account ID: 3210-2832-3624`, Region `us-east-1`):

1. **Nghiên cứu đề tài, thiết kế kiến trúc Serverless v1 & thiết lập Git Repository:**
   - Hoàn thiện thiết kế kiến trúc hệ thống **Webhook Ingestion Service with Signature Verification and Queuing** (`diagrams/architecture-v1.drawio` và `diagrams/architecture-v1.png`) bằng bộ icon chuẩn AWS, mô tả đầy đủ luồng từ nguồn ngoài (GitHub Webhooks / Sandbox Payment Gateway) → API Gateway (HTTP API) → Lambda Verify HMAC (`webhook-ingest-fn`) kết nối Secrets Manager → SQS + DLQ → Lambda Consumer (`webhook-processor-fn`) → DynamoDB (`WebhookEvents`), kèm nhánh Replay (`webhook-replay-fn`), S3 lưu artifact và CloudWatch giám sát.
   - Khởi tạo GitHub Repository (`aws-webhook-ingestion`), phân quyền cộng tác cho 2 thành viên (`24110058` / `phuongthuy300506-design` và `24110276` / `tailoi1606-alt`), bổ sung `README.md` và `.gitignore` chặn lộ `.env`, `*.pem`, `*.ppk`, file chứa secret/credentials.
   - Thống nhất quy ước gắn Tag đồng bộ trên toàn bộ tài nguyên: `Project = webhook-ingestion` và `Owner = le-phuong-thuy`.

2. **Kiểm tra phân quyền IAM (`LabRole`) & tạo nền tảng lưu trữ dữ liệu (`DynamoDB`, `Secrets Manager`):**
   - Kiểm tra cấu hình IAM Role có sẵn **`LabRole`** trên IAM Console, đảm bảo tuân thủ ràng buộc Learner Lab (chỉ triển khai tại `us-east-1`, không tạo IAM user hay IAM role mới).
   - Tạo bảng **Amazon DynamoDB** tên `WebhookEvents` (Partition key: `event_id` kiểu `String`, chế độ `On-demand`, mã hóa `AWS-owned key`, trạng thái `Active`) để phục vụ ghi log sự kiện, theo dõi trạng thái xử lý (`QUEUED` / `PROCESSED` / `FAILED`) và replay.
   - Tạo secret trên **AWS Secrets Manager** tên `webhook/shared-secret` (ARN: `arn:aws:secretsmanager:us-east-1:321028323624:secret:webhook/shared-secret-L4sLnp`) để lưu tập trung khóa bí mật HMAC-SHA256 trong 1 secret JSON nhằm tối ưu chi phí (`$0.40/secret/tháng`).

3. **Thiết lập hàng đợi thông điệp (`Amazon SQS + DLQ`) & vùng lưu trữ nền tảng (`Amazon S3`):**
   - Tạo Dead-Letter Queue **`webhook-events-dlq`** (loại Standard) trước, sau đó tạo hàng đợi chính **`webhook-events-queue`** (loại Standard) và cấu hình liên kết DLQ với ngưỡng `maxReceiveCount = 3` (tự động chuyển các sự kiện lỗi quá 3 lần sang DLQ để phục vụ replay).
   - Tạo S3 bucket **`webhook-ingestion-artifacts-24110058`** tại `us-east-1` với cấu hình bảo mật mặc định **`Block all public access`** để lưu trữ artifact/archive phục vụ quá trình phát triển và dọn dẹp.

4. **Kiểm chứng Tagging bằng Tag Editor & AWS CloudShell CLI:**
   - Khảo sát chính sách **Service Control Policy (SCP)** trên môi trường AWS Academy Learner Lab: khi mở Tag Editor trên Console, AWS tự chuyển hướng sang Resource Explorer và chặn quyền `resource-explorer:ListResourceTypes` khiến nút *Search resources* trên giao diện web không trả về danh sách.
   - Khắc phục bằng **AWS CloudShell CLI** chạy lệnh `aws resourcegroupstaggingapi get-resources --region us-east-1 --tag-filters Key=Project,Values=webhook-ingestion ... --output table`, xác nhận đầy đủ các ARN tài nguyên đã gắn đúng tag `Project = webhook-ingestion` và `Owner = le-phuong-thuy`.

---

## 2. LIÊN KẾT GITHUB CHỨNG MINH VÀ MÃ COMMIT TUẦN 1

### 2.1. Các liên kết Commit nộp bài Tuần 1:
- **Commit nộp bộ 6 ảnh minh chứng & Worklog Tuần 1 (`24110058` – `phuongthuy300506-design`):**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/f59df1a
- **Chuỗi commit cập nhật `README.md`, `.gitignore` và Sơ đồ kiến trúc v1 (`24110276` – `tailoi1606-alt`):**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commits/main

### 2.2. Danh mục 7 liên kết trực tiếp tới từng ảnh minh chứng & sơ đồ trên GitHub:

| STT | Tên file ảnh | Mô tả nội dung kiểm chứng | Đường dẫn xem trực tiếp trên GitHub |
|---|---|---|---|
| **01** | `01-iam-labrole.png` | Kiểm tra quyền `LabRole` trên IAM Console (tuân thủ không tạo IAM role mới) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w1/01-iam-labrole.png |
| **02** | `02-dynamodb.png` | Bảng DynamoDB `WebhookEvents` (`event_id` String, `On-demand`, `Active`) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w1/02-dynamodb.png |
| **03** | `03-secrets-manager.png` | Secret `webhook/shared-secret` trên Secrets Manager (`...L4sLnp`, ẩn secret value) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w1/03-secrets-manager.png |
| **04** | `04-sqs.png` | Danh sách 2 hàng đợi SQS (`webhook-events-dlq` và `webhook-events-queue`) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w1/04-sqs.png |
| **05** | `05-s3.png` | S3 bucket `webhook-ingestion-artifacts-24110058` tại `us-east-1` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w1/05-s3.png |
| **06** | `06-tag-editor.png` | Kết quả kiểm chứng Tag `Project=webhook-ingestion` bằng AWS CloudShell CLI | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w1/06-tag-editor.png |
| **07** | `architecture-v1.png` | Sơ đồ kiến trúc Serverless v1 (chuẩn AWS Architecture Icons) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/diagrams/architecture-v1.png |

### 2.3. Các tài liệu kỹ thuật liên quan trên GitHub:
- **Thư mục minh chứng ảnh Tuần 1:**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/tree/main/evidence/w1
- **Thư mục Sơ đồ kiến trúc (`.drawio` & `.png`):**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/tree/main/diagrams
- **Nhật ký làm việc & Khai báo AI Tuần 1 (`week1-worklog.md`):**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/docs/week1-worklog.md
- **Tài liệu Tổng quan & Hướng dẫn trong README:**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/README.md

---

## 3. NHIỆM VỤ TUẦN TỚI (KẾ HOẠCH TUẦN 2)

Bám sát đề cương giảng viên hướng dẫn (**GVHD Huỳnh Xuân Phụng**): *"Week 2: implement the core features on AWS and test each component"*:

1. **Triển khai Lambda Verify HMAC (`webhook-ingest-fn`) & Amazon API Gateway:**
   - Tạo hàm Lambda `webhook-ingest-fn` (Runtime Python, sử dụng `LabRole`), đọc secret từ `webhook/shared-secret`, xác thực chữ ký **HMAC-SHA256** (`hmac.compare_digest`), lưu log trạng thái `QUEUED` vào `WebhookEvents` và gửi message vào `webhook-events-queue`.
   - Khởi tạo **HTTP API Gateway** với route `POST /webhook/{source}` tích hợp Lambda `webhook-ingest-fn`.

2. **Triển khai Lambda Processing Consumer (`webhook-processor-fn`) & SQS Trigger:**
   - Tạo hàm Lambda `webhook-processor-fn` (sử dụng `LabRole`), gắn SQS Trigger từ `webhook-events-queue` (bật `Report batch item failures`).
   - Xử lý event bất đồng bộ, cập nhật trạng thái `PROCESSED` / `FAILED` vào DynamoDB và kiểm thử cơ chế retry > 3 lần đẩy message lỗi vào `webhook-events-dlq`.

3. **Xây dựng chức năng Event Replay (`webhook-replay-fn`):**
   - Triển khai Lambda `webhook-replay-fn` (và/hoặc endpoint `POST /replay/{event_id}`) cho phép đọc lại payload sự kiện từ `WebhookEvents` hoặc DLQ để đẩy lại vào hàng đợi chính.

4. **Kiểm thử từng thành phần & Cập nhật mã nguồn lên Git:**
   - Kiểm thử luồng hợp lệ (`202 Accepted`), luồng sai chữ ký (`401 Unauthorized`), và luồng lỗi rơi vào DLQ bằng `curl`/Postman/GitHub test webhook.
   - Đẩy toàn bộ mã nguồn Lambda vào thư mục `src/`, chụp ảnh minh chứng Tuần 2 và hoàn thiện Worklog Tuần 2.
