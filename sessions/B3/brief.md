# B3 — EVAL HARNESS = CI GATE · BRIEF (OPTIMIZED)

> **Level: DEEP-DIVE** · Ước lượng 5–8 giờ, có thể tách thành buổi local harness và buổi CI; **không pass theo đồng hồ**.
> **Trước:** `../B2/brief.md` · **Sau:** `../C1/brief.md`.
> **Tái sử dụng:** S16/A11 eval, golden regression, B1 chunk config, B2 retrieval config.
> **Đích sản phẩm:** có **cửa kiểm soát chất lượng tự động** cho RAG Clinic, vừa nhanh ở vòng dev, vừa có chất lượng LLM/RAG ở vòng release; chứng minh FAIL khi hệ thống bị làm hỏng.

## A. WHY / PRODUCTION REALITY

Thay `cleaner`, chunker hoặc retrieval config có thể làm bot mất đoạn bằng chứng mà unit test thuần Python không phát hiện. Nhưng gọi LLM-as-judge trả phí ở **mọi commit** thường tốn tiền, chậm và có noise. B3 phải giải quyết *cả hai*: có phanh đáng tin và chi phí vận hành hợp lý.

**DEEP-DIVE:** biến script eval thủ công thành harness có exit code, thresholds/versioning, regression fixture và automation; test cả đường **PASS** và **FAIL**. Không cần xây observability platform.

## B. CONNECTION MAP

```text
A11: baseline + judge/golden metadata + decision
B1: chosen chunk strategy + index config
B2: chosen retrieval config + trace
              ↓
B3: central test runner / thresholds / reports
              ├── DEV LANE (mỗi commit): unit + integration + fixture tests nhanh
              └── QUALITY LANE (PR/manual/nightly): fixed golden + Ragas / judge
                              ↓
                     PASS / FAIL / INCONCLUSIVE
                              ↓
                       C1 FastAPI service
```

A11 trả lời **lần này hệ thống tốt hơn hay tệ hơn?**; B3 trả lời **những lần thay code tiếp theo có bị regression không?**

## C. THIẾT KẾ HAI TẦNG — KHÔNG BẮT LLM JUDGE Ở MỌI COMMIT

| Lane | Khi nào | Nội dung | Giá |
|---|---|---|---|
| **Dev / Fast Gate** | Mỗi commit hoặc pull request | unit test, integration fixture, schema, source/PII rules, deterministic retrieval smoke (có thể fake/mock external API) | Thấp, chủ yếu local |
| **Quality / RAG Gate** | PR quan trọng, chạy tay trước release, hoặc nightly theo budget | Golden **cố định** + Ragas / judge model đã khóa, compare thresholds, báo cáo per-question | Có thể tốn API/embedding/index time |

- **Pre-commit:** chỉ chạy fast tests; pre-commit Ragas đầy đủ **không bắt buộc**, vì có thể mất thời gian và tiền.
- **GitHub Actions:** nên tích hợp thật (nếu repo có), fast lane tự động; quality lane có điều kiện (manual `workflow_dispatch`, nightly, hoặc PR an toàn có budget/secrets). Không chạy secrets tin cậy trong mã từ fork PR không đáng tin.
- Không 'mock' scores rồi gọi đó là quality eval thật: mock chỉ dùng **test logic gate PASS/FAIL**. Quality run phải đo pipeline thật trên corpus/golden đã định nghĩa.
- Nếu external API fail, report `INFRA_ERROR / INCONCLUSIVE`, **không báo quality PASS**. Nếu quality lane là required release gate thì không merge/release cho đến khi có đánh giá hợp lệ.

## D. THRESHOLDS / METRIC HYGIENE

Chốt file config theo kết quả **A11/B2 đã phê duyệt**. Những số sau chỉ là ví dụ hình thức, **không dùng mặc định**:

```json
{
  "dataset_version": "regression-v1",
  "judge_config_version": "judge-v1",
  "metrics": {
    "faithfulness": {"minimum": null},
    "context_precision": {"minimum": null}
  }
}
```

- `null` = **chưa cấu hình**, runner phải báo `UNCONFIGURED` và fail khi quality gate là bắt buộc; **không coi null = 0**.
- Threshold phải lấy từ baseline có ý nghĩa, đo đủ số câu, cân nhắc judge noise; **không ép delta 0.001 phải fail nếu dao động thống kê**.
- Quy tắc fail gồm: metric nghiêm trọng dưới ngưỡng, critical-case sai rõ (số tiền/safety/PII), thiếu nguồn nếu policy yêu cầu, thiếu câu golden hoặc dữ liệu đánh giá lỗi.
- Không sửa threshold sau khi xem số tụt để 'làm xanh'. Nếu thay đổi chính sách, cần **review có lý do, commit rõ, chạy lại baseline**.
- Ghi `dataset_hash`, `corpus_hash`, `index/config version`, `judge_model`, `generator_model`, `prompt_version`, `metric_lib_version`, thời gian, số câu, ước lượng chi phí.

## E. INPUT → PROCESS → OUTPUT

| | Nội dung |
|---|---|
| **Input** | Golden regression + pipeline config A11/B1/B2 + thresholds đã duyệt |
| **Process** | Runner non-interactive → evaluate → validate completeness → compare threshold + critical cases → exit code |
| **Output** | Local/CI PASS/FAIL/INCONCLUSIVE, machine-readable report + human-readable summary |

**Exit policy đề xuất:** `0=PASS`, `1=QUALITY_FAIL`, `2=CONFIG_OR_INFRA_ERROR`. Không bắt buộc đúng các số này, nhưng **không được trả 0 cho failed/inconclusive required gate**.

## F. API / CODE — MINIMUM TO UNDERSTAND

