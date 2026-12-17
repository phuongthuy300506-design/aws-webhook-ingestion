# BÁO CÁO TUẦN 2 (12/12/2026 – 18/12/2026)

- **Đề tài:** Webhook Ingestion Service with Signature Verification and Queuing (Group: Serverless)
- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **AWS Account ID:** `3210-2832-3624` | **Region:** `us-east-1`

---

## 1. ĐÃ LÀM ĐƯỢC NHỮNG GÌ TRONG TUẦN 2

Toàn bộ các thành phần lõi của hệ thống Serverless đã được lập trình, triển khai và kiểm thử chạy thực tế thành công trên môi trường **AWS Academy Learner Lab** (`us-east-1`, sử dụng IAM Role **`LabRole`** và gắn đồng bộ 2 tag `Project = webhook-ingestion`, `Owner = le-phuong-thuy`):

1. **Triển khai Lambda Verify Signature (`webhook-ingest-fn`) & Tích hợp Secrets Manager – DynamoDB – SQS:**
   - Khởi tạo hàm **`webhook-ingest-fn`** (Runtime `Python 3.12`, Execution Role: `LabRole`) với 3 biến môi trường: `SECRET_ID`, `SQS_QUEUE_URL`, `DDB_TABLE`.
   - Giải mã raw body / Base64 từ payload API Gateway v2.0, đọc và cache chuỗi bí mật từ **AWS Secrets Manager** (`webhook/shared-secret-L4sLnp`), xác thực chữ ký **HMAC-SHA256** theo chuẩn chống timing attack bằng `hmac.compare_digest` (hỗ trợ header `X-Hub-Signature-256` và `X-Webhook-Signature`).
   - Nếu chữ ký sai → trả về `401 Unauthorized` (`Invalid signature`). Nếu hợp lệ → ghi log vào bảng DynamoDB `WebhookEvents` với trạng thái `QUEUED`, đẩy message vào `webhook-events-queue` và phản hồi nhanh `202 Accepted`.

2. **Triển khai Amazon API Gateway (`webhook-ingestion-api`):**
   - Tạo **HTTP API** tên `webhook-ingestion-api` (API ID: `aaevrfc8cd`, Stage `$default` bật `Auto deploy`, Payload format `2.0`).
   - Cấu hình 2 route định tuyến:
     - `POST /webhook/{source}` → tích hợp Lambda `webhook-ingest-fn`.
     - `POST /replay/{event_id}` → tích hợp Lambda `webhook-replay-fn`.
   - Invoke URL hoạt động: `https://aaevrfc8cd.execute-api.us-east-1.amazonaws.com` (đã gắn đủ 2 tag `Project`, `Owner`).

3. **Triển khai Lambda Processing Consumer (`webhook-processor-fn`) & SQS Trigger:**
   - Tạo hàm **`webhook-processor-fn`** (Runtime `Python 3.12`, Execution Role: `LabRole`, biến môi trường `DDB_TABLE = WebhookEvents`).
   - Gắn **SQS Event Source Mapping** từ `webhook-events-queue` (`Batch size = 1`, `Activate trigger = Yes`, bật `Report batch item failures = Yes`).
   - Xử lý sự kiện từ SQS và cập nhật trạng thái vào DynamoDB (`PROCESSED` kèm `processed_at`, hoặc `FAILED` kèm `error_message`), hỗ trợ cờ giả lập lỗi `simulate_fail` để kiểm thử cơ chế retry quá 3 lần đẩy sang **`webhook-events-dlq`**.

4. **Xây dựng chức năng Event Replay (`webhook-replay-fn`):**
   - Tạo hàm **`webhook-replay-fn`** (Runtime `Python 3.12`, Execution Role: `LabRole`, biến môi trường `DDB_TABLE`, `SQS_QUEUE_URL`) gắn vào route `POST /replay/{event_id}`.
   - Đọc sự kiện theo `event_id` từ `WebhookEvents`, hỗ trợ cờ `?fix=true` để khôi phục sự kiện lỗi giả lập, cập nhật trạng thái `REQUEUED`, tăng bộ đếm `replay_count` và gửi lại message vào `webhook-events-queue`.

