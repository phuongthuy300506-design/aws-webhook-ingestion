# Báo Cáo & Worklog Tuần 3 (19/12/2026 – 25/12/2026)

- **Đề tài:** Webhook Ingestion Service with Signature Verification and Queuing (Group: Serverless)
- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **AWS Account ID:** `3210-2832-3624` | **Region:** `us-east-1`

---

## 1. Quy ước phối hợp thực tế & Phân chia Commit Tuần 3

- **Môi trường triển khai chung:** Nhóm tiếp tục triển khai trên tài khoản AWS Academy Learner Lab (`Account ID: 3210-2832-3624`, Region `us-east-1`), tuân thủ `LabRole` cho 3 hàm Lambda và gắn đồng bộ 2 tag `Project = webhook-ingestion`, `Owner = le-phuong-thuy` cho toàn bộ tài nguyên (bổ sung tag cho `webhook-ingest-fn`, `webhook-replay-fn` và 2 CloudWatch Alarms).
- **Phân công thực tế Tuần 3 (khớp lịch sử commit trên GitHub):**
  - **`24110276` (Trưởng nhóm) — Tổng thời gian: `10.0 giờ` (`tailoi1606-alt`):**
    - Phụ trách toàn bộ phần nâng cấp bảo mật code Lambda (`src/ingest/lambda_function.py` chống trùng lặp `attribute_not_exists(event_id)`, validate `source` + JSON `<= 256KB`, TTL cache 300s; `src/replay/lambda_function.py` bảo vệ bằng `X-Replay-Token`, giữ nguyên payload gốc DynamoDB); viết script test `tests/test_week3_security.py`; viết template IaC `iac/template.yaml` (dùng `LabRole`) & `iac/cloudwatch-dashboard.json`; gắn GitHub Test Repo Webhook thật (`webhook-sandbox-test`); trực tiếp vận hành CloudShell xử lý các lỗi thực tế (bật lại SQS Trigger `Disabled`, dọn secret key thừa, thêm tag 2 Lambda & Alarms, validate & deploy thử `w3test-webhook-stack` `CREATE_COMPLETE` rồi xóa sạch); tổng hợp tài liệu `README.md`, `docs/week3-worklog.md`, `docs/week3-report-portal.md` và chụp 4 ảnh minh chứng (`02, 04, 07, 08`).
  - **`24110058` — Tổng thời gian: `8.5 giờ` (`phuongthuy300506-design`):**
    - Phụ trách phối hợp chuẩn bị và đối soát trên AWS Console (`3210-2832-3624`, `us-east-1`): chuẩn bị cấu trúc secret mở rộng (`replay_token`, `payment_webhook_secret`), kiểm tra cấu hình Rate Limiting / Throttling stage `$default` trên API Gateway (`Rate=5`, `Burst=5`), đối soát dữ liệu sự kiện GitHub/Payment/Replay trên DynamoDB `WebhookEvents`, theo dõi CloudWatch Dashboard (`webhook-ingestion-dashboard`) và trạng thái `In alarm` của `webhook-dlq-not-empty`, chuẩn hóa và commit bộ 4 ảnh AWS Console (`01, 03, 05, 06`) lên `evidence/w3/`.

---

## 2. Kết quả triển khai Tuần 3 (Integration, Security, CloudWatch & IaC)

