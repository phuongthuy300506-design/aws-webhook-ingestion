# Báo Cáo & Worklog Tuần 1 (04/12/2026 – 11/12/2026)

- **Đề tài:** Webhook Ingestion Service with Signature Verification and Queuing (Group: Serverless)
- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **AWS Account ID:** `3210-2832-3624` | **Region:** `us-east-1`

---

## 1. Quy ước phối hợp thực tế & Quy tắc Tagging

- **Môi trường triển khai chung:** Nhóm sử dụng tài khoản AWS Academy Learner Lab (`Account ID: 3210-2832-3624`, Region `us-east-1`) làm môi trường triển khai chính của đồ án, tuân thủ ràng buộc không tạo IAM user/role mới (sử dụng `LabRole` có sẵn).
- **Quy ước Tagging:** Toàn bộ tài nguyên tạo trên `us-east-1` đều gắn đồng bộ 2 tag:
  - `Project`: `webhook-ingestion`
  - `Owner`: `le-phuong-thuy` *(gắn đồng nhất theo tài khoản Lab chung để thống kê chi phí tập trung trên Cost Explorer ở Tuần 4)*
- **Phân công thực tế Tuần 1 (cả 2 thành viên đều thiết kế và thực hành trên AWS):**
  - **`24110276` (Trưởng nhóm):** Nghiên cứu luồng nghiệp vụ đề tài & dịch vụ Serverless; khởi tạo Git repository (`README.md`, `.gitignore`, cấu trúc thư mục); thiết kế & xuất sơ đồ kiến trúc `architecture-v1.drawio/.png`; trực tiếp kiểm tra IAM `LabRole`, rà soát cấu hình bảo mật/retry của `SQS + DLQ` và `S3` trên AWS Console; tổng hợp báo cáo Tuần 1.
  - **`24110058`:** Nghiên cứu ràng buộc AWS Learner Lab & phương án tối ưu chi phí; thiết kế khóa bảng `WebhookEvents`; trực tiếp tạo và cấu hình `DynamoDB (WebhookEvents)`, `Secrets Manager (webhook/shared-secret)`, `SQS + DLQ`, `S3`; xử lý lỗi phân quyền Console bằng AWS CloudShell CLI (`resourcegroupstaggingapi`) và hoàn thiện bộ minh chứng Tuần 1.

---

## 2. Kiến trúc dự kiến v1 & Dịch vụ lựa chọn

### 2.1 Luồng hoạt động chính (Phase 1)
1. **External Services** (GitHub Webhook / Sandbox Payment Gateway) gửi HTTP POST request kèm chữ ký HMAC trong header (`X-Hub-Signature-256` / `X-Webhook-Signature`).
2. **Amazon API Gateway (HTTP API)** tiếp nhận request tại endpoint `POST /webhook/{source}` và chuyển tiếp tới Lambda Ingest.
3. **AWS Lambda (`webhook-ingest-fn`)** lấy khóa bí mật từ **AWS Secrets Manager (`webhook/shared-secret`)**, xác thực chữ ký **HMAC-SHA256**. Nếu sai chữ ký → trả `401 Unauthorized`; nếu hợp lệ → ghi log trạng thái `QUEUED` vào **Amazon DynamoDB (`WebhookEvents`)**, đẩy message vào **Amazon SQS**, và trả `202 Accepted` ngay để tránh timeout phía webhook sender.
4. **Amazon SQS + Dead-Letter Queue (DLQ)**: `webhook-events-queue` (`maxReceiveCount = 3`) tách rời khâu nhận và xử lý; nếu consumer xử lý lỗi quá 3 lần sẽ tự chuyển message sang `webhook-events-dlq`.
5. **AWS Lambda (`webhook-processor-fn`)** nhận trigger từ SQS, xử lý sự kiện và cập nhật trạng thái (`PROCESSED` / `FAILED`) vào **DynamoDB**.
6. **Event Logging, Replay & Monitoring**: Lưu lịch sử/payload trong **DynamoDB** phục vụ **Lambda (`webhook-replay-fn`)** / SQS DLQ Redrive; lưu artifact trên **Amazon S3**; giám sát log và cảnh báo DLQ qua **Amazon CloudWatch**.
7. **Định hướng mở rộng (theo đề tài):** Kiến trúc Phase 1 sẵn sàng mở rộng sang **Phase 2** (chuyển đổi định dạng & định tuyến qua EventBridge), **Phase 3** (giao diện cấu hình tích hợp no-code) và hướng nghiên cứu về đảm bảo thứ tự (ordering) & chống trùng lặp sự kiện (deduplication).

