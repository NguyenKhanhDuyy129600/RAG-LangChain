# B2 — RETRIEVAL REGRESSION · BRIEF (OPTIMIZED)

> **Level: STANDARD** · Ước lượng 4 giờ thực hành, cho phép kéo dài khi debug/integration cần thiết; **không pass chỉ vì đủ giờ**.
> **Trước:** `../B1/brief.md` · **Sau:** `../B3/brief.md`.
> **Tái dùng:** code S9–S12 tại `src/pipeline/retriever.py`, `src/pipeline/reranker.py`, golden/eval A11, chunk config B1.
> **Đích sản phẩm:** kiểm chứng/tune vừa đủ retrieval trên corpus/chunk đã chọn và **khóa config có bằng chứng**.

## A. WHY / PRODUCTION REALITY

Khi chunk đổi, phân bố từ khóa và số lượng candidate thay đổi. BM25, vector, RRF và reranker có thể trả các tài liệu khác so với trước, dù code vẫn chạy. B2 kiểm chứng **retrieval có đủ tốt cho use case clinic không**; không học lại BM25/RRF/reranking lý thuyết từ đầu.

**STANDARD không phải học nông:** code chạy, config được kiểm chứng, trace một câu qua 4 bước và phân tích regression. Độ sâu nằm ở quyết định có bằng chứng, không phải số kỹ thuật mới.

## B. CONNECTION MAP

```text
A11: corpus đã ingest + golden/eval baseline
                  ↓
B1: chunk winner (có thể là baseline cũ) + index đã khóa
                  ↓
B2: query → BM25 ─┐
                  ├→ RRF → rerank → contexts → answer → eval
            vector┘
                  ↓
       config được lựa chọn + regression report + trace
                  ↓
B3: automated quality gate for future changes
```

**Điểm so sánh chính:** cấu hình retrieval *as-is trên chunk B1* so với các cấu hình chỉnh trong B2. **Mốc A11** dùng làm historical reference, vì A11 dùng chunk cũ; khi so A11 cần ghi rõ chunking đã thay đổi.

## C. WHAT TO HOLD CONSTANT / WHAT MAY CHANGE

| Giữ cố định | Được chỉnh có kiểm soát |
|---|---|
| Corpus / index B1, golden regression, embedding, generator prompt/model, judge/config eval | BM25 `top_n`, vector `k`, RRF cut-off/weights **nếu code hiện có hỗ trợ**, rerank `top_n` |

- **Không mặc định code RRF hiện hỗ trợ weight.** Nếu chưa có, đừng nâng cấp RRF chỉ để đủ checklist; bắt đầu bằng `top_n`, `k`, `rerank top_n` sẵn có.
- **Không đổi nhiều tham số cùng lúc** khi cần truy nguyên nguyên nhân. Dùng một baseline và 2–3 candidate có lý do, không grid-search hàng chục tổ hợp.
- Nếu dùng query fusion hiện có, **khóa số lượng query và model/prompt**; nếu quá tốn tiền, ghi rõ so sánh retrieval-only và generation eval khác nhau ở đâu.
- Cẩn thận BM25/Vector khi đổi chunk: benchmark phải trỏ tới **cùng index winner B1**, không còn store cũ.

## D. THỰC TẾ CODE CỦA REPO — CHECK TRƯỚC KHI TUNE

Repo hiện có `bm25_search`, `get_retriever`, `rrf_fuse` trong `src/pipeline/retriever.py` và `reranker` ở `src/pipeline/reranker.py`.

Các kỹ thuật cần hiểu để kiểm soát chất lượng:

- BM25 hiện dùng `.split()` đơn giản để token hóa: đủ làm baseline, nhưng có thể yếu với tiếng Việt; **không tự thêm tokenizer mới nếu chưa có test failure liên quan**.
- `rrf_fuse` hiện dùng `page_content` để gộp các kết quả trùng. Hai chunk có nội dung giống nhau nhưng nguồn khác có thể bị gộp; cần ghi nhận rủi ro **mất identity/source** và bổ sung test nếu ảnh hưởng kết quả. ID ổn định là hướng xử lý khi đã chứng minh lỗi, không phải bắt buộc refactor toàn hệ thống trong B2.
- `src/golden_dataset/run_eval.py` đang có cách collect riêng. B2 **tái sử dụng harness đã ổn định ở A11**, không dựa vào CSV cũ để so config mới.

## E. INPUT → PROCESS → OUTPUT

| | Nội dung |
|---|---|
| **Input** | Index/config B1; golden regression; `src/pipeline/retriever.py`, `reranker.py` |
| **Process** | As-is → truy vấn có trace → thay config từng bước → eval cùng tập câu |
| **Output** | Config retrieval được chọn, bảng per-question trước/sau, các câu regression và reasoning |

## F. MEASUREMENT / DECISION RULE

**Nên có cả quality và vận hành:**

