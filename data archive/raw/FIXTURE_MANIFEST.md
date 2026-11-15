# Fixture manifest — L2P ingest

> **Layout:** file nằm theo bài học dưới `data/raw/A0` … `A8`, `_misc` — xem `data/raw/README.md`. Bảng dưới giữ tên file (không đổi failure mode).

Mỗi file = **một failure mode**. Giá cố ý lệch giữa nguồn (PDF 4.500.000 vs Excel 4.800.000).
PII trong `clinic_phieu_khach_co_pii.pdf` là **synthetic**, chỉ để dạy redact.

| Session | File | Loại | Failure mode |
|---|---|---|---|
| PDF.1 | `clinic_digital_simple.pdf` | pdf | digital native, 1 cột, có text layer |
| PDF.1 | `clinic_form_fillable.pdf` | pdf | AcroForm — chữ nằm trong field |
| PDF.2 | `clinic_cam_nang_2cot.pdf` | pdf | 2 cột cùng Y — đọc ngang dính giá HIFU/Laser |
| PDF.2 | `clinic_brochure_laser.pdf` | pdf | 3 panel brochure, giá trong hộp màu |
| PDF.3 | `clinic_bang_gia_co_vien.pdf` | pdf | bảng có kẻ — lattice |
| PDF.4 | `clinic_bang_gia_khong_vien.pdf` | pdf | bảng không kẻ — stream |
| PDF.4 | `clinic_bang_gia_2_trang.pdf` | pdf | bảng sang trang, header không lặp |
| PDF.5 | `clinic_sop_footer_lap.pdf` | pdf | footer lặp 5 trang |
| PDF.5 | `clinic_watermark_vector.pdf` | pdf | watermark vector đè chữ |
| PDF.5 | `clinic_scan_watermark.pdf` | pdf | scan + watermark + noise, 0 text layer |
| PDF.6 | `clinic_scan_mo.pdf` | pdf | scan mờ, OCR dễ sai số tiền |
| PDF.6 | `clinic_font_loi_tieng_viet.pdf` | pdf | NFC vs NFD tiếng Việt |
| PDF.7 | `clinic_phieu_khach_co_pii.pdf` | pdf | PII synthetic — cấm embed bot |
| PDF.8 | `clinic_infographic_gia.pdf` | pdf | giá nằm trong ảnh, heading thì copy được |
| PDF.8 | `clinic_hybrid_ocr_layer.pdf` | pdf | ảnh + text layer OCR sai số |
| HTML.2 | `clinic_bang_gia_web.html` | html | table colspan/rowspan + nested table |
| HTML.3 | `clinic_bang_gia_js.html` | html | nội dung nằm trong JS — soup thấy 'Đang tải' |
| TXT.2 | `clinic_doc_heading_gay.md` | md | heading markdown gãy (thiếu space sau #) |
| TXT.1 | `clinic_ocr_output_raw.txt` | txt | OCR dump: O/0, không structure |
| DOCX.1 | `clinic_phac_do_co_bang.docx` | docx | bảng xen paragraph — iterate sai thì bảng rơi cuối |
| DOCX.2 | `clinic_doc_heading_lon_xon.docx` | docx | style heading không khớp nhìn mắt |
| DOCX.3 | `clinic_doc_co_anh.docx` | docx | ảnh embedded, giá ở paragraph |
| DOCX.4 | `clinic_doc_co_track_changes.docx` | docx | w:ins / w:del — liều bị sửa |
| XLSX.1 | `clinic_bang_gia_merged_cell.xlsx` | xlsx | merged cells + formula Gold -10% + sheet ngừng bán |

## Probe PDF (pypdf)

| File | pages | text_len | images | form_fields |
|---|---:|---:|---:|---:|
| `clinic_digital_simple.pdf` | 1 | 768 | 0 | 0 |
| `clinic_form_fillable.pdf` | 1 | 497 | 0 | 7 |
| `clinic_cam_nang_2cot.pdf` | 1 | 1028 | 0 | 0 |
| `clinic_brochure_laser.pdf` | 1 | 521 | 0 | 0 |
| `clinic_bang_gia_co_vien.pdf` | 1 | 760 | 0 | 0 |
| `clinic_bang_gia_khong_vien.pdf` | 1 | 635 | 0 | 0 |
| `clinic_bang_gia_2_trang.pdf` | 2 | 1310 | 0 | 0 |
| `clinic_sop_footer_lap.pdf` | 5 | 1747 | 0 | 0 |
| `clinic_watermark_vector.pdf` | 1 | 377 | 0 | 0 |
| `clinic_scan_watermark.pdf` | 1 | 0 | 1 | 0 |
| `clinic_scan_mo.pdf` | 1 | 0 | 1 | 0 |
| `clinic_font_loi_tieng_viet.pdf` | 1 | 447 | 0 | 0 |
| `clinic_phieu_khach_co_pii.pdf` | 1 | 594 | 0 | 0 |
| `clinic_infographic_gia.pdf` | 1 | 320 | 1 | 0 |
| `clinic_hybrid_ocr_layer.pdf` | 1 | 65 | 1 | 0 |

## File có sẵn (giữ nguyên, không ghi đè)

| File | Dùng cho |
|---|---|
| `clinic_phieu_dong_thuan_hifu_mau.pdf` | PDF.1 digital consent |
| `clinic_phieu_dong_thuan_hifu_scan.pdf` | PDF.1 scan / PDF.6 |
| `lv1-basic_Clinic.pdf` | bảng giá dính cột (cẩm nang cũ) |
| `corrupted_clinic.pdf` / `empty_header_clinic.pdf` | probe: file hỏng / rỗng |
| `clinic_chinh_sach_dat_huy.html` | HTML.1 nav/footer |
| `whitespace_clinic.html` | HTML empty-ish |
| `clinic_tri_mun_noi_khoa.docx` | DOCX phác đồ gốc |
| `clinic_bang_gia_dich_vu.xlsx` | XLSX.2 |
| `clinic_pms_export_gia.csv` | XLSX.3 BOM |
| `ocr_rac_clinic.txt` | TXT.1 |
| `header_only_clinic.md` | TXT.2 headings rỗng |
| `clinic_hifu_nang_co.md` | MD sạch HIFU |
