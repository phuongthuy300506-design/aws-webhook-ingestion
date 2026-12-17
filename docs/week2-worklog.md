# Báo Cáo & Worklog Tuần 2 (12/12/2026 – 18/12/2026)

- **Đề tài:** Webhook Ingestion Service with Signature Verification and Queuing (Group: Serverless)
- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **AWS Account ID:** `3210-2832-3624` | **Region:** `us-east-1`

---

## 1. Quy ước phối hợp thực tế & Phân chia Commit Tuần 2

- **Môi trường triển khai chung:** Nhóm tiếp tục sử dụng tài khoản AWS Academy Learner Lab (`Account ID: 3210-2832-3624`, Region `us-east-1`), sử dụng IAM Role **`LabRole`** cho toàn bộ 3 hàm Lambda và gắn đồng bộ 2 tag `Project = webhook-ingestion`, `Owner = le-phuong-thuy` trên mọi tài nguyên mới tạo (API Gateway và 3 hàm Lambda).
- **Phân công thực tế Tuần 2 (khớp lịch sử commit trên GitHub):**
  - **`24110276` (Trưởng nhóm) — Tổng thời gian: `9.5 giờ` (Lượt commit 1 — `tailoi1606-alt`):**
    - Phụ trách phần lõi xử lý và mã nguồn Python của toàn bộ 3 hàm Lambda: `webhook-ingest-fn` (verify HMAC-SHA256, cache Secrets Manager, ghi DynamoDB, đẩy SQS), `webhook-processor-fn` (SQS Consumer, `batchItemFailures`, giả lập lỗi DLQ), `webhook-replay-fn` (truy xuất DynamoDB, cờ `?fix=true`, `replay_count`); cấu hình SQS Event Source Mapping (`Activate trigger: Yes`); xử lý sự cố `ValidationException` biến `SECRET_ID`; tổng hợp và đẩy `src/`, `docs/week2-worklog.md` và `docs/week2-report-portal.md`.
  - **`24110058` — Tổng thời gian: `9.0 giờ` (Lượt commit 2 — `phuongthuy300506-design`):**
    - Phụ trách hạ tầng API định tuyến và kiểm thử đối soát trên AWS: khởi tạo & cấu hình HTTP API Gateway (`webhook-ingestion-api` ID `aaevrfc8cd`, stage `$default` auto-deploy, routes `POST /webhook/{source}` & `POST /replay/{event_id}`, Tags); chạy kịch bản kiểm thử End-to-End 4 trường hợp (`202`, `401`, `DLQ`, `Replay`) trên AWS CloudShell; đối chiếu dữ liệu trên DynamoDB `WebhookEvents` & SQS `webhook-events-dlq`; thu thập, chuẩn hóa và đẩy bộ 8 ảnh minh chứng `evidence/w2/01..08.png` lên GitHub.

---

## 2. Kiến trúc triển khai Tuần 2 & Thành phần lõi hoạt động

### 2.1 Luồng xử lý End-to-End đã kiểm thử trên AWS
1. **Amazon API Gateway (`webhook-ingestion-api`, ID `aaevrfc8cd`):** Tiếp nhận HTTP POST tại `https://aaevrfc8cd.execute-api.us-east-1.amazonaws.com/webhook/{source}` (gọi `webhook-ingest-fn`) và `/replay/{event_id}` (gọi `webhook-replay-fn`).
2. **AWS Lambda (`webhook-ingest-fn`):** Đọc raw body/Base64, lấy và cache secret từ **AWS Secrets Manager (`webhook/shared-secret-L4sLnp`)**, xác thực chữ ký **HMAC-SHA256** bằng `hmac.compare_digest`. Trả `401 Unauthorized` nếu sai chữ ký; nếu hợp lệ thì lưu item `QUEUED` vào **DynamoDB (`WebhookEvents`)**, gửi message vào **SQS (`webhook-events-queue`)** và trả `202 Accepted`.
3. **SQS Trigger & Consumer (`webhook-processor-fn`):** Nhận batch từ `webhook-events-queue` (`Batch size = 1`, `Activate trigger = Yes`, `Report batch item failures = Yes`), cập nhật trạng thái `PROCESSED` vào `WebhookEvents`. Khi gặp lỗi (`simulate_fail: true`), cập nhật `FAILED` và trả về `batchItemFailures` để SQS retry 3 lần rồi tự đẩy sang **`webhook-events-dlq`**.
4. **Event Replay (`webhook-replay-fn`):** Nhận `POST /replay/{event_id}` (hỗ trợ `?fix=true`), lấy payload từ `WebhookEvents`, cập nhật `REQUEUED`, tăng `replay_count` và gửi lại vào `webhook-events-queue` để Consumer xử lý thành công (`PROCESSED`).