- Quality: Context Recall/Precision (S16), Faithfulness/Answer Relevancy; per-question recall/source correctness trong case bảng giá/SOP.
- Operations: retrieval latency, rerank calls, estimated cost/token (nếu API trả phí được dùng).
- Risk: câu nào bị mất bằng chứng quan trọng; source/citation metadata có đúng không.

**Phân loại kết quả:**

- `KEEP AS-IS`: cấu hình cũ trên chunk B1 đã đạt target, tuning không tạo lợi ích đủ lớn.
- `TUNE`: một cấu hình khác cải thiện rõ, không làm hỏng case critical.
- `REGRESSION`: chất lượng giảm đáng kể hoặc mất source; rollback hoặc ghi vấn đề để xử lý trước khi ship.
- `INCONCLUSIVE`: ít dữ liệu/score dao động; cần thêm case hoặc human review.

**Không bắt buộc mọi metric >= A11 theo phép so tuyệt đối.** A11 và B2 có thể khác chunk/index; cần quan sát cả trade-off, judge noise và critical-case policy. Không hạ threshold im lặng chỉ để pass.

## G. THỨ TỰ BUILD (STANDARD)

| Bước | Làm gì | PROVE |
|---|---|---|
| 1 | Khóa B1 winner + golden + S16/A11 judge/config | Có config/snapshot và baseline B1 |
| 2 | Chạy as-is và trace **ít nhất 1 câu** qua BM25 → vector → RRF → rerank | Biết chunk nào được giữ/mất và source nào |
| 3 | Xác định failure cụ thể để tune (ví dụ thiếu top-k, rerank làm mất SOP) | Có 1 hypothesis bằng trace, không tune theo cảm giác |
| 4 | Thử 2–3 candidate nhỏ (mỗi lần đổi 1 nhóm knobs) | Bảng metric/cost/latency so với as-is |
| 5 | Spot-check ≥ 3 câu: bảng giá, SOP, unanswerable | Không chỉ nhìn trung bình |
| 6 | Chốt KEEP/TUNE/REGRESSION/INCONCLUSIVE; cập nhật config thực sự chạy | Config được dùng trong RAG Clinic; smoke test pass |

## H. OUTPUT ARTIFACT

```text
reports/b2/
  experiment_config.json
  retrieval_trace.md          # BM25 → vector → RRF → rerank + metadata
  retrieval_comparison.csv    # as-is + candidates, metric/cost/latency
  regression_cases.md
  decision.md                 # KEEP/TUNE/REGRESSION/INCONCLUSIVE
src/pipeline/retriever.py     # chỉ sửa khi có lý do rõ
src/pipeline/reranker.py      # chỉ sửa nếu cần
```

*Các file báo cáo là đường dẫn đề xuất, không phải file đã tồn tại sẵn.*

## I. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

**Before:** đã chọn chunking ở B1, nhưng các tham số retrieval cũ chưa được xác nhận sau khi thay index.

**After:** RAG Clinic có **retrieval config chạy thật trên B1 index**, trace giải thích từng giai đoạn retrieval, và một quyết định có số liệu. Nếu không tune, `KEEP AS-IS` vẫn là kết quả hợp lệ khi chứng minh đã đạt mục tiêu.

## J. DEFINITION OF DONE

- [ ] Đo config as-is trên **đúng index B1** và cùng regression set.
- [ ] Có trace 1 câu và phân tích ≥ 3 câu quan trọng; đúng metadata/source.
- [ ] Có 2–3 candidate **hoặc** nêu rõ vì sao as-is đã đạt target và không cần tiêu ngân sách tuning.
- [ ] Có bảng chất lượng + cost/latency hoặc ghi rõ dữ liệu nào chỉ là estimate/chưa có.
- [ ] Có decision record, config đã tích hợp và smoke query end-to-end.
- [ ] Biết phát biểu: A11 thay ingest; B1 thay chunk; B2 kiểm soát retrieval; B3 tự động hóa gate.

## K. WHAT NOT TO BUILD / BUILD LATER

Không viết lại BM25/RRF từ đầu; không đổi chunk, embedding model, thêm HyDE/query rewrite, fine-tune reranker hay CI trong bài này. Chỉ mở rộng nếu trace failure chứng minh cần.

## L. PRODUCTION / INTERVIEW ANSWER

> “Sau khi cố định corpus và chunk config, em đo retrieval as-is rồi chỉ tune tham số đang gây lỗi qua trace. Em so per-question, quality và cost, giữ config đơn giản nếu đủ tốt; mọi thay đổi có benchmark và rollback.”

## M. TỰ KIỂM

1. Vì sao baseline gần nhất của B2 nên là as-is trên index B1, còn A11 là mốc lịch sử?
2. Tại sao `get_retriever(k=...)` khác số kết quả **sau rerank**?
3. RRF gộp theo nội dung có rủi ro gì với citation và source?
4. Nếu top-k tăng giúp recall nhưng latency tăng mạnh, quyết định thế nào?
5. Làm sao chứng minh config mày vừa chọn đã được RAG Clinic sử dụng?