- Tái dùng `src/golden_dataset/run_eval.py` (refactor để có callable và CLI non-interactive) cùng cấu hình/golden S16/A11.
- `pytest` cho fast tests và logic gate; `GitHub Actions` cho remote CI khi có repo.
- User viết: parser `thresholds`, validate score keys + NaN/missing, so ngưỡng, tạo report, trả exit code, workflow yml đơn giản.
- **Không đặt API key trong repo**; env/secrets và tối thiểu quyền truy cập; tránh in raw user text/PII trong CI logs.
- Không phát minh metric mới hoặc viết lại Ragas, không dựng server API (C1).

## G. THỨ TỰ BUILD (DEEP-DIVE)

| Bước | Việc | Phải PROVE |
|---|---|---|
| 1 | Chốt golden fixed subset + thresholds từ A11/B2 + config snapshot | Cùng run có đủ N câu, không thiếu metric |
| 2 | Đưa eval script thành runner nhận args và non-interactive | 1 lệnh chạy được ở máy mới có config phù hợp |
| 3 | Implement score/threshold comparison + validate missing/NaN/errors | Case score thấp → exit non-zero; score thiếu → **không** pass |
| 4 | Unit tests kiểm tra logic gate với **mock scores có nhãn TEST** | PASS, FAIL, UNCONFIGURED, INFRA_ERROR đúng policy |
| 5 | Fast lane với integration fixture thật, không gọi paid judge | Code lỗi sạch/chunk/citation bị bắt ở mức có thể kiểm |
| 6 | Quality lane chạy **eval thật** trên subset cố định | Có report actual scores, run metadata, cost |
| 7 | Tích hợp GitHub Actions fast lane; quality lane manual/conditional | Hiển thị trạng thái thực, secrets không lộ |
| 8 | **Regression demonstration:** cố ý đổi fixture/config để làm test fail; sửa lại pass | Video/terminal log FAIL → PASS, phân biệt mock logic và quality run thật |

**Nếu GitHub Actions chưa đủ quyền/secrets:** giữ deliverable local + workflow định nghĩa rõ blocker; không ghi 'CI remote chạy thật' khi chưa chứng minh.

## H. OUTPUT ARTIFACT

```text
reports/b3/
  thresholds.json              # số thật đã khóa sau A11/B2
  fast_gate_report.txt
  quality_run.json             # results thật + config/version/cost
  regression_demo.md           # các bước FAIL → PASS + bằng chứng
  decision.md                  # release quality gate policy
scripts/run_eval_gate.py       # path đề xuất; entrypoint CLI
.github/workflows/quality.yml  # ví dụ, nếu triển khai GitHub Actions
```

*Đường dẫn mới mang tính **đề xuất**; tuân theo cấu trúc repo thực tế nếu khác.*

## I. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

**Before:** A11/B1/B2 đo/tune thủ công; sau commit mới không có cơ chế tự phát hiện regression.

**After:** repo có **1 lệnh kiểm tra quality có exit code**, cộng fast test chạy thường xuyên; mỗi thay đổi ảnh hưởng pipeline đều có đường kiểm tra minh bạch. CI remote chỉ được coi hoàn tất khi có job chạy thật; không chỉ có YAML.

Ví dụ lệnh phải do user chọn và ghi rõ trong README, **không giả định lệnh này đã tồn tại**:

```bash
python scripts/run_eval_gate.py --config reports/b3/thresholds.json
```

## J. DEFINITION OF DONE

- [ ] Golden/config/threshold version có nguồn gốc, không hardcode ngưỡng 0 vô nghĩa.
- [ ] Có 1 lệnh non-interactive; PASS trả 0, FAIL/CONFIG ERROR trả non-zero theo policy.
- [ ] Mock tests chứng minh logic PASS/FAIL/NA; **quality run thực** tách biệt.
- [ ] Fast lane không gọi paid LLM judge, chạy được trong quy trình dev hợp lý.
- [ ] Có report quality thật + case critical; không đổi judge/dataset một cách âm thầm.
- [ ] Có GitHub Actions fast lane **thực chạy** nếu repo có quyền; quality lane manual/conditional có scope rõ.
- [ ] Demo lỗi → FAIL và sửa → PASS; ghi rõ cái nào fake để test gate, cái nào số đo thực.
- [ ] README giải thích trigger, cost budget, giới hạn, secrets, ai được sửa ngưỡng.

## K. WHAT NOT TO BUILD / BUILD LATER

Không dựng Prometheus/Grafana; không chạy judge ở mọi keystroke/commit; không làm full MLOps platform; không đổi RAG model/chunk/retrieval trong B3; không hạ ngưỡng im lặng; không gộp lỗi network với quality regression.

## L. PRODUCTION / INTERVIEW ANSWER

> “Em tách CI thành fast deterministic tests và một quality evaluation lane. Quality lane dùng golden/judge/config được version và ngưỡng chốt trước; nếu score xuống hoặc critical case sai, pipeline fail. Nếu API lỗi hoặc thiếu dữ liệu em báo inconclusive/infra error, không giả PASS. Judge tốn tiền nên chạy có trigger phù hợp, không ở mọi commit.”

## M. TỰ KIỂM

1. A11 khác B3 ở chỗ nào?
2. Vì sao không chạy Ragas có paid judge tại mỗi commit?
3. Mock score kiểm thử điều gì, và tại sao không chứng minh chất lượng bot thật?
4. Khi API judge timeout, CI báo gì? Có được coi là quality pass không?
5. Nếu sếp yêu cầu giảm threshold, điều kiện phê duyệt/ghi log thế nào?
6. Làm sao chứng minh file YAML trên GitHub Actions đã thực sự chạy?
