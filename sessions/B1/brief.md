# B1 — CHUNKING A/B · BRIEF (OPTIMIZED)

> **Level: DEEP-DIVE** · Ước lượng 5–8 giờ, có thể chia 2 buổi; **không pass chỉ vì đủ giờ**.
> **Trước:** `../A11/brief.md` · **Sau:** `../B2/brief.md`.
> **Tái dùng:** corpus sạch A11, golden regression, eval harness S16/A11; chunk baseline V1.
> **Đích sản phẩm:** quyết định **chiến lược chunk cho RAG Clinic**, dựa trên chất lượng *và* chi phí/độ phức tạp, có thể rollback.

## A. WHY / PRODUCTION REALITY

Một PDF SOP đã được parse đúng vẫn có thể khiến bot trả lời sai nếu chunk chia rời bước hướng dẫn khỏi tiêu đề, chunk quá lớn gây nhiễu, hoặc bảng kéo trang bị tách mất header. B1 kiểm nghiệm **cách chuẩn bị context trước khi embed**; không chọn theo hình thức đẹp/xấu của chunk.

**DEEP-DIVE:** không chỉ gọi ba thư viện. Mày phải làm thí nghiệm có kiểm soát, xem câu nào tốt/xấu hơn và lý giải vì sao một giải pháp đáng triển khai hay không.

## B. CONNECTION MAP

```text
A11: ingestion mới → Documents/Markdown + golden + fixed eval baseline
                                      ↓
B1: cùng Documents → [baseline V1 | parent-child | contextual prefix | semantic]
                                      ↓
          index riêng cho từng variant → cùng tập câu hỏi + retrieval/generation
                                      ↓
                 quality + cost/latency + failure-case analysis
                                      ↓
                           chọn config + rollback plan
                                      ↓
                     B2: tune BM25/vector/RRF/rerank
```

- **A11:** đánh giá ingest trên chunk nền V1. **B1:** chỉ đổi chunk/config liên quan trực tiếp đến cách chunk.
- **B2:** chưa tối ưu `k`, RRF, rerank trên winner. **B3:** chưa làm CI gate.
- **Không làm** RAPTOR, GraphRAG, HyDE, query rewrite nếu chưa có failure thực tế.

## C. CÁC PHƯƠNG ÁN BẮT BUỘC PHÂN BIỆT

| Phương án | Cơ chế | Điều gì cần quan sát |
|---|---|---|
| **Baseline V1** | Splitter cũ đang chạy | Điểm chuẩn; phải được giữ làm ứng viên thật |
| **Parent–child** | Embed/search **child**, lấy về **parent** để cung cấp đủ ngữ cảnh | Child hit đúng nhưng parent quá rộng? Quan hệ child→parent có đúng? |
| **Contextual prefix** | Giữ nguyên chunk nhưng gắn heading/source/section ở đầu | Có giảm mất ngữ cảnh không? Prefix có thêm nhiễu/cost? |
| **Semantic chunking** | Cắt theo độ chuyển chủ đề dùng embedding/model | Chất lượng, số lượng chunk, latency/chi phí tăng bao nhiêu? |

**Lưu ý kiểm soát biến:** Parent–child không chỉ đổi đoạn text; nó **thay đổi retrieval mapping** (child search → parent return). Ghi rõ khác biệt này để không khẳng định mọi delta là do kích thước chunk thuần túy.

## D. EXPERIMENT DESIGN — APPLES TO APPLES

1. **Corpus A11 cố định**, cùng bộ **regression set A11** và judge model. Không thêm/bớt tài liệu trong quá trình so.
2. Chạy **baseline + 3 variants**, mỗi variant có `index_dir` và config riêng; không overwrite cùng store.
3. Giữ embedding model, generator prompt/model, eval setup, retrieval knobs cố định **trong khả năng tương thích**. Nếu parent-child cần cơ chế retrieval riêng, khai báo thay đổi và không giấu nó trong điểm số.
4. So **per-question** (bảng PDF, SOP dài, thiếu heading) và aggregate score. Không chỉ chốt bằng 1 điểm trung bình.
5. Log thêm: `chunks_count`, `median_chunk_tokens`, `embedding_tokens/cost_estimate`, `index_time`, `retrieval_latency`, context tokens / request. Giá trị phải **đo hoặc ghi estimate rõ ràng**, không tự tạo giá.
6. Chốt **tiêu chí chọn trước** khi nhìn kết quả: không vi phạm safety/citation; quality là ưu tiên; khi score gần nhau thì ưu tiên đơn giản/rẻ/nhanh hơn.
7. Không kết luận cải thiện chắc chắn nếu số câu ít hoặc judge noise cao. Nếu hòa, ghi `TIE/INCONCLUSIVE` và giữ baseline hoặc làm thêm kiểm tra trọng điểm.

## E. INPUT → PROCESS → OUTPUT

| | Nội dung |
|---|---|
| **Input** | Normalized Documents từ ingestion A10/A11 + golden regression + baseline eval |
| **Process** | 4 variants → split/index → retrieve/answer → same eval → phân tích câu lỗi |
| **Output** | `chunking_comparison.csv`, traces, config đã chọn, lý do lựa chọn, khả năng rollback |

## F. API / CODE — MINIMUM CODE TO UNDERSTAND

