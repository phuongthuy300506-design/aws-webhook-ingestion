# Báo Cáo & Worklog Tuần 4 (26/12/2026 – 01/01/2027)

- **Đề tài:** Webhook Ingestion Service with Signature Verification and Queuing (Group: Serverless)
- **Môn học:** Cloud Computing (Đợt 2 – HK1 2026-2027)
- **GVHD:** Huỳnh Xuân Phụng
- **Video demo (9 phút 21 giây):** https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing
- **Báo cáo cuối kì (Word, cùng thư mục Drive):** [`Bao_cao_AWS_Webhook_Ingestion_cuoi_ki.docx`](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing)
- **Nhóm thực hiện:** `24110276` (Trưởng nhóm) – `24110058`
- **AWS Account ID:** `3210-2832-3624` | **Region:** `us-east-1`

---

## 1. Quy ước phối hợp thực tế & Phân chia Commit Tuần 4

- **Môi trường triển khai chung:** Nhóm tiếp tục dùng tài khoản AWS Academy Learner Lab (`Account ID: 3210-2832-3624`, Region `us-east-1`), role `LabRole`, 2 tag `Project = webhook-ingestion`, `Owner = le-phuong-thuy`. Tài nguyên chính được giữ tới khi quay xong demo, sau đó xóa toàn bộ.
- **Phân công Tuần 4 (theo lịch sử commit trên GitHub):**
  - **`24110276` (Trưởng nhóm) — Tổng thời gian: `10.1 giờ` (`tailoi1606-alt`):**
    - Đưa `cloudwatch-dashboard.json` về đúng thư mục `iac/`; chạy kiểm thử tổng thể và đo độ trễ trên CloudShell; gửi webhook thật từ GitHub test repo; triển khai lại hệ thống bằng CloudFormation (ảnh `01, 02a, 02b, 03` và 3 file output); script đo độ trễ `tests/measure_latency.py`; sơ đồ kiến trúc v2; demo phần webhook thật, kiểm thử, giám sát và chi phí; hoàn thiện báo cáo cuối kì.
  - **`24110058` — Tổng thời gian: `9.5 giờ` (`phuongthuy300506-design`):**
    - Lấy lại CloudWatch Logs và bổ sung báo cáo Tuần 3 theo góp ý GVHD; đối soát giám sát, tối ưu và thống kê chi phí (ảnh `04a, 04b, 05, 06` và 3 file output); kiểm tra lại cấu hình AWS trước khi demo; demo phần kiến trúc, tài nguyên AWS và IaC; dọn dẹp tài nguyên (ảnh `07, 08, 09` và `get-resources-empty.txt`); hoàn thiện worklog Tuần 4; cập nhật README.

### Danh sách commit Tuần 4