### 2.2 Bảng thành phần triển khai Tuần 2 & Kết quả kiểm thử
| Thành phần / Kịch bản | Cấu hình chính trên AWS (`us-east-1`) | Kết quả kiểm thử thực tế |
|---|---|---|
| **Lambda `webhook-ingest-fn`** | `Python 3.12`, `LabRole`, Env: `SECRET_ID`, `SQS_QUEUE_URL`, `DDB_TABLE`, Tags | Case hợp lệ trả `202 Accepted` (`54d6dad3-...`); case sai chữ ký trả `401 Unauthorized` |
| **HTTP API `webhook-ingestion-api`** | ID `aaevrfc8cd`, Stage `$default` (`Auto deploy`), Payload `2.0`, 2 routes `POST`, Tags | Định tuyến thành công `/webhook/{source}` và `/replay/{event_id}` |
| **Lambda `webhook-processor-fn`** | `Python 3.12`, `LabRole`, SQS Trigger `Enabled` (`Batch size=1`, `Report batch item failures=Yes`) | Case hợp lệ → `PROCESSED`; case `simulate_fail: true` → retry 3 lần → `FAILED`, DLQ có `1` message |
| **Lambda `webhook-replay-fn`** | `Python 3.12`, `LabRole`, Env: `DDB_TABLE`, `SQS_QUEUE_URL`, hỗ trợ `?fix=true` | `POST /replay/97e838a9-... ?fix=true` → `200 OK`, DynamoDB cập nhật `PROCESSED`, `replay_count=1` |

---

## 3. Appendix A – Weekly Worklog (Tuần 2: 12/12/2026 – 18/12/2026)

### Sinh viên 1: `24110276` (Trưởng nhóm)

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 13/12 | Lập trình & triển khai `webhook-ingest-fn`: giải mã raw body/Base64 từ API Gateway v2.0, cache secret từ Secrets Manager và xác thực HMAC-SHA256 bằng `hmac.compare_digest` | 3.0 | Lambda (`webhook-ingest-fn`), Secrets Manager (`webhook/shared-secret-L4sLnp`) | `src/ingest/lambda_function.py`, `evidence/w2/01-lambda-ingest.png` | Cần giữ nguyên raw bytes khi tính HMAC (tránh `json.dumps` làm sai chữ ký) và chuẩn hóa header chữ thường → xử lý `isBase64Encoded` và lowercase keys |
| 14/12 | Lập trình & triển khai `webhook-processor-fn` (`batchItemFailures`, giả lập lỗi DLQ) và cấu hình SQS Event Source Mapping từ `webhook-events-queue` | 2.5 | Lambda (`webhook-processor-fn`), SQS (`webhook-events-queue`), DynamoDB (`WebhookEvents`) | `src/processor/lambda_function.py`, `evidence/w2/03-lambda-processor-trigger.png` | Khi thêm SQS Trigger trên Console, tham số `Activate trigger` mặc định là `No` khiến Consumer không tự chạy → vào *Triggers → Edit* bật `Activate trigger: Yes` và bật `Report batch item failures` |
| 15/12 | Lập trình & triển khai `webhook-replay-fn` đọc payload từ `WebhookEvents`, ép kiểu `replay_count`, hỗ trợ cờ `?fix=true` đẩy lại SQS | 2.0 | Lambda (`webhook-replay-fn`), DynamoDB, SQS | `src/replay/lambda_function.py`, `evidence/w2/04-lambda-replay.png` | Giá trị `replay_count` đọc từ DynamoDB có kiểu `Decimal` không serialize thẳng bằng `json.dumps` được → ép kiểu `int(...)` và bổ sung tham số `?fix=true` để replay event lỗi giả lập |
| 16/12 | Kiểm tra Execution Role `LabRole` & Tags cho 3 hàm Lambda, phối hợp gỡ lỗi `SECRET_ID`, chuẩn hóa mã nguồn `src/`, tổng hợp `docs/week2-worklog.md` và `docs/week2-report-portal.md` đẩy lên GitHub (Lượt 1) | 2.0 | IAM (`LabRole`), Lambda, CloudWatch Logs, GitHub | `src/ingest/lambda_function.py`, `src/processor/lambda_function.py`, `src/replay/lambda_function.py`, `docs/week2-worklog.md`, `docs/week2-report-portal.md` | Lỗi `500` / `ValidationException` tại `GetSecretValue` do dư khoảng trắng ở cuối biến `SECRET_ID` → sửa qua AWS CLI `update-function-configuration`; giao diện Lambda mới tắt `Custom execution role` mặc định → bật ON chọn `LabRole` và Save |
| **Total** | | **9.5** | | | |

