# Public PDF exports (SQL-first)

Sinh từ `data/public/sql/clinic.db` bằng `scripts/generate_public_pdfs_from_sql.py`.

| File | Case học |
|---|---|
| `services_bang_gia_co_vien.pdf` | Ô Đơn vị trống (DV_XRAY) → forward-fill |
| `services_bang_gia_khong_vien.pdf` | Hàng đầu dính Mã+Tên → malformed / không SQL |
| `services_bang_gia_2_trang.pdf` | Trang 2 không header cột → stitch |
| `services_bang_gia_mat_ten_cot.pdf` | 1 trang, không có hàng tên cột từ đầu (không phải cắt multi-page) |
| `services_hai_bang_khac_nghia.pdf` | Niêm yết + KM + lịch nghỉ → không concat / lịch → narrative |
| `chinh_sach_dat_huy.pdf` | Policy + bảng phụ phí mix → không khớp services → Vector |
| `gioi_thieu_phong_kham.pdf` | Narrative thuần — chunking theo heading |
| `quy_trinh_kham_benh.pdf` | Narrative list — chunking quy trình từng bước |
| `chinh_sach_bao_hanh.pdf` | Narrative + bảng bảo hành mix → không SQL |
| `cau_hoi_thuong_gap.pdf` | FAQ — semantic / từ đồng nghĩa |
