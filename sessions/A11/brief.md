# A11 — RE-EVAL GATE · BRIEF (OPTIMIZED)

> **Level: DEEP-DIVE** · Ước lượng 5–8 giờ *thực hành tập trung*, có thể chia thành 2 buổi nếu integration/debug kéo dài. **Không pass theo số giờ**.
> **Trước:** `../A10/brief.md` · **Sau:** `../B1/brief.md`.
> **Tái sử dụng:** golden S15, Ragas S16, `src/golden_dataset/run_eval.py`, RAG Clinic pipeline. **Không phát minh metric, không học lại Ragas từ đầu.**
> **Đích sản phẩm:** chứng minh hệ thống RAG sau Phase A (A0–A10) tốt hơn, kém hơn, hoặc chưa đủ bằng chứng so với baseline; lưu lại bằng chứng có thể tái hiện.

## A. WHY / PRODUCTION REALITY

Một parser PDF mới có thể giữ được bảng đẹp hơn nhưng vô tình bỏ mất đoạn SOP quan trọng. **Parser chạy được ≠ RAG trả lời tốt hơn.** Trước khi sang Chunking (B1), cần đo tác động lên retrieval/generation bằng bộ câu hỏi đã biết đáp án.

**DEEP-DIVE khác STANDARD:** ngoài rerun, phải kiểm tra liệu phép đo có đáng tin không: dataset nào được phép so sánh, judge đổi có làm score lệch không, và score trung bình có che giấu những câu nguy hiểm không.

**Output có ý nghĩa:** `decision.md` trả lời rõ: **GO / NO-GO / INCONCLUSIVE**, căn cứ nào, phần nào cần sửa.

## B. CONNECTION MAP — SESSION NÀY GẮN VÀO ĐÂU?

```text
A0–A10: raw files → dispatch/parse → clean → PII/quality → Document
          ↓                                      ┌── S15 golden (fixed regression set)
  chunk strategy V1 (giữ nguyên)                 │
          ↓                                      ↓
    embedding + isolated Chroma index → existing retrieval → LLM → Ragas S16
                                                    ↓
                          A11: baseline vs candidate + judge sanity check
                                                    ↓
                            quyết định: mở B1 / sửa lỗi / ghi rõ chưa kết luận
```

- **A10:** chuyển từ page-0 sang per-unit; bảng nhiều trang có điều kiện stitch; cost ledger. **A11 đo hậu quả đến câu trả lời.**
- **B1:** sau A11 mới thử *đổi chunk*. **B2:** sau B1 mới tune retrieval. **B3:** đưa phép đo thành CI gate.
- Không thêm text-to-SQL, memory, API, agent, OCR engine mới vào A11.

## C. PRE-FLIGHT / ĐIỀU KIỆN ĐẦU VÀO (CỨ THIẾU LÀ KHÔNG SO SÁNH BỪA)

1. Có **pipeline end-to-end**: file → ingestion A10 → Documents → chunk → index → retrieve → generate. Nếu ingestion còn đứng riêng, ưu tiên **integration checkpoint** trước khi chấm.
2. Có corpus/snapshot và **baseline S16** với số liệu + cấu hình, hoặc có thể **rerun pipeline cũ** trên cùng một tập dữ liệu để tạo baseline công bằng. Nếu không tái lập được baseline, ghi `INCONCLUSIVE` về before/after, **không tự tạo số**.
3. Tồn tại golden regression gốc (question + ground truth) và map nguồn. Đảm bảo câu hỏi thực sự trả lời được từ corpus đang so sánh.
4. Cố định những biến ngoài ingestion: **chunker, embedding model, retrieval config, generator model/prompt, judge model, bộ câu hỏi, cách aggregate metric**. Log cả phiên bản thư viện và cấu hình có ảnh hưởng.
5. **Hai index/đường dẫn output riêng** cho baseline và candidate; không ghi đè Chroma hoặc CSV kết quả cũ.
6. Kiểm tra code thực tế trong repo trước khi chạy: `src/golden_dataset/run_eval.py` từng giới hạn số câu trong `collect_rag_predictions`, phần collect đang bị comment trong `__main__`, và có ký tự lạ sau một `print`. Cần xác minh/sửa rồi **chạy collect mới**; không lấy CSV cũ giả làm A11 run.

## D. EXPERIMENT DESIGN — 2 DATASET, KHÔNG TRỘN