| Hạng mục | Cấu hình / Triển khai trên AWS (`us-east-1`) | Kết quả kiểm chứng |
|---|---|---|
| **Integration (Sandbox thật)** | Nối GitHub Test Repo (`tailoi1606-alt/webhook-sandbox-test`) vào `/webhook/github` + mô phỏng Sandbox Payment vào `/webhook/payment` | Cả sự kiện GitHub `ping`, `push` thật và Payment sandbox đều trả `202 Accepted` và xử lý thành `PROCESSED` trong `WebhookEvents` |
| **Security & Idempotency** | `ConditionExpression="attribute_not_exists(event_id)"`; `ALLOWED_SOURCES={"github","payment"}`; JSON `<= 256KB`; `X-Replay-Token` trên `/replay/{event_id}`; API Gateway Throttling (`Rate=5`, `Burst=5`) | Trùng `X-GitHub-Delivery` → `200 duplicate=true`; sai HMAC → `401`; source lạ / JSON hỏng → `400`; `/replay` thiếu token → `401`; burst 25 request → `{401: 11, 429: 14}` |
| **Monitoring (CloudWatch)** | Dashboard `webhook-ingestion-dashboard` (4 widgets) + 2 Alarms (`webhook-dlq-not-empty`, `webhook-lambda-errors`) | `webhook-dlq-not-empty` chuyển trạng thái `ALARM` (`In alarm`) khi test `simulate_fail`; Logs ghi nhận đầy đủ `[REJECTED]`, `[ACCEPTED]`, `[FAILED]`, `[PROCESSED]` |
| **Automation / IaC (`iac/`)** | CloudFormation `iac/template.yaml` (dùng `LabRole`, S3 `webhook-ingestion-artifacts-24110058`, không tạo IAM Role mới) + `iac/cloudwatch-dashboard.json` | `validate-template` pass; deploy stack thử nghiệm `w3test-webhook-stack` đạt `CREATE_COMPLETE`, sau đó đã `delete-stack` dọn sạch |

---

## 3. Appendix A – Weekly Worklog (Tuần 3: 19/12/2026 – 25/12/2026)

### Sinh viên 1: `24110276` (Trưởng nhóm)

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 20/12 | Phân tích lỗ hổng Tuần 2 (mở công khai `/replay`, thiếu idempotency, thiếu validation payload) và thiết kế giải pháp bảo mật + kịch bản test Tuần 3 | 2.0 | API Gateway, Lambda, DynamoDB, Secrets Manager | `docs/week3-worklog.md` | Cần chống replay/duplicate mà không phá luồng GitHub thật → thiết kế `ConditionExpression="attribute_not_exists(event_id)"` và token `X-Replay-Token` trong Secrets Manager |
| 22/12 | Cập nhật `src/ingest/lambda_function.py` & `src/replay/lambda_function.py`, viết script `tests/test_week3_security.py` kiểm thử đủ 8 kịch bản | 2.5 | Lambda (`webhook-ingest-fn`, `webhook-replay-fn`) | `src/ingest/lambda_function.py`, `src/replay/lambda_function.py`, `tests/test_week3_security.py` | Khi `?fix=true` tránh ghi đè payload gốc trong DynamoDB → chỉ sửa bản sao gửi sang SQS; đặt TTL 300s cho secret cache |
| 24/12 | Viết `iac/template.yaml` (CloudFormation dùng `LabRole`, S3 bucket Tuần 1, API Gateway Throttling, Alarms) và `iac/cloudwatch-dashboard.json` | 2.5 | CloudFormation, S3, CloudWatch, IAM (`LabRole`) | `iac/template.yaml`, `iac/cloudwatch-dashboard.json` | Nếu đặt cứng tên Secret trong CFN sẽ kẹt khóa 7 ngày khi xóa/deploy lại → để CFN tự sinh tên Secret và thêm `DependsOn` cho stage `$default` |
| 25/12 | Tạo GitHub Test Repo (`webhook-sandbox-test`) gắn Webhook thật; chạy CloudShell deploy, bật Throttling, dựng Dashboard/Alarms, chạy `test_week3_security.py`, validate/deploy thử `w3test-webhook-stack` rồi xóa sạch; viết báo cáo Tuần 3 | 3.0 | GitHub Webhook, CloudShell, CloudWatch, CloudFormation, Tagging API | `evidence/w3/02-github-webhook-delivery.png`, `04-security-tests-cli.png`, `07-iac-validate-deploy.png`, `08-tags-and-labrole-audit.png`, `docs/week3-report-portal.md` | Gặp 4 lỗi thực tế: (1) AWS CLI bị kẹt `less` pager → đặt `export AWS_PAGER=""`; (2) SQS Trigger đang `Disabled` từ cuối Tuần 2 → bật lại `--enabled`; (3) `filter-log-events` không có `--start-time` trả rỗng → thêm `--start-time`; (4) 2 Lambda & 2 Alarms thiếu tag → bổ sung bằng `tag-resource` |
| **Total** | | **10.0** | | | |