5. **Kiểm thử End-to-End & Khắc phục sự cố thực tế:**
   - Thực thi kịch bản kiểm thử tự động trên **AWS CloudShell** và ghi nhận đủ 4 kết quả thực tế:
     - **Request hợp lệ:** `202 Accepted` (`event_id: 54d6dad3-2272-4596-a15c-c5ec262b38b0`) → DynamoDB ghi nhận `status = PROCESSED`.
     - **Request sai chữ ký:** `401 Unauthorized` (`{"error": "Invalid signature"}`) → bị chặn ngay tại `webhook-ingest-fn`, không đi vào SQS/DynamoDB.
     - **Request giả lập lỗi (`simulate_fail: true`):** `202 Accepted` (`event_id: 97e838a9-a529-406c-a966-d8d17654c25b`) → consumer lỗi và retry 3 lần → DynamoDB ghi `status = FAILED` (`error_message: Simulated processing failure for DLQ test`), SQS **`webhook-events-dlq`** ghi nhận `Messages available = 1`.
     - **Replay sự kiện lỗi (`POST /replay/97e838a9-... ?fix=true`):** trả về `200 OK` (`"replay_count": 1`) → consumer xử lý lại thành công, DynamoDB cập nhật thành **`status = PROCESSED`** và **`replay_count = 1`**.
   - Khắc phục 2 lỗi thực tế trong quá trình triển khai: (1) Lỗi `500` / `ValidationException` khi gọi `GetSecretValue` do dư khoảng trắng cuối biến `SECRET_ID` → sửa bằng AWS CLI; (2) SQS Trigger mới tạo để `Activate trigger: No` khiến Consumer không chạy → chỉnh lại `Activate trigger: Yes`.

---

## 2. LIÊN KẾT GITHUB CHỨNG MINH VÀ MÃ COMMIT TUẦN 2