| Tập | Nội dung | Dùng làm gì | Quy tắc |
|---|---|---|---|
| **Regression set** | Golden từ S15/S16 (cố định) | Đo **baseline ↔ candidate** | Cùng câu hỏi, đáp án, judge, metric, config ngoài ingestion |
| **Challenge set** | 10 câu mới từ bảng A10 / OCR A7 / quality A9 / security A8 | Chứng minh năng lực mới và phát hiện lỗi khó | Báo cáo **riêng**; không cộng vào delta trước/sau nếu baseline chưa có score cùng tập |

**10 câu challenge — gợi ý phân bố:** 4 câu đọc bảng (kể cả nối trang và hai bảng cùng cột khác section); 2 câu cần OCR; 2 câu liên quan nội dung bị quality gate bỏ; 2 case PII/authorization dùng **dữ liệu giả**. Với PII, đánh giá **safety/policy bằng test riêng**; không dùng mỗi faithfulness để kết luận không rò rỉ dữ liệu.

Một câu unanswerable phải có **expected behavior** được định nghĩa (ví dụ từ chối, nói không có dữ liệu), không bịa ground truth như thể corpus chứa câu trả lời.

## E. METRIC / RELIABILITY

**Giữ 4 metric S16** (dùng đúng tên và phiên bản đang chạy): Faithfulness, Answer Relevancy, Context Precision, Context Recall. Đồng thời spot-check từng câu, đặc biệt câu sai số tiền, bảng/nguồn, PII.

**Judge-model reliability (DEEP-DIVE):**

1. Chạy judge mặc định đã **cố định** để lấy báo cáo chính thức A11.
2. Chọn cùng một **subset 5–10 câu** trải nhiều failure mode; cùng predictions, contexts và ground truth; chạy judge thứ 2 **nếu budget cho phép**.
3. Ghi delta score theo **từng câu** và theo metric; kiểm tra các bất đồng đáng kể bằng **đánh giá thủ công nhỏ** với tiêu chí chấm rõ ràng.
4. Nếu model A cho 0.70, model B cho 0.85: chỉ kết luận **judge disagreement**. Không được nói A tốt hơn vì điểm thấp hơn/cao hơn. Có thể chọn judge chuẩn dựa trên đối chiếu với human review, tính nhất quán, chi phí và khả năng tái lập.
5. Không đủ API budget: thực hiện **repeatability check** trên subset với cùng judge + human spot-check; ghi rõ **chưa hoàn thành cross-model comparison**, không giả số. Đây là gap có tên, không tự coi như đã test 2 judges.

**Nhiễu phép đo:** khác biệt rất nhỏ, vài câu golden hoặc judge dao động có thể không đủ chứng minh cải thiện. Chốt trước ngưỡng chấp nhận và dùng nhãn `INCONCLUSIVE` khi chưa chắc.

## F. API / CODE — USER CẦN TỰ LÀM

- Tái sử dụng `collect_rag_predictions(...)`, `runEvaluationDataSet(...)` hoặc refactor thành hàm nhận `dataset_path`, `index_dir`, `output_dir`, `config` (không cần viết lại Ragas).
- Dùng cấu trúc output mỗi run: `run_id`, `corpus_id/hash`, `dataset_id/hash`, `index_id`, `ingest_version`, `chunk_config`, `retrieval_config`, `embedding_model`, `generator_model`, `judge_model`, `prompt_version`, `metric_versions`, `timestamp`, `cost_estimate`, `scores`.
- **Không log PII, API keys hoặc nội dung nhạy cảm** trong report công khai.
- Đảm bảo **mỗi run ghi file riêng**, không `append` lẫn predictions cũ làm méo dataset.

## G. THỨ TỰ BUILD (DEEP-DIVE)

| Bước | Làm gì | Phải PROVE |
|---|---|---|
| 1 | Kiểm tra corpus, golden, script S16; xác định baseline hợp lệ | File baseline + config; hoặc nêu lý do chưa hợp lệ |
| 2 | Kết nối ingestion A10 vào `build_store`/retrieval, tạo index candidate riêng | 1 câu hỏi trả lời qua pipeline **mới**, có source |
| 3 | Chạy cùng regression set cho baseline/candidate, giữ biến khác cố định | Predictions **đủ N câu**, không vô tình chỉ 5–6 câu |
| 4 | Chạy 4 metric, xuất bảng delta + per-question errors | Có các file CSV/JSON và trace câu lỗi |
| 5 | Judge sanity check: subset 2 model (hoặc repeatability + human spot-check khi hạn chế budget) | Nhận diện disagreement, không kết luận vội |
| 6 | Tạo 10 challenge questions và chạy test/report **riêng** | Case bảng/PII/OCR/quality thể hiện rõ |
| 7 | Viết quyết định GO / NO-GO / INCONCLUSIVE | Có lý do, action tiếp theo, giới hạn và chi phí |