---

### Sinh viên 2: `24110058`

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 14/12 | Khởi tạo và cấu hình HTTP API Gateway (`webhook-ingestion-api`, ID `aaevrfc8cd`, Payload format `2.0`, stage `$default`), gắn route `POST /webhook/{source}` và `POST /replay/{event_id}`, gắn Tags | 2.5 | API Gateway (`webhook-ingestion-api`) | `evidence/w2/02-api-gateway.png`, `evidence/w2/04-lambda-replay.png` | Trang danh sách API không hiện mục gắn tag → mở vào chi tiết API, chọn *Manage tags* thêm `Project=webhook-ingestion`, `Owner=le-phuong-thuy` |
| 16/12 | Viết & chạy kịch bản Python ký HMAC-SHA256 trên AWS CloudShell kiểm thử 3 luồng: hợp lệ (`202`), sai chữ ký (`401`) và giả lập lỗi DLQ (`simulate_fail`) | 2.5 | API Gateway, CloudShell, Lambda (`webhook-ingest-fn`) | `evidence/w2/05-test-202-401-dlq.png` | Cần ký HMAC-SHA256 đúng chuẩn trên raw JSON body để kiểm chứng cả case đúng lẫn case giả mạo (`sha256=deadbeef`) → viết script `python3` lấy secret từ Secrets Manager và test 3 kịch bản liên tiếp |
| 16/12 | Kiểm chứng bản ghi trên DynamoDB `WebhookEvents` (`PROCESSED` / `FAILED`), kiểm tra `webhook-events-dlq` nhận message lỗi sau 3 lần retry, chạy `curl` test API Replay và xác nhận `replay_count=1` | 2.5 | DynamoDB (`WebhookEvents`), SQS (`webhook-events-dlq`), CloudShell (`curl`, `aws dynamodb get-item`) | `evidence/w2/06-dynamodb-items.png`, `evidence/w2/07-sqs-dlq-message.png`, `evidence/w2/08-test-replay-success.png` | SQS cần hết Visibility Timeout (~30s/lần × 3 lần) mới đẩy sang DLQ → đợi ~1 phút và Refresh SQS Console thấy `Messages available = 1`; sau đó gọi Replay `?fix=true` xác nhận DynamoDB đổi về `PROCESSED` |
| 16/12 | Thu thập, đặt tên chuẩn 8 ảnh minh chứng `evidence/w2/01..08.png`, bổ sung bảng số giờ thực hiện vào báo cáo website theo góp ý Tuần 1 của GVHD và đẩy ảnh lên GitHub (Lượt 2) | 1.5 | GitHub, Docs | `evidence/w2/01..08.png` | GVHD lưu ý từ Tuần 2 phải nêu số giờ từng thành viên trực tiếp trên báo cáo website → đưa bảng tổng hợp giờ công `9.5h` / `9.0h` trực tiếp lên bài nộp |
| **Total** | | **9.0** | | | |

---

## 4. Appendix B – AI Usage Declaration (Tuần 2)

| Part of the work | AI tool | What you asked / used it for | How you checked and adapted the result |
|---|---|---|---|
| Hỗ trợ sinh khung code Python cho 3 hàm Lambda (`ingest`, `processor`, `replay`), viết script test HMAC trên CloudShell và gỡ lỗi `ValidationException` / SQS Trigger | Gemini (Antigravity) | Hỏi cấu trúc code verify HMAC-SHA256, xử lý `batchItemFailures`, thiết kế luồng replay `?fix=true`; hỏi nguyên nhân lỗi `500` và lỗi SQS Trigger `Disabled` | Đọc hiểu từng dòng code (`hmac.compare_digest`, cache secret, `Decimal` -> `int`), tự sửa lỗi khoảng trắng biến `SECRET_ID` qua AWS CLI, tự bật `Activate trigger: Yes` trên Console, trực tiếp chạy test trên CloudShell và đối chiếu kết quả trên DynamoDB & SQS DLQ |