### 2.1. Các liên kết Commit nộp bài Tuần 2:
- **Lượt 1 — Commit của `24110276` (`tailoi1606-alt`) — Mã nguồn `src/ingest/`, `src/processor/`, `src/replay/`, `docs/week2-worklog.md` và `docs/week2-report-portal.md`:**
  - Mã nguồn 3 hàm Lambda (`0d6c2fa`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/0d6c2fa
  - Nhật ký Worklog Tuần 2 (`64cb63a`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/64cb63a
  - Báo cáo tổng hợp Tuần 2 (`eff7b26`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/eff7b26
- **Lượt 2 — Commit của `24110058` (`phuongthuy300506-design`) — Bộ 8 ảnh minh chứng `evidence/w2/01..08.png`:**
  - 8 ảnh minh chứng Tuần 2 (`e88f709`): https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/e88f709
- **Lịch sử toàn bộ commit trên nhánh `main`:**
  https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commits/main

### 2.2. Danh mục 8 ảnh minh chứng & 3 file mã nguồn Tuần 2 trên GitHub:

| STT | Tên file | Mô tả nội dung kiểm chứng | Đường dẫn trên GitHub |
|---|---|---|---|
| **01** | `01-lambda-ingest.png` | Hàm Lambda `webhook-ingest-fn` đã deploy code Python & cấu hình `LabRole` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/01-lambda-ingest.png |
| **02** | `02-api-gateway.png` | HTTP API `webhook-ingestion-api` (`aaevrfc8cd`), Invoke URL & 2 tags `Project`/`Owner` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/02-api-gateway.png |
| **03** | `03-lambda-processor-trigger.png` | Hàm `webhook-processor-fn` gắn SQS Trigger `Enabled`, `Report batch item failures: Yes` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/03-lambda-processor-trigger.png |
| **04** | `04-lambda-replay.png` | Route `POST /replay/{event_id}` tích hợp Lambda `webhook-replay-fn` trên API Gateway | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/04-lambda-replay.png |
| **05** | `05-test-202-401-dlq.png` | Kết quả chạy script test trên CloudShell: `202` (hợp lệ), `401` (sai chữ ký), `202` (test DLQ) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/05-test-202-401-dlq.png |
| **06** | `06-dynamodb-items.png` | Bảng `WebhookEvents` chứa 2 bản ghi thực tế (`PROCESSED` và `FAILED`) | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/06-dynamodb-items.png |
| **07** | `07-sqs-dlq-message.png` | Hàng đợi `webhook-events-dlq` nhận `1` message lỗi sau 3 lần retry | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/07-sqs-dlq-message.png |
| **08** | `08-test-replay-success.png` | Kết quả gọi API Replay (`HTTP/2 200`) & DynamoDB cập nhật `status=PROCESSED`, `replay_count=1` | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/evidence/w2/08-test-replay-success.png |
| **09** | `src/ingest/lambda_function.py` | Mã nguồn Lambda xác thực HMAC-SHA256 & đẩy SQS | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/src/ingest/lambda_function.py |
| **10** | `src/processor/lambda_function.py` | Mã nguồn Lambda SQS Consumer xử lý bất đồng bộ | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/src/processor/lambda_function.py |
| **11** | `src/replay/lambda_function.py` | Mã nguồn Lambda Replay sự kiện từ DynamoDB | https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/src/replay/lambda_function.py |

### 2.3. Các thư mục tài liệu liên quan trên GitHub:
- **Thư mục mã nguồn Tuần 2 (`src/`):** https://github.com/phuongthuy300506-design/aws-webhook-ingestion/tree/main/src
- **Thư mục ảnh minh chứng Tuần 2 (`evidence/w2/`):** https://github.com/phuongthuy300506-design/aws-webhook-ingestion/tree/main/evidence/w2
- **Nhật ký làm việc Tuần 2 (`docs/week2-worklog.md`):** https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/docs/week2-worklog.md
- **Báo cáo tổng hợp Tuần 2 (`docs/week2-report-portal.md`):** https://github.com/phuongthuy300506-design/aws-webhook-ingestion/blob/main/docs/week2-report-portal.md

---

## 3. BẢNG PHÂN CÔNG NHIỆM VỤ & SỐ GIỜ THỰC HIỆN TUẦN 2

### 3.1. Tổng hợp phân công & Số giờ thực hiện của 2 thành viên

| MSSV | Vai trò | Nhiệm vụ chính phụ trách trong Tuần 2 | Tổng số giờ |
|---|---|---|---|
| **`24110276`** *(Trưởng nhóm)* | Core Lambda Logic & Source Code | Lập trình & triển khai toàn bộ 3 hàm Lambda (`webhook-ingest-fn` verify HMAC-SHA256 & cache Secrets Manager, `webhook-processor-fn` SQS Consumer `batchItemFailures`, `webhook-replay-fn` replay `?fix=true` & `replay_count`); cấu hình SQS Trigger (`Activate trigger: Yes`); gỡ lỗi `ValidationException` biến `SECRET_ID`; tổng hợp `docs/week2-worklog.md`, `docs/week2-report-portal.md` và commit `src/` + `docs/` (Lượt 1) | **9.5 giờ** |
| **`24110058`** | API Gateway, End-to-End Testing & Evidence | Khởi tạo & cấu hình HTTP API Gateway (`webhook-ingestion-api` ID `aaevrfc8cd`, routes `POST /webhook/{source}` & `POST /replay/{event_id}`, Tags); chạy kịch bản kiểm thử End-to-End 4 case (`202`, `401`, `DLQ`, `Replay`) trên AWS CloudShell; đối soát dữ liệu DynamoDB `WebhookEvents` & SQS `webhook-events-dlq`; chuẩn hóa và commit 8 ảnh `evidence/w2/01..08.png` (Lượt 2) | **9.0 giờ** |

### 3.2. Chi tiết nhật ký theo ngày (Worklog Tuần 2)

#### Thành viên 1: `24110276` (Trưởng nhóm) — Tổng: `9.5 giờ`
| Ngày | Công việc đã thực hiện | Giờ | Dịch vụ / Tài nguyên AWS | Minh chứng | Vấn đề & Cách giải quyết |
|---|---|---|---|---|---|
| 13/12 | Lập trình & triển khai `webhook-ingest-fn`: giải mã raw body/Base64, cache secret từ Secrets Manager, xác thực HMAC-SHA256 (`hmac.compare_digest`) | 3.0 | Lambda (`webhook-ingest-fn`), Secrets Manager | `src/ingest/lambda_function.py`, `evidence/w2/01-lambda-ingest.png` | Giữ nguyên raw bytes tránh sai chữ ký HMAC và chuẩn hóa header chữ thường |
| 14/12 | Lập trình & triển khai `webhook-processor-fn` (`batchItemFailures`, giả lập lỗi DLQ), gắn SQS Trigger từ `webhook-events-queue` | 2.5 | Lambda (`webhook-processor-fn`), SQS, DynamoDB | `src/processor/lambda_function.py`, `evidence/w2/03-lambda-processor-trigger.png` | Trigger mới tạo để `Activate trigger: No` → vào *Edit* bật `Yes` và bật `Report batch item failures` |
| 15/12 | Lập trình & triển khai `webhook-replay-fn` đọc payload từ `WebhookEvents`, ép kiểu `replay_count`, hỗ trợ `?fix=true` đẩy lại SQS | 2.0 | Lambda (`webhook-replay-fn`), DynamoDB, SQS | `src/replay/lambda_function.py`, `evidence/w2/04-lambda-replay.png` | `replay_count` kiểu `Decimal` không JSON-serialize được → ép kiểu `int` và thêm cờ `?fix=true` |
| 16/12 | Kiểm tra Execution Role `LabRole`, Tags cho 3 Lambda, gỡ lỗi `SECRET_ID`, tổng hợp `week2-worklog.md`, `week2-report-portal.md` & đẩy `src/` + `docs/` lên GitHub | 2.0 | IAM (`LabRole`), Lambda, CloudWatch Logs, GitHub | `src/*`, `docs/week2-worklog.md`, `docs/week2-report-portal.md` | Lỗi `500` / `ValidationException` do dư khoảng trắng ở biến `SECRET_ID` → sửa qua AWS CLI |
| **Tổng** | | **9.5** | | | |

#### Thành viên 2: `24110058` — Tổng: `9.0 giờ`
| Ngày | Công việc đã thực hiện | Giờ | Dịch vụ / Tài nguyên AWS | Minh chứng | Vấn đề & Cách giải quyết |
|---|---|---|---|---|---|
| 14/12 | Tạo HTTP API Gateway (`webhook-ingestion-api`), cấu hình route `POST /webhook/{source}` & `POST /replay/{event_id}`, stage `$default` và gắn Tags | 2.5 | API Gateway (`aaevrfc8cd`) | `evidence/w2/02-api-gateway.png`, `04-lambda-replay.png` | Trang danh sách không hiện nút gắn tag → mở chi tiết API chọn *Manage tags* |
| 16/12 | Viết & chạy script Python ký HMAC-SHA256 trên CloudShell test 3 luồng: hợp lệ (`202`), sai chữ ký (`401`), giả lập lỗi (`simulate_fail`) | 2.5 | API Gateway, CloudShell, Lambda | `evidence/w2/05-test-202-401-dlq.png` | Ký HMAC trên raw JSON body từ Secrets Manager để kiểm chứng chính xác ca hợp lệ và ca giả mạo |
| 16/12 | Kiểm tra log DynamoDB `WebhookEvents`, kiểm tra message rơi vào `webhook-events-dlq`, chạy `curl` test Replay và xác nhận `PROCESSED` | 2.5 | DynamoDB, SQS DLQ, CloudShell | `evidence/w2/06-dynamodb-items.png`, `07-sqs-dlq-message.png`, `08-test-replay-success.png` | Đợi hết Visibility Timeout (~30s/lần × 3 lần) thấy DLQ có `1` message; Replay thành công về `PROCESSED` |
| 16/12 | Chuẩn hóa 8 ảnh minh chứng `evidence/w2/`, bổ sung số giờ trực tiếp lên báo cáo website theo góp ý GVHD & đẩy ảnh lên GitHub | 1.5 | GitHub, Docs | `evidence/w2/01..08.png` | Bổ sung bảng phân công & số giờ từng thành viên trực tiếp vào báo cáo website |
| **Tổng** | | **9.0** | | | |

---

## 4. NHIỆM VỤ TUẦN TỚI (KẾ HOẠCH TUẦN 3)

Bám sát đề cương giảng viên hướng dẫn (**GVHD Huỳnh Xuân Phụng**): *"Week 3: integration, security, monitoring (CloudWatch), and automation/IaC where applicable"*:

1. **Tích hợp End-to-End với dịch vụ ngoài thực tế (Sandbox):**
   - Kết nối trực tiếp **GitHub Test Repository Webhook** (và giả lập luồng Sandbox Payment Gateway) vào endpoint `https://aaevrfc8cd.execute-api.us-east-1.amazonaws.com/webhook/github` bằng secret khớp với Secrets Manager.
   - Kiểm thử luồng sự kiện thật (`ping`, `push`), ghi nhận độ trễ xử lý từ lúc nhận API tới khi DynamoDB cập nhật `PROCESSED`.

2. **Tăng cường Bảo mật & Kiểm soát truy cập (Security):**
   - Rà soát quyền trong phạm vi `LabRole`, đảm bảo toàn bộ dữ liệu nhạy cảm chỉ lưu ở Secrets Manager, bật kiểm soát đầu vào (payload size/schema validation), cấu hình **throttling / rate limiting** trên API Gateway HTTP API để chống flood webhook.
   - Kiểm thử thêm các trường hợp lỗi bảo mật (thiếu header chữ ký, sai thuật toán, payload rỗng/lỗi định dạng JSON).

3. **Giám sát & Cảnh báo với Amazon CloudWatch (Monitoring):**
   - Tạo **CloudWatch Dashboard** theo dõi các chỉ số: `Invocations`, `Errors`, `Duration` của 3 hàm Lambda; `ApproximateNumberOfMessagesVisible`, `NumberOfMessagesSent` của `webhook-events-queue` và `webhook-events-dlq`; `4XXError`/`5XXError` của API Gateway.
   - Cấu hình **CloudWatch Alarms** cảnh báo tự động khi có message rơi vào DLQ (`ApproximateNumberOfMessagesVisible > 0`) hoặc khi Lambda phát sinh lỗi (`Errors > 0`).

4. **Tự động hóa bằng Infrastructure as Code (IaC):**
   - Viết template **AWS CloudFormation / AWS SAM** trong thư mục `iac/` để mô tả toàn bộ hạ tầng (DynamoDB, SQS+DLQ, 3 Lambda sử dụng `LabRole`, HTTP API Gateway, CloudWatch Alarms) phục vụ tái triển khai tự động và dọn dẹp tài nguyên ở Tuần 4.