- Tái dùng `src/ingestion/chunker.py`, `src/ingestion/build_store.py`, `src/golden_dataset/run_eval.py`.
- Parent–child: `ParentDocumentRetriever`/tương đương **theo đúng phiên bản LangChain đang cài**; không copy import path từ brief cũ khi package đã đổi.
- Contextual prefix: thêm heading/section/source vào **chunk cần embed** và kiểm tra không đưa PII trở lại.
- Semantic: `SemanticChunker`/tương đương; đo số chunk và cost thay vì giả định 'semantic tốt hơn'.
- User tự viết phần **glue/config/run comparison**, spot-check thông tin nguồn, tạo bảng so sánh; không viết lại embedding hay vector DB.

## G. THỨ TỰ BUILD

| Bước | Việc | PROVE |
|---|---|---|
| 1 | Khóa corpus/golden/eval config từ A11; ghi baseline V1 | Có metadata và score V1 |
| 2 | Chạy Parent–child, kiểm tra 2 truy vấn SOP | Nhìn được child hit → đúng parent |
| 3 | Chạy Contextual prefix, kiểm tra heading | Chunk có prefix đúng, không lẫn section |
| 4 | Chạy Semantic chunking, thống kê distribution | Đếm chunk + độ dài + thời gian |
| 5 | Rerun cùng eval cho 4 candidates; cost/latency | Bảng score & per-question + resource use |
| 6 | Chọn config theo rule đã định, **có thể chọn baseline** | Decision record nêu score, trade-off, caveats |
| 7 | Tích hợp config được chọn vào pipeline chính và chạy smoke query | Cùng code path RAG Clinic trả được câu hỏi + source |

## H. ACCEPTANCE / DECISION RULE

**Không ép một trong 3 kỹ thuật mới phải thắng.**

- **WIN:** cải thiện có ý nghĩa trên case mục tiêu, không giảm đáng kể các câu quan trọng; chi phí chấp nhận được.
- **KEEP BASELINE:** các lựa chọn mới không cải thiện đáng kể, hoặc cải thiện quá ít so với cost/complexity.
- **ROLLBACK:** lỗi structural/citation/safety hoặc retrieval không tương thích.
- **INCONCLUSIVE:** dữ liệu/độ tin cậy chưa đủ; ghi cần thêm golden/human check.

Không yêu cầu mọi metric phải `>= A11` tuyệt đối: metrics có noise và trade-off. Phải có **ngưỡng/rule được chốt trước** và ưu tiên failure case nghiêm trọng hơn average.

## I. DELIVERABLE / OUTPUT ARTIFACT

```text
reports/b1/
  experiment_config.json
  chunk_stats.csv              # baseline + 3 variants
  chunking_comparison.csv      # metric + per-question + cost/latency
  failure_cases.md
  decision.md                  # WIN / KEEP BASELINE / ROLLBACK / INCONCLUSIVE
src/ingestion/chunker.py       # cập nhật nếu có winner; ghi rõ rollback config
```

*Các path báo cáo là đề xuất, chưa cam kết tồn tại.*

## J. INTEGRATION CHECKPOINT — RAG CLINIC THÊM GÌ?

**Before:** RAG Clinic dùng chunker cũ, chưa biết parent–child/prefix/semantic có giúp dữ liệu mới không.

**After:** chunking config được lựa chọn có bằng chứng và được **cắm vào cùng pipeline** ingest → chunk → store → retrieval → answer. Nếu baseline thắng, hệ thống vẫn tiến bộ về **bằng chứng kiến trúc** và tránh thêm độ phức tạp không cần thiết.

## K. DEFINITION OF DONE

- [ ] Baseline + 3 candidates được chạy trên cùng corpus/golden, những biến khác có kiểm soát.
- [ ] Có trace child→parent, header prefix, semantic chunk count (không chỉ số Ragas).
- [ ] Có per-question analysis, resource/cost comparison và quyết định có lý do.
- [ ] Cấu hình được chọn **tích hợp RAG Clinic**, chạy ít nhất 3 smoke questions (bảng, SOP, không có dữ liệu).
- [ ] Có rollback config và danh sách caveats; không giả vờ metric ít câu = định lý.

## L. WHAT NOT TO BUILD / BUILD LATER

Không RAPTOR, GraphRAG, query transform, đổi embedding model, re-tune hybrid trong bài này; không cài thêm engine nếu baseline đủ tốt; không chọn mô hình phức tạp chỉ vì kỹ thuật mới.

## M. PRODUCTION / INTERVIEW ANSWER

> “Em chạy A/B trên corpus và golden cố định với baseline cùng ba chiến lược mới. Em xem cả chất lượng từng câu, số chunk, latency và cost. Em chỉ đổi chunking layer, ghi rõ ngoại lệ parent–child cần retrieval mapping khác; nếu cải thiện không xứng chi phí, em giữ baseline.”

## N. TỰ KIỂM

1. Vì sao parent-child không phải chỉ đổi chunk size?
2. Nếu semantic chunk tăng context recall 0.01 nhưng doubling index cost, nên chọn gì?
3. Khi nào prefix heading giúp, khi nào làm nhiễu?
4. Vì sao không được so chunk A trên corpus A11 với chunk B trên corpus cũ?
5. Làm sao biết config đã được nối vào chính RAG Clinic, chứ không phải demo rời?