### 2.2 Bảng dịch vụ AWS & Ràng buộc Learner Lab
| Dịch vụ | Vai trò | Lý do lựa chọn & Ràng buộc Learner Lab |
|---|---|---|
| **Amazon API Gateway (HTTP API)** | Endpoint nhận webhook & replay | Hỗ trợ HTTPS mặc định, chi phí thấp hơn REST API, tích hợp trực tiếp với Lambda. |
| **AWS Lambda** | Verify HMAC, Consumer xử lý, Replay | Serverless pay-per-use (không tốn phí EC2 nhàn rỗi); sử dụng `LabRole` có sẵn; nằm trong giới hạn `≤ 10` concurrent executions. |
| **AWS Secrets Manager** | Lưu khóa bí mật HMAC | Tách biệt secret khỏi source code/env var; gộp các khóa vào 1 secret JSON (`webhook/shared-secret`) để tối ưu chi phí (`$0.40/secret/tháng`). |
| **Amazon SQS + DLQ** | Hàng đợi tách ingestion & processing | Chịu tải đột biến, hỗ trợ retry tự động và lưu trữ message lỗi tại DLQ phục vụ replay. |
| **Amazon DynamoDB** | Lưu log event & trạng thái xử lý | NoSQL serverless (`On-demand`), độ trễ thấp, lưu `event_id`, `source`, `status`, `payload`, `received_at` phục vụ tra cứu và replay. |
| **Amazon S3** | Lưu artifact / backup payload | Tạo bucket private (`Block all public access`) với tên duy nhất `webhook-ingestion-artifacts-24110058` tại `us-east-1`. |
| **Amazon CloudWatch** | Logging & cảnh báo lỗi/DLQ | Tích hợp sẵn với Lambda (`LabRole`) và SQS để theo dõi log, metric và cấu hình alarm ở Tuần 3. |

---

## 3. Appendix A – Weekly Worklog (Tuần 1: 04/12/2026 – 11/12/2026)

### Sinh viên 1: `24110276` (Trưởng nhóm)

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 05/12 | Nghiên cứu đề tài *Webhook Ingestion*, cơ chế chữ ký HMAC-SHA256 của GitHub/Payment Sandbox và thiết kế kiến trúc Serverless | 2.5 | API Gateway, Lambda, SQS, Secrets Manager, DynamoDB | Báo cáo Tuần 1 (Mục 2) | Webhook dễ timeout nếu xử lý đồng bộ → thiết kế verify nhanh, ghi DynamoDB, đẩy SQS và trả `202 Accepted` |
| 07/12 | Khởi tạo Git repository, thêm thành viên `24110058`, tạo cấu trúc thư mục (`diagrams/`, `src/`, `iac/`, `evidence/w1/`), viết `README.md` & `.gitignore` | 2.0 | GitHub | `README.md`, `.gitignore` | Cần đảm bảo không lộ secret/key lên Git → bổ sung quy tắc `.gitignore` loại trừ `.env`, key và credentials |
| 09/12 | Vẽ & hoàn thiện sơ đồ kiến trúc v1 (icon AWS chuẩn), thể hiện luồng Verify, SQS+DLQ, Consumer, Replay, Monitoring, `LabRole`, `us-east-1` | 2.5 | draw.io (AWS Icons) | `diagrams/architecture-v1.drawio`, `diagrams/architecture-v1.png` | Nhánh mũi tên `POST /replay/{event_id}` dễ cắt ngang nhãn dịch vụ → điều chỉnh đường nối vòng xuống dưới và xuất PNG độ nét cao |
| 10/12 | Thực hành trên AWS Console: kiểm tra quyền của `LabRole` trong IAM; cấu hình & kiểm tra thông số `SQS` (`webhook-events-queue` nối `webhook-events-dlq`, `maxReceiveCount=3`) và bảo mật `S3` (`Block all public access`); tổng hợp báo cáo Tuần 1 | 2.0 | IAM (`LabRole`), SQS (`webhook-events-queue`, `webhook-events-dlq`), S3 (`webhook-ingestion-artifacts-24110058`) | `evidence/w1/01-iam-labrole.png`, `evidence/w1/04-sqs.png`, `evidence/w1/05-s3.png` | Learner Lab cấm tạo IAM role mới → kiểm tra trực tiếp `LabRole` có sẵn; phải khởi tạo DLQ trước thì khi tạo Main Queue mới chọn liên kết tới DLQ được |
| **Total** | | **9.0** | | | |