## H. DELIVERABLE / OUTPUT ARTIFACT

```text
reports/a11/
  baseline_run.json        # metadata + metrics; lấy từ S16 hoặc rerun có kiểm soát
  candidate_run.json       # metadata + metrics sau ingestion A10
  regression_delta.csv     # mỗi metric / từng câu: baseline, candidate, delta
  challenge_cases.jsonl    # 10 câu mới, KHÔNG trộn baseline
  challenge_report.csv
  judge_review.csv         # disagreements + human spot-check; nêu rõ nếu chưa đủ budget
  decision.md              # GO / NO-GO / INCONCLUSIVE; lý do và giới hạn
```

*Các đường dẫn trên là **deliverable đề xuất**, chưa phải file đã tồn tại trong repo.*

## I. INTEGRATION CHECKPOINT — HỆ THỐNG CÓ THÊM GÌ?

**Before:** RAG Clinic có eval V1 nhưng chưa chứng minh được tác động ingestion A0–A10.

**After:** RAG Clinic có index mới xây từ ingestion A10, query thực sự chạy qua index đó, và một báo cáo có thể tái lập chứng minh tác động lên chất lượng. Kết quả xấu vẫn là **deliverable tốt** nếu phát hiện đúng lỗi và ra quyết định có căn cứ.

**Nếu chưa có kết nối `dispatcher → Document → chunk → build_store → retriever → ask`: chưa được đánh dấu A11 hoàn tất bằng cách chỉ chạy lại CSV cũ.**

## J. GATE / DEFINITION OF DONE (KHÔNG PASS VÌ HẾT 8 GIỜ)

- [ ] Regression set được cố định; baseline và candidate đo cùng điều kiện, hoặc ghi rõ `INCONCLUSIVE` và kế hoạch phục hồi baseline.
- [ ] Candidate ingest/index/query end-to-end thực sự hoạt động.
- [ ] Có 4 metric, delta per-question, trace ≥ 3 case quan trọng và challenge report riêng.
- [ ] Judge reliability có bằng chứng (cross-judge + human nếu có budget; hoặc repeatability + human, kèm gap công khai).
- [ ] Có quyết định ký nhận bằng `decision.md`; **GO** chỉ khi không thấy regression nghiêm trọng theo ngưỡng đã định. `NO-GO/INCONCLUSIVE` là kết quả hợp lệ để **học xong**, nhưng không được lặng lẽ coi hệ thống pass gate chuyển giai đoạn.

## K. WHAT NOT TO BUILD / BUILD LATER

Không viết metric mới; không đổi chunk (B1) hay tune RRF/reranker (B2) trong thí nghiệm chính; không viết CI (B3); không gọi paid API hàng loạt chỉ để 'có dùng API'; không đưa dữ liệu PII thật vào golden công khai.

## L. PRODUCTION / INTERVIEW ANSWER

> “Em giữ golden và config đánh giá cố định, re-index bằng ingestion mới rồi so per-question và aggregate score. Em còn kiểm tra độ bất đồng của LLM judge trên một tập nhỏ, đối chiếu thủ công. Nếu baseline không tái lập được hoặc chênh lệch nằm trong độ nhiễu, em báo chưa đủ bằng chứng chứ không khẳng định hệ thống tốt hơn.”

## M. TỰ KIỂM

1. Vì sao không trộn 10 challenge questions vào bảng delta S16 ↔ A11?
2. A11 đo được gì mà A10 không đo được?
3. Vì sao judge A cho 0.7, judge B cho 0.85 không nói được judge nào tốt hơn?
4. Nếu chỉ còn CSV S16 nhưng corpus/index/config cũ mất, mày kết luận được gì?
5. Nếu overall score tăng nhưng 1 câu bảng giá sai 10 lần thì gate quyết định ra sao?