---

### Sinh viên 2: `24110058`

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 21/12 | Rà soát ràng buộc tài khoản Learner Lab (`3210-2832-3624`, `us-east-1`), chuẩn hóa danh sách key trong `webhook/shared-secret` (`github_webhook_secret`, `payment_webhook_secret`, `replay_token`) | 2.0 | Secrets Manager (`webhook/shared-secret`), IAM (`LabRole`) | `evidence/w3/01-apigw-throttling.png` | Tránh phát sinh thêm chi phí secret mới (`$0.40/tháng`) → gộp `replay_token` vào chung JSON `webhook/shared-secret` |
| 23/12 | Nghiên cứu bộ chỉ số CloudWatch cho HTTP API v2 (`Count`, `4xx`, `5xx`), Lambda và SQS/DLQ; thiết kế ngưỡng cảnh báo DLQ và Lambda Errors | 2.5 | CloudWatch Metrics, API Gateway, SQS | `iac/cloudwatch-dashboard.json` | HTTP API v2 dùng metric `4xx`/`5xx` và dimension `ApiId` (khác REST API v1 dùng `4XXError`/`ApiName`) → chỉnh lại đúng dimension |
| 25/12 | Thao tác đối soát trên AWS Console: kiểm tra Throttling stage `$default` (`5/5`), đối soát bảng `WebhookEvents` (GitHub `ping`/`push`, Payment, Replay), kiểm tra Dashboard và Alarm `In alarm`; chuẩn hóa & commit 4 ảnh Console lên GitHub | 4.0 | API Gateway, DynamoDB (`WebhookEvents`), CloudWatch Dashboard & Alarms, GitHub | `evidence/w3/01-apigw-throttling.png`, `03-github-dynamodb-logs.png`, `05-cloudwatch-dashboard.png`, `06-cloudwatch-alarms.png` | Lúc mở Dashboard mới chưa thấy số liệu ngay do độ trễ metric ~1 phút → chọn khung `1h` và Refresh để thu đủ 4 biểu đồ cùng trạng thái `In alarm` của `webhook-dlq-not-empty` |
| **Total** | | **8.5** | | | |

---

## 4. Appendix B – AI Usage Declaration (Tuần 3)

| Part of the work | AI tool | What you asked / used it for | How you checked and adapted the result |
|---|---|---|---|
| Nâng cấp bảo mật Lambda (`ingest`, `replay`), viết script test `tests/test_week3_security.py`, viết template `iac/template.yaml` & `iac/cloudwatch-dashboard.json` | Gemini | Hỏi giải pháp thêm idempotency DynamoDB, xác thực token `/replay`, viết template CloudFormation dùng `LabRole` không tạo IAM Role mới, và viết script test burst `429` + DLQ | Đọc hiểu từng thay đổi, tự sửa và cập nhật vào Secrets Manager trên Console, tự tạo GitHub Test Repo gắn webhook thật, tự chạy script kiểm thử & `aws cloudformation deploy` stack `w3test-webhook-stack` trên AWS CloudShell rồi xóa stack phụ |
| Gỡ lỗi vận hành CloudShell & hoàn thiện tài liệu Tuần 3 | Gemini | Hỏi nguyên nhân kẹt `less` pager, nguyên nhân `TEST 7b/7d` vẫn `QUEUED`, lỗi `filter-log-events` rỗng, thiếu tag ở 2 Lambda/Alarms và tổng hợp khung báo cáo | Tự bật lại SQS Event Source Mapping (`--enabled`), tự dọn key thừa trong secret, chạy lại script test pass đủ 7/7 ca, tự gắn tag bổ sung bằng CLI và đối chiếu trực tiếp trên Console & CloudShell |
