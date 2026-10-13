# A9 — Quality Gate + Metadata · OVERVIEW

> Đọc file này **trước** khi mở `A9_IMPLEMENTATION.md`. Không có code.
> Implementation: [`A9_IMPLEMENTATION.md`](A9_IMPLEMENTATION.md)
> Map: ô **Quality + metadata** trên `roadmap_docs/SYSTEM_MAP.md`.

## A. Big Picture

**Doanh nghiệp đang giải:** file đã qua parse/OCR và (nếu cần) PII vẫn có thể **rỗng, quá ngắn, hoặc chữ rác** (OCR fail nhẹ, encoding loạn). Embed thứ đó → retrieval nhiễu, bot trả lời từ “rác”. Ngoài ra chunk không gắn **metadata nguồn** thì khi bot trả lời không truy được “lấy từ đâu”.

**A9 nằm đâu:** sau có chữ + sau (hoặc cạnh) A8 PII. **Trước** embed / chunk. A9 **không** kiểm `qty × giá` khớp tổng hóa đơn — đó là **Auto Fill v0**.

```
Chữ đã có (+ có thể đã pass PII)
        │
        ▼
   ★ A9 quality: rỗng / quá ngắn / garbled? ──► fail → không embed (skip quality)
        │
        └── pass → gắn metadata 7 field → tiếp chunk / kho
```

**Nếu không có A9:** `ok=True` OCR + không PII vẫn có thể nhét đoạn 3 ký tự hoặc chuỗi `����` vào index.

---

## B. Before → Problem → After

| | Hệ đang thế nào |
|---|---|
| **Trước A9** | A7: `ok` = có chữ. A8: skip nếu PII. `DispatcherResult` có source/unit/tier… nhưng chưa schema chuẩn + chưa gate chất lượng text. |
| **Vấn đề** | “Có text” ≠ “đủ chất lượng để embed”. “Có field OCR” ≠ “số nghiệp vụ đúng” (Auto Fill). |
| **A9 thêm** | (1) Gate chất lượng text. (2) Metadata tối thiểu trên mỗi unit để provenance. |
| **Sau A9** | Text sạch-hợp-lệ hơn trước embed + biết nguồn. Chưa versioning (C4). Chưa cross-field tiền. |

```
TRƯỚC                                      SAU A9
chữ (+PII ok) ──► (có thể) embed           chữ ──► quality gate ──► fail → skip
                                                         │
                                                         └── pass + metadata → kho
```

---

## C. Input → Process → Output

| Bước | Dữ liệu | Việc | Không phải A9 |
|---|---|---|---|
| Vào | `str` text + ngữ cảnh dispatch (path, species, tier, …) | — | Không OCR lại; không Presidio lại |
| Xử lý | Text | Heuristic: empty / min-length / garbled-ratio | Không `qty×price` |
| Ra | Cho đi tiếp + **metadata 7 field** / hoặc skip quality | — | Không ACL; không version doc |

**Ba tín hiệu — đừng gộp** (bắt buộc nhớ)

| Tín hiệu | Chỗ | Nghĩa |
|---|---|---|
| Extraction / OCR success | A7 `ok` | Lấy được chữ |
| Text quality gate | **A9** | Chữ đủ “sạch/dài” để đưa vào index (theo ngưỡng demo) |
| Data correctness | **Auto Fill v0** | Số field nghiệp vụ khớp nhau (`qty×giá`, tổng…) |

Pass A7 + A9 **không** chứng minh hóa đơn đúng tiền.

---

## D. Connection Map

| Liên hệ | Vì sao dính A9 |
|---|---|
| **A7** | `ok` chỉ = có chữ; A9 hỏi chữ đó có đáng embed không. |
| **A8** | Không PII vẫn có thể rác. Có PII đã skip — A9 không thay PII. |
| **A6** | Clean giảm boilerplate; A9 vẫn cần ngưỡng rỗng/garbled sau clean. |
| **Auto Fill v0** | Cross-field sau A8+A9; A9 chỉ chốt mental model tách tín hiệu. |
| **A10** | Metadata `unit` (page…) phục vụ per-page sau. |
| **C4** | Versioning tài liệu — không làm ở A9. |
| **A11** | Đo retrieval sau khi quality/metadata đổi. |

---

## E. Production Reality

**Phổ biến:** quality filters (độ dài, ngôn ngữ, tỷ lệ ký tự lạ) + schema metadata bắt buộc trước vector write; đôi khi human review hàng xám.

**A9 mức tối thiểu:** vài heuristic + 7 field pydantic (hoặc tương đương) gắn lúc dispatch.

**Trade-off:** ngưỡng chặt → mất tài liệu ngắn hợp lệ; ngưỡng lỏng → rác lọt. Demo chọn ngưỡng **có chủ đích trên fixture**, không coi là luật ngành.

---

## F. Demo vs Production

| | Session A9 (demo) | Production |
|---|---|---|
| **Build** | Gate empty/min-length/garbled + schema 7 field trên kết quả dispatch | Ngưỡng theo corpus, language ID, quarantine queue |
| **Fixture** | Text rỗng / ngắn / rác + 1 file “sạch” đã có | Corpus thật, đa ngôn ngữ |
| **Cấm** | Coi pass A9 = đúng dữ liệu hóa đơn / production-ready | Quality ≠ correctness |

---

## G. Production Gap + Future Learning

| Gap nếu chỉ có A9 | Học ở |
|---|---|
| `qty×giá` / tổng lệch | **Auto Fill v0** |
| Đổi bản tài liệu theo thời gian | **C4** |
| Đo bot sau ingest mới | **A11** |
| Per-page cost / unit dài | **A10** |

**Overengineer — đừng làm ở A9:** LLM chấm “chất lượng”; train classifier rác; implement full hóa đơn validation trong A9.

---

Đủ bức tranh → giải thích lại data flow (3 tín hiệu) rồi mới [`A9_IMPLEMENTATION.md`](A9_IMPLEMENTATION.md).