| Ngày giờ | Commit | Người commit | Nội dung |
|---|---|---|---|
| 28/12 12:49 | [`beae3eb`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/beae3eb) | `24110058` | Bổ sung output nguyên văn và mã commit vào `docs/week3-report-portal.md` |
| 28/12 12:55 | [`8407789`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/8407789) | `24110276` | Bỏ dấu cách thừa trong tên thư mục `iac` |
| 28/12 16:44 | [`81a3917`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/81a3917) | `24110058` | Ảnh `04a-alarms`, `04b-dashboard`, `05-cost-optimization`, `06-final-cost` |
| 28/12 16:46 | [`5fc089d`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/5fc089d) | `24110276` | Ảnh `01-final-test`, `02a-github-delivery`, `02b-dynamodb`, `03-iac-redeploy` |
| 28/12 16:48 | [`821e601`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/821e601) | `24110276` | `final-test.txt`, `latency.txt`, `describe-stacks.txt` |
| 28/12 16:48 | [`ae27bbb`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/ae27bbb) | `24110058` | `alarms.txt`, `cost-optimization.txt`, `week3-logs.txt` |
| 28/12 16:51 | [`2725d76`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/2725d76) | `24110276` | Script đo độ trễ `tests/measure_latency.py` |
| 29/12 20:39 | [`abb1f0c`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/abb1f0c) | `24110276` | Sơ đồ kiến trúc v2 (`.drawio`, `.png`) |
| 01/01 10:54 | [`1d2e2a0`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/1d2e2a0) | `24110058` | Ảnh `07-cleanup`, `08-get-resources-empty`, `09-final-cost-after-cleanup` và `get-resources-empty.txt` |
| 01/01 11:35 | [`514724f`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/514724f) | `24110058` | Worklog Tuần 4 |
| 01/01 11:36 | [`dc61143`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/dc61143) | `24110276` | Báo cáo tổng kết Tuần 4 |
| 01/01 12:05 | [`39cc89a`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/39cc89a) | `24110058` | Cập nhật README |
| 01/01 12:11 | [`dff3930`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/dff3930) | `24110058` | Bổ sung `docs/week1-report-portal.md` |
| 01/01 12:17 | [`6540a64`](https://github.com/phuongthuy300506-design/aws-webhook-ingestion/commit/6540a64) | `24110058` | Ảnh bổ sung cho báo cáo cuối kì `10` – `15` |

### Xử lý góp ý Tuần 3 của GVHD

| Góp ý | Cách xử lý | Trạng thái / Commit |
|---|---|---|
| 3 mục output còn để dấu dán | Bổ sung vào `docs/week3-report-portal.md`: output test và `describe-stacks` chép từ ảnh `w3/04`, `w3/07`; log ingest/processor lấy lại từ CloudWatch bằng `filter-log-events` | Đã xong – `beae3eb` |
| 2 mã commit còn trống | Tài liệu: `7c177e1`, `12a72db`, `57c1d2c`; 8 ảnh: `42356bf` | Đã xong – `beae3eb` |
| Thư mục `iac` dư dấu cách | Chuyển `cloudwatch-dashboard.json` về `iac/` | Đã xong – `8407789` |

---

## 2. Kết quả triển khai Tuần 4 (Testing, Cost, Cleanup & Demo)

| Hạng mục | Cách thực hiện trên AWS (`us-east-1`) | Kết quả kiểm chứng |
|---|---|---|
| **Overall testing** | Chạy lại `tests/test_week3_security.py` (7 nhóm kịch bản) trên hệ thống chính, 28/12 08:50:55 UTC | Đạt cả 7 nhóm: hợp lệ → `202`; trùng → `200 duplicate=true`; sai chữ ký → `401`; source lạ / JSON hỏng → `400`; replay thiếu token → `401`; burst 25 request → `{401: 12, 429: 13}`; event lỗi → `FAILED`, sau replay → `PROCESSED`, `replay_count=1` |
| **Tích hợp GitHub thật** | `push` trên `tailoi1606-alt/webhook-sandbox-test`, đối chiếu Delivery ID với `event_id` trong `WebhookEvents` | Delivery `361c26f6-029f-11f2-887e-2f0030c33e72` trả `202`, bản ghi cùng `event_id` có trạng thái `PROCESSED` |
| **Đo độ trễ** | `tests/measure_latency.py`: 20 webhook tuần tự, đo thời gian phản hồi `202` và thời gian xử lý `received_at` → `processed_at` | 20/20 được nhận và xử lý. Phản hồi: median 90 ms, p95 142 ms. Xử lý: median 44 ms, p95 109 ms |
| **IaC** | Triển khai lại `iac/template.yaml` (stack `w3test-webhook-stack`), 28/12 09:24:58 UTC | `CREATE_COMPLETE`, sau đó đã xóa stack |
| **Monitoring** | Dashboard `webhook-ingestion-dashboard`, 2 alarm | `webhook-dlq-not-empty` ở trạng thái `ALARM` do DLQ còn message; `webhook-lambda-errors` ở trạng thái `OK` |
| **Cost optimization** | Đặt thời hạn lưu CloudWatch Logs cho 3 Lambda; xóa stack thử ngay sau khi dùng | Cả 3 log group có thời hạn lưu 14 ngày |
| **Final cost** | Learner Lab budget | $0.5 / $50 (28/12 16:12, trước khi dọn dẹp); sau dọn dẹp: $1 / $50 (01/01/2027 10:45) |
| **Demo** | Video ≤ 10 phút, thấy Account ID, Region, thời gian | [Video demo](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing) (9 phút 21 giây): `24110058` từ 0:00, `24110276` từ 4:15 |
| **Resource cleanup** | Xóa toàn bộ tài nguyên, chạy `get-resources` | Trả về `[]` (01/01/2027 03:42:08 UTC). Secret `webhook/shared-secret` ở trạng thái chờ xóa, tự xóa hẳn ngày 08/01/2027 |

---

## 3. Appendix A – Weekly Worklog (Tuần 4: 26/12/2026 – 01/01/2027)

*(Số giờ do từng thành viên tự ước lượng sau khi làm xong, không bấm giờ.)*

### Sinh viên 1: `24110276` (Trưởng nhóm)

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 28/12 | Đưa `cloudwatch-dashboard.json` về đúng thư mục `iac/` theo góp ý GVHD | 0.1 | GitHub | `iac/cloudwatch-dashboard.json` (`8407789`) | Tên thư mục `iac` dư dấu cách nên link không mở được và git trên Windows báo `invalid path` → chuyển file về `iac/` |
| 28/12 | Chạy kiểm thử tổng thể (7 nhóm kịch bản); viết script và đo độ trễ với 20 webhook | 1.5 | CloudShell, API Gateway, Lambda, SQS, DynamoDB | `evidence/w4/01-final-test.png` (`5fc089d`); `final-test.txt`, `latency.txt` (`821e601`); `tests/measure_latency.py` (`2725d76`) | CloudShell báo `No such file` vì `measure_latency.py` chưa có trên repo → upload bằng Actions → Upload file rồi chuyển vào `tests/` |
| 28/12 | Gửi `push` thật từ GitHub test repo và đối chiếu Delivery ID với `event_id` trong `WebhookEvents` | 1.5 | GitHub Webhook, API Gateway, Lambda, DynamoDB | `evidence/w4/02a-github-delivery.jpg`, `02b-dynamodb.jpg` (`5fc089d`) | Không |
| 28/12 | Triển khai lại hệ thống bằng CloudFormation (`w3test-webhook-stack`), kiểm tra `CREATE_COMPLETE` rồi xóa stack | 1.0 | CloudFormation, S3, CloudShell | `evidence/w4/03-iac-redeploy.jpg` (`5fc089d`), `describe-stacks.txt` (`821e601`) | Không |
| 29/12 | Cập nhật sơ đồ kiến trúc v2: `X-Replay-Token`, throttling, chống trùng, Dashboard, Alarms, IaC | 2.0 | draw.io (AWS Icons) | `diagrams/architecture-v2.drawio`, `diagrams/architecture-v2.png` (`abb1f0c`) | Sơ đồ v1 vẽ Replay đọc từ DLQ, không đúng với code → v2 sửa thành Replay đọc DynamoDB rồi gửi message mới vào SQS |
| 01/01 | Demo phần webhook thật, kiểm thử, giám sát và chi phí | 2.0 | CloudShell, SQS, DynamoDB, CloudWatch, GitHub Webhook | [Video demo](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing) (từ 4:15) | Không |
| 01/01 | Hoàn thiện và commit báo cáo cuối kì | 2.0 | GitHub, Google Drive | [`Bao_cao_AWS_Webhook_Ingestion_cuoi_ki.docx`](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing), `docs/week4-report-portal.md` | Không |
| **Total** | | **10.1** | | | |

---

### Sinh viên 2: `24110058`

| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 28/12 | Lấy lại CloudWatch Logs của lần kiểm thử 25/12; bổ sung output nguyên văn và mã commit vào báo cáo Tuần 3 | 0.5 | CloudWatch Logs, CloudShell, GitHub | `docs/week3-report-portal.md` (`beae3eb`), `evidence/w4/week3-logs.txt` (`ae27bbb`) | Không |
| 28/12 | Đối soát Alarm, Dashboard; đặt thời hạn lưu log 14 ngày; thống kê chi phí | 2.0 | CloudWatch, CloudWatch Logs, Learner Lab | `evidence/w4/04a-alarms.png`, `04b-dashboard.png`, `05-cost-optimization.png`, `06-final-cost.jpg` (`81a3917`); `alarms.txt`, `cost-optimization.txt` (`ae27bbb`) | Không |
| 29/12 | Kiểm tra lại cấu hình AWS và chạy lại kiểm thử trước khi demo; quay demo phần kiến trúc, tài nguyên AWS và IaC | 2.5 | CloudShell, API Gateway, Lambda, SQS, DynamoDB, Secrets Manager, CloudFormation | [Video demo](https://drive.google.com/drive/folders/1pB_HYkf9x-QacONQZv7RXADVciyaUEed?usp=sharing) (0:00–4:15) | SQS trigger của `webhook-processor-fn` bị `Disabled` → bật lại, xác nhận `Enabled` rồi chạy lại kiểm thử đạt |
| 01/01 | Xóa toàn bộ tài nguyên, chứng minh bằng `get-resources` | 1.0 | API Gateway, Lambda, SQS, DynamoDB, S3, Secrets Manager, CloudWatch | `evidence/w4/07-cleanup.png`, `08-get-resources-empty.png`, `09-final-cost-after-cleanup.png`, `get-resources-empty.txt` (`1d2e2a0`) | Không |
| 31/12 – 01/01 | Hoàn thiện và commit worklog Tuần 4 | 2.5 | GitHub | `docs/week4-worklog.md` | Không |
| 01/01 | Đọc lại, chỉnh sửa và upload README (bản nháp do Claude soạn): video demo, sơ đồ v2, kết quả Tuần 4 | 1.0 | GitHub | `README.md` | Không |
| **Total** | | **9.5** | | | |

---

## 4. Appendix B – AI Usage Declaration (Tuần 4)

| Part of the work | AI tool | What you asked / used it for | How you checked and adapted the result |
|---|---|---|---|
| Câu lệnh CLI cho kiểm thử, tối ưu chi phí, dọn dẹp; script `tests/measure_latency.py` | Claude (Claude Code) | Hướng dẫn từng bước Tuần 4, viết script đo độ trễ | Nhóm tự chạy trên CloudShell, đối chiếu kết quả với DynamoDB và CloudWatch trên Console |
| Sơ đồ `architecture-v2` | Claude (Claude Code) | Vẽ lại từ v1 theo code và cấu hình hiện tại | Chạy lệnh trên CloudShell để so route, throttling, trigger, DLQ, alarm, dashboard thật với sơ đồ |
| Rà soát mã và minh chứng; báo cáo cuối kì (Word) và các sơ đồ trình tự, lưu đồ, trạng thái, mở rộng | Claude | Rà soát repo, soạn và chỉnh sửa báo cáo, vẽ sơ đồ, tra cứu tài liệu và đơn giá | Đối chiếu với AWS Console và tệp kết quả gốc |
| Worklog, báo cáo tổng kết Tuần 4, `README.md` | Claude (Claude Code) | Soạn bản nháp theo mẫu các tuần trước, kiểm tra link, commit và số liệu | Nhóm cung cấp phân công, số giờ và kết quả chạy thật; đối chiếu với lịch sử commit và `evidence/w4` |
| Kịch bản và chỉnh sửa video demo | Claude (Claude Code) | Soạn kịch bản; cắt khoảng lặng, ghép hai phần, tăng âm lượng, che email | Nhóm tự thao tác trên AWS, tự thuyết minh và quay màn hình |
| Xử lý lỗi trên AWS | Gemini | Hỏi cách xử lý lỗi trên AWS | Chạy lại trên AWS và kiểm tra kết quả |
