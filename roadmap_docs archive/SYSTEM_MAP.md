# RAG Clinic — SYSTEM MAP

> Một bản đồ pipeline. Không phải bảng tiến độ (`ROADMAP_V2.md` giữ ngày / điểm GATE).
> Bốn trạng thái **không** thay thế nhau: concept · implemented · tested · production-ready.
> Chỉ sửa file này khi capability thật đổi (stub thành chạy, module được nối, gate mới). Không sửa vì pass wording hay hết buổi.

**Chú thích trạng thái**

| | |
|---|---|
| concept | Hiểu vì sao / data flow |
| implemented | Code trách nhiệm đó có trong repo |
| tested | PROVE/GATE đúng scope bài |
| production-ready | Dùng ngoài fixture được; gap đã đóng hoặc chấp nhận có chủ đích |

Ô để trống = chưa tới. `stub` = có chỗ trong code nhưng chưa làm việc thật.

## Luồng

```
File vào
  → [1] Probe loài          A1
  → [2] Cascade             A0
        T1 digital nhanh    A0 / A2
        T2 bảng / layout    A2 A3 A4
        T2 scan → OCR       A7   ← OCR+NFC (ok = có chữ)
        T3 trả phí          A0   ← đang stub, cấm API lúc học
  → [3] Fact vs embed       A5   (bảng giá; chưa gắn dispatcher)
  → [4] Clean text          A6   (chưa gắn dispatcher)
  → [5] PII                 A8   ← analyze text → skip embed (chưa redact/C7)
  → [6] Quality + metadata  A9   ← empty/min-len/`�` + IngestMetadata 7 field
  → [7] Chunk               B1 (nền V1 đã có)
  → [8] Retrieve + trả lời  S0–S16 / B2
  → [9] Eval                A11 / B3
```

Serve / agent (C, D) nằm sau eval — brief đã có trong `sessions/C*` / `sessions/D*` (`sessions/INDEX.md`); capability trên map chỉ cập nhật khi code thật đổi. Không thêm session ở đây.

## Ô capability (2026-10-15)

| Ô | Session | Capability thật trong repo | Trạng thái | Chưa phải production vì |
|---|---|---|---|---|
| Probe | A1 | `probe_pdf` trong `dispatcher.py` | concept, implemented, tested | Chỉ PDF; form = skip |
| Cascade | A0 | `dispatch_pdf` T0–T3 | concept, implemented, tested | T3 = `paid-stub`; `unit` page-0 |
| Layout digital | A2 | Docling khi layout/bảng | concept, implemented, tested | — |
| Bảng PDF | A3 | `extract_pdf_tables` | concept, implemented, tested | Chưa cắm hết vào dispatcher |
| Bảng HTML/DOCX/XLSX | A4 | `tables.py` | concept, implemented, tested | `header=k` theo từng file |
| Giá lookup vs embed | A5 | `price_routing.py` | concept, implemented, tested | Chưa nối bot; route production = C6, không keyword |
| Clean | A6 | `cleaner.py` | concept, implemented, tested | Footer đổi số trang = Build Later; chưa nối dispatcher |
| OCR | A7 | `ocr.py` + nhánh scan Docling/NFC | concept, implemented, tested | `ok` ≠ ingest-ready; page-0; chưa production-ready |
| PII | A8 | `pii.py` + `pii_skip_result` trước wr_md | concept, implemented, tested | Chỉ chặn (không redact/ACL); policy demo bỏ PERSON; chưa production-ready |
| Quality + metadata | A9 | `quality.py` + gate sau PII; `IngestMetadata` | concept, implemented, tested | Garble demo = `�`; chưa Auto Fill; chưa production-ready |
| Dài / eval | A10–A11 | chưa | — | — |
| Chunk + retrieve | S0–S16 | pipeline V1 | implemented (nền cũ) | Chưa re-eval sau ingest mới (A11) |

Không ô nào ở **production-ready**.