---

### Sinh viên 2: `24110058`

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 06/12 | Nghiên cứu quy định AWS Academy Learner Lab (region `us-east-1`/`us-west-2`, cấm tạo IAM user/role, quản lý budget) và thiết kế schema bảng `WebhookEvents` | 2.5 | AWS Learner Lab, IAM (`LabRole`), DynamoDB | Báo cáo Tuần 1 (Mục 1 & 2) | Cần tối ưu chi phí ngay từ thiết kế → chọn `On-demand` cho DynamoDB và gom khóa HMAC vào 1 secret JSON thay vì tạo nhiều secret |
| 10/12 | Tạo bảng DynamoDB `WebhookEvents` (PK: `event_id` String, `On-demand`) và tạo Secret `webhook/shared-secret` trên Secrets Manager, gắn tag `Project` & `Owner` | 3.0 | DynamoDB (`WebhookEvents`), Secrets Manager (`webhook/shared-secret`) | `evidence/w1/02-dynamodb.png`, `evidence/w1/03-secrets-manager.png` | Lúc tạo DynamoDB nhập nhầm 2 giá trị vào cùng 1 dòng Tag và để `Default settings` → tách thành 2 dòng `Project`, `Owner` và chuyển sang `Customize settings` chọn `On-demand`; với Secrets Manager xác nhận ARN mới (`...L4sLnp`) và giữ ẩn secret value khi chụp ảnh |
| 10/12 | Phối hợp triển khai hàng đợi SQS (`webhook-events-dlq`, `webhook-events-queue`) và S3 bucket `webhook-ingestion-artifacts-24110058` trên tài khoản Lab chung, gắn đồng bộ tag `Project`/`Owner` | 2.0 | SQS (`webhook-events-dlq`, `webhook-events-queue`), S3 (`webhook-ingestion-artifacts-24110058`) | `evidence/w1/04-sqs.png`, `evidence/w1/05-s3.png` | Đặt tên S3 bucket kèm MSSV `24110058` để tránh trùng tên toàn cầu và kiểm tra bật sẵn `Block all public access` |
| 10/12 | Kiểm tra tổng hợp toàn bộ tài nguyên đã gắn tag `Project=webhook-ingestion` bằng Tag Editor và AWS CloudShell CLI | 1.5 | Resource Groups & Tag Editor, AWS CloudShell (`resourcegroupstaggingapi`) | `evidence/w1/06-tag-editor.png` | Giao diện Tag Editor tự chuyển sang Resource Explorer và bị SCP Learner Lab chặn `resource-explorer:ListResourceTypes` nên bấm *Search resources* không ra kết quả → quay về Tag Editor và chạy lệnh `aws resourcegroupstaggingapi get-resources` trong CloudShell để xuất bảng ARN + Tag |
| **Total** | | **9.0** | | | |

---

## 4. Appendix B – AI Usage Declaration (Tuần 1)

| Part of the work | AI tool | What you asked / used it for | How you checked and adapted the result |
|---|---|---|---|
| Tư vấn kiến trúc, hỗ trợ tạo file `.drawio` sơ đồ kiến trúc v1, xử lý lỗi Tag Editor trên AWS Console & cấu trúc báo cáo Tuần 1 | Gemini (Antigravity) | Hỏi đáp về luồng Webhook + HMAC + SQS/DLQ, tạo file XML `architecture-v1.drawio` dùng icon AWS, tìm cách xử lý lỗi SCP `resource-explorer:ListResourceTypes` bằng AWS CloudShell CLI | Mở `architecture-v1.drawio` trên `app.diagrams.net` kiểm tra từng khối/mũi tên và tự xuất PNG; tự thực hành tạo và kiểm tra từng tài nguyên trên AWS Console (`us-east-1`), tự chạy lệnh `aws resourcegroupstaggingapi get-resources` trên CloudShell và đối chiếu toàn bộ ảnh minh chứng |
