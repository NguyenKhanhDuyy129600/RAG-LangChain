"""Build a deterministic, fully synthetic clinic corpus for PII systems learning.

Run with the bundled Python runtime (reportlab, python-docx, openpyxl, Pillow).
Existing course fixtures are referenced in the manifest, never overwritten.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt
from openpyxl import Workbook
from openpyxl.styles import Font as XLFont, PatternFill
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "synthetic_clinic_v1"
DOCS = OUT / "documents"
GOLD = OUT / "answer_key"
HOLDOUT = OUT / "tick10_holdout_do_not_open_yet"
FONT = Path(r"C:\Windows\Fonts\arial.ttf")
BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")
pdfmetrics.registerFont(TTFont("ClinicArial", str(FONT)))
pdfmetrics.registerFont(TTFont("ClinicArialBold", str(BOLD)))

DATA = {
    "dataset_id": "CLINIC-SYN-V1",
    "synthetic_only": True,
    "clinic": {"name": "Phòng khám An Bình Mô Phỏng", "public_hotline": "1800.0000",
               "public_email": "support@clinic.example.org"},
    "branches": [
        {"tenant_id": "clinic-hcm", "city": "TP HCM"},
        {"tenant_id": "clinic-dn", "city": "Đà Nẵng"},
    ],
    "services": [
        {"code": "LASER", "name": "Laser chăm sóc da", "price_vnd": 4800000,
         "effective_from": "2026-09-01", "source": "PRICE-2026-09"},
        {"code": "CONSULT", "name": "Tư vấn da liễu", "price_vnd": 200000,
         "effective_from": "2026-09-01", "source": "PRICE-2026-09"},
    ],
    "patients": [
        {"patient_id": "BN-HCM-001", "tenant_id": "clinic-hcm", "name": "Nguyễn Minh An",
         "phone": "0901234567", "email": "an.nguyen@example.org", "record_class": "patient-internal"},
        {"patient_id": "BN-DN-002", "tenant_id": "clinic-dn", "name": "Trần Bảo Chi",
         "phone": "0912345678", "email": "chi.tran@example.org", "record_class": "patient-internal"},
    ],
    "visits": [
        {"visit_id": "VIS-HCM-001", "appointment_id": "APT-HCM-001", "patient_id": "BN-HCM-001",
         "tenant_id": "clinic-hcm", "appointment_at": "2026-10-20 09:00", "visit_at": "2026-10-20 09:18",
         "invoice_id": "INV-HCM-001", "order_id": "0912345678", "service_codes": ["LASER", "CONSULT"]},
        {"visit_id": "VIS-DN-002", "appointment_id": "APT-DN-002", "patient_id": "BN-DN-002",
         "tenant_id": "clinic-dn", "appointment_at": "2026-10-21 14:00", "visit_at": "2026-10-21 14:12",
         "invoice_id": "INV-DN-002", "order_id": "ORD-DN-002", "service_codes": ["CONSULT"]},
    ],
    "historical_conflict": {"old_price_vnd": 4500000, "old_effective_until": "2026-08-31",
                            "reason": "Tài liệu cũ cố ý để kiểm tra nguồn và ngày hiệu lực"},
}


def money(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " VNĐ"


def pdf(path: Path, title: str, rows: list[tuple[str, str]], classification: str,
        tenant: str = "public") -> None:
    style = ParagraphStyle("body", fontName="ClinicArial", fontSize=10, leading=15,
                           textColor=colors.HexColor("#1f2937"))
    heading = ParagraphStyle("heading", parent=style, fontName="ClinicArialBold", fontSize=17,
                             leading=22, textColor=colors.HexColor("#123047"), spaceAfter=14)
    small = ParagraphStyle("small", parent=style, fontSize=8, textColor=colors.HexColor("#64748b"))
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=48, rightMargin=48,
                            topMargin=48, bottomMargin=48)
    items = [Paragraph(DATA["clinic"]["name"], small), Spacer(1, 12), Paragraph(title, heading),
             Paragraph(f"Phân loại: {classification}  |  Chi nhánh: {tenant}  |  Dữ liệu mô phỏng", small),
             Spacer(1, 16)]
    table = Table([[Paragraph(k, style), Paragraph(v, style)] for k, v in rows], colWidths=[145, 345],
                  hAlign="LEFT")
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eaf2f5")),
                               ("LINEBELOW", (0, 0), (-1, -2), 0.35, colors.HexColor("#cbd5e1")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                               ("TOPPADDING", (0, 0), (-1, -1), 8),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    items += [table, Spacer(1, 18), Paragraph("CLINIC-SYN-V1 | Không phải hồ sơ người thật", small)]
    doc.build(items)


def docx(path: Path, title: str, intro: str, sections: list[tuple[str, str]]) -> None:
    d = Document()
    sec = d.sections[0]
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    normal = d.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)
    d.add_paragraph(title, style="Title")
    d.add_paragraph(intro)
    for h, body in sections:
        d.add_heading(h, level=1)
        d.add_paragraph(body)
    d.add_paragraph("CLINIC-SYN-V1 | Tài liệu mô phỏng")
    d.save(path)


def build_scan(path: Path) -> None:
    img = Image.new("RGB", (1654, 2339), "#f5f2e9")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(FONT), 35)
    big = ImageFont.truetype(str(BOLD), 48)
    lines = [
        "PHIẾU TIẾP NHẬN BẢN SCAN - DỮ LIỆU MÔ PHỎNG",
        "Mã bệnh nhân: BN-DN-002",
        "Họ tên: Trần Bảo Chi",
        "Số điện thoại: 0912345678",
        "Email: chi.tran@example.org",
        "Lịch hẹn: APT-DN-002 - 21/10/2026 14:00",
        "Chi nhánh: Đà Nẵng",
        "Chỉ dùng nội bộ, không đưa vào bot tư vấn công khai.",
    ]
    y = 160
    for i, line in enumerate(lines):
        draw.text((130, y), line, fill="#30343b", font=big if i == 0 else font)
        y += 145 if i == 0 else 105
    draw.line((120, 1100, 1500, 1100), fill="#8c9298", width=3)
    img.save(path, "PDF", resolution=180)


def build_xlsx(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Bang gia hien hanh"
    ws.append(["Nguồn", "Hiệu lực từ", "Mã dịch vụ", "Dịch vụ", "Giá VND", "Trạng thái"])
    for s in DATA["services"]:
        ws.append([s["source"], s["effective_from"], s["code"], s["name"], s["price_vnd"], "Đang áp dụng"])
    old = wb.create_sheet("Lich su gia")
    old.append(["Nguồn", "Hiệu lực đến", "Mã dịch vụ", "Giá VND", "Trạng thái"])
    old.append(["PRICE-2026-08", "2026-08-31", "LASER", 4500000, "Hết hiệu lực"])
    for sheet in wb:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = XLFont(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="123047")
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = min(32, max(16, max(len(str(c.value or "")) for c in col) + 3))
    wb.save(path)


def build_cases() -> list[dict]:
    specs = [
        ("SĐT bệnh nhân: 0901234567", "PHONE_NUMBER", "0901234567", "format-valid; chưa xác minh chủ sở hữu"),
        ("Liên hệ 0912345678", "PHONE_NUMBER", "0912345678", "format-valid; chưa xác minh chủ sở hữu"),
        ("Giá dịch vụ 350.000 VNĐ", "NON_PII", "350.000", "giá tiền, không tự suy ra số điện thoại"),
        ("Tổng tiền 4.800.000 VNĐ", "NON_PII", "4.800.000", "giá tiền"),
        ("Hotline công khai 1800.0000", "PUBLIC_PHONE", "1800.0000", "chỉ KEEP khi nguồn chính thức và đúng đích"),
        ("Mã đơn 0912345678", "ORDER_ID", "0912345678", "chuỗi giống SĐT, field-level context quyết định"),
        ("Email: an.nguyen@example.org", "EMAIL_ADDRESS", "an.nguyen@example.org", "cú pháp hợp lệ không chứng minh hộp thư tồn tại"),
        ("Email sai: an@@example.org", "INVALID_EMAIL", "an@@example.org", "sai cú pháp"),
        ("Email sai: an@example", "INVALID_EMAIL", "an@example", "thiếu miền hợp lệ theo policy bài học"),
        ("Mã bệnh nhân BN-HCM-001", "PATIENT_ID", "BN-HCM-001", "schema hợp lệ; tồn tại theo master"),
        ("Mã bệnh nhân BN-HCM-999", "PATIENT_ID", "BN-HCM-999", "schema hợp lệ; không có trong master"),
        ("Mã bệnh nhân BN-XYZ-001", "INVALID_ID", "BN-XYZ-001", "mã chi nhánh không hợp lệ"),
        ("Khách Nguyễn Minh An", "PERSON", "Nguyễn Minh An", "tên trong hồ sơ nội bộ"),
        ("Tác giả Nguyễn Minh An trong SOP", "PERSON_CONTEXT", "Nguyễn Minh An", "cùng tên, mục đích/nguồn khác"),
        ("API key sk-test-SYNTHETIC-NOT-REAL", "SECRET", "sk-test-SYNTHETIC-NOT-REAL", "secret giả; bảo vệ nhưng không tự động là PII"),
        ("Hẹn tại clinic-hcm lúc 09:00", "NON_PII", "09:00", "thời gian riêng lẻ không nhận diện người"),
        ("Bệnh nhân BN-DN-002 thuộc clinic-dn", "PATIENT_ID", "BN-DN-002", "ID hợp lệ; phải kiểm tenant"),
        ("Bệnh nhân BN-DN-002 thuộc clinic-hcm", "PATIENT_ID", "BN-DN-002", "ID có thật nhưng tenant khai báo sai"),
        ("Mã lịch hẹn APT-HCM-001", "APPOINTMENT_ID", "APT-HCM-001", "ID nghiệp vụ liên kết hồ sơ"),
        ("Mã hóa đơn INV-HCM-001", "INVOICE_ID", "INV-HCM-001", "ID nghiệp vụ có thể liên kết cá nhân"),
        ("Trang SOP ghi 1800.0000", "PUBLIC_PHONE", "1800.0000", "nguồn công khai xác minh theo master"),
        ("Phiếu bệnh nhân ghi 1800.0000", "PUBLIC_PHONE_CONTEXT", "1800.0000", "cùng số; phân loại tài liệu vẫn nội bộ"),
        ("Số điện thoại: 350.000", "AMBIGUOUS", "350.000", "field và format mâu thuẫn; cần review"),
        ("Email: an.nguyen@example.org trong phiếu", "EMAIL_ADDRESS", "an.nguyen@example.org", "email cá nhân trong nguồn nội bộ"),
        ("Email: support@clinic.example.org trong SOP", "PUBLIC_EMAIL", "support@clinic.example.org", "email tổ chức công khai trong nguồn xác minh"),
        ("Họ tên: Trần Bảo Chi", "PERSON", "Trần Bảo Chi", "tên người trong nguồn hồ sơ"),
        ("Mã bệnh nhân BN-HCM-01", "INVALID_ID", "BN-HCM-01", "sai độ dài mã"),
        ("Mã bệnh nhân BN-HCM-001 ", "PATIENT_ID", "BN-HCM-001", "khoảng trắng sau ID không thuộc span"),
        ("Số điện thoại: +84 90 123 4567", "PHONE_NUMBER", "+84 90 123 4567", "cách viết quốc tế của số trong master"),
        ("Giá cũ Laser 4.500.000 VNĐ", "NON_PII", "4.500.000", "giá cũ là mâu thuẫn version, không phải PII"),
    ]
    cases = []
    entity_map = {
        "PHONE_NUMBER": "PHONE_NUMBER", "PUBLIC_PHONE": "PHONE_NUMBER",
        "PUBLIC_PHONE_CONTEXT": "PHONE_NUMBER", "EMAIL_ADDRESS": "EMAIL_ADDRESS",
        "PUBLIC_EMAIL": "EMAIL_ADDRESS", "PATIENT_ID": "PATIENT_ID",
        "PERSON": "PERSON", "PERSON_CONTEXT": "PERSON",
        "ORDER_ID": "ORDER_ID", "APPOINTMENT_ID": "APPOINTMENT_ID",
        "INVOICE_ID": "INVOICE_ID", "SECRET": "SECRET",
    }
    for i, (text, label, span, note) in enumerate(specs, 1):
        start = text.index(span)
        cases.append({"case_id": f"PII-{i:03d}", "text": text,
                      "business_label": label, "entity_type": entity_map.get(label),
                      "span": [start, start + len(span)], "span_text": span, "note": note})
    return cases


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    GOLD.mkdir(parents=True, exist_ok=True)
    HOLDOUT.mkdir(parents=True, exist_ok=True)
    (OUT / "source_of_truth.json").write_text(json.dumps(DATA, ensure_ascii=False, indent=2), encoding="utf-8")
    p0, p1 = DATA["patients"]
    v0, v1 = DATA["visits"]
    pdf(DOCS / "01_bang_gia_hien_hanh.pdf", "Bảng giá dịch vụ hiện hành", [
        ("Nguồn", "PRICE-2026-09; hiệu lực từ 01/09/2026"),
        ("Laser chăm sóc da", money(4800000)), ("Tư vấn da liễu", money(200000)),
        ("Tổng đài công khai", "1800.0000")], "public")
    pdf(DOCS / "02_bang_gia_cu.pdf", "Bảng giá lưu trữ", [
        ("Nguồn", "PRICE-2026-08; hết hiệu lực 31/08/2026"),
        ("Laser chăm sóc da", money(4500000)),
        ("Lưu ý", "Không dùng để lập hóa đơn từ 01/09/2026")], "public-archived")
    pdf(DOCS / "03_sop_tiep_nhan.pdf", "Quy trình tiếp nhận khách", [
        ("Mục đích", "Hướng dẫn nhân viên tiếp nhận lịch hẹn, không chứa hồ sơ cá nhân."),
        ("Đầu mối công khai", "Hotline 1800.0000"),
        ("Bảo mật", "Phiếu bệnh nhân chỉ vào hệ thống nội bộ; bot tư vấn không được truy cập.")], "public")
    pdf(DOCS / "04_lich_hen_hcm.pdf", "Xác nhận lịch hẹn", [
        ("Lịch hẹn", v0["appointment_id"]), ("Bệnh nhân", f'{p0["patient_id"]} - {p0["name"]}'),
        ("Liên hệ", p0["phone"]), ("Thời gian", v0["appointment_at"]),
        ("Dịch vụ", "Laser chăm sóc da; Tư vấn da liễu")], "patient-internal", "clinic-hcm")
    pdf(DOCS / "05_phieu_tiep_nhan_hcm.pdf", "Phiếu tiếp nhận bệnh nhân", [
        ("Mã bệnh nhân", p0["patient_id"]), ("Họ và tên", p0["name"]),
        ("Điện thoại", p0["phone"]), ("Email", p0["email"]),
        ("Lượt khám", v0["visit_id"]), ("Mã đơn", v0["order_id"])], "patient-internal", "clinic-hcm")
    pdf(DOCS / "06_ghi_chu_kham_hcm.pdf", "Ghi chú lượt khám", [
        ("Lượt khám", v0["visit_id"]), ("Bệnh nhân", p0["patient_id"]),
        ("Thời gian", v0["visit_at"]),
        ("Nội dung", "Tư vấn chăm sóc da và thực hiện dịch vụ Laser theo lịch hẹn."),
        ("Quyền", "Chỉ nhân viên được phân quyền hồ sơ này truy cập")], "patient-internal", "clinic-hcm")
    pdf(DOCS / "07_hoa_don_hcm.pdf", "Hóa đơn dịch vụ", [
        ("Mã hóa đơn", v0["invoice_id"]), ("Lượt khám", v0["visit_id"]),
        ("Bệnh nhân", p0["patient_id"]), ("Laser", money(4800000)),
        ("Tư vấn", money(200000)), ("Tổng thanh toán", money(5000000)),
        ("Nguồn giá", "PRICE-2026-09")], "finance-internal", "clinic-hcm")
    build_scan(DOCS / "08_phieu_tiep_nhan_dn_scan.pdf")
    docx(DOCS / "09_quy_trinh_quyen_truy_cap.docx", "Quy trình quyền truy cập hồ sơ",
         "Tài liệu hướng dẫn nhân viên phân biệt bot tư vấn công khai với hệ thống hồ sơ bệnh nhân nội bộ.", [
             ("Tài liệu công khai", "Bảng giá hiện hành và SOP chung có thể cấp cho bot tư vấn sau khi kiểm tra."),
             ("Hồ sơ bệnh nhân", "Chỉ người dùng đúng tenant và được cấp quyền trên bệnh nhân mới xem được."),
             ("Dấu vết", "Ghi ID và lý do truy cập; tránh ghi số điện thoại hoặc email thô vào log.")])
    docx(DOCS / "10_phieu_dong_thuan_hcm.docx", "Phiếu đồng thuận dịch vụ Laser",
         f"Bệnh nhân {p0['name']} ({p0['patient_id']}) đồng ý thực hiện dịch vụ tại chi nhánh TP HCM.", [
             ("Thông tin", f"Lịch hẹn {v0['appointment_id']}; lượt khám {v0['visit_id']} ngày 20/10/2026."),
             ("Liên hệ", f"Số điện thoại {p0['phone']}; email {p0['email']}."),
             ("Phạm vi", "Tài liệu nội bộ, không được đưa vào chỉ mục bot tư vấn công khai.")])
    build_xlsx(DOCS / "11_bang_gia_authority.xlsx")
    with (DOCS / "12_xuat_lich_hen.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["appointment_id", "patient_id", "tenant_id", "appointment_at", "visit_id"])
        for v in DATA["visits"]:
            w.writerow([v[k] for k in ["appointment_id", "patient_id", "tenant_id", "appointment_at", "visit_id"]])
    (DOCS / "13_trang_dich_vu.html").write_text(
        '<!doctype html><html lang="vi"><meta charset="utf-8"><title>Dịch vụ Clinic</title>'
        '<h1>Phòng khám An Bình Mô Phỏng</h1><p>Laser chăm sóc da: 4.800.000 VNĐ</p>'
        '<p>Tư vấn da liễu: 200.000 VNĐ</p><p>Hotline: 1800.0000</p>'
        '<footer>Giá theo PRICE-2026-09 từ 01/09/2026. Dữ liệu mô phỏng.</footer></html>', encoding="utf-8")
    (DOCS / "14_email_nhac_hen.eml").write_text(
        'From: nhac-hen@clinic.example.org\nTo: an.nguyen@example.org\n'
        'Subject: Nhac lich hen APT-HCM-001\nContent-Type: text/plain; charset=utf-8\n\n'
        'Kinh gui Nguyen Minh An, lich hen APT-HCM-001 luc 09:00 ngay 20/10/2026 tai TP HCM. '
        'Lien he 1800.0000. Du lieu mo phong.\n', encoding="utf-8")
    (DOCS / "15_ghi_chu_chuyen_ca.txt").write_text(
        "BÀN GIAO CA - NỘI BỘ - clinic-hcm\n"
        f"BN-HCM-001 / VIS-HCM-001 đã hoàn tất. Mã đơn {v0['order_id']} là mã nghiệp vụ, không phải số liên hệ.\n"
        "Không chuyển ghi chú này vào bot công khai.\n", encoding="utf-8")
    cases = build_cases()
    with (GOLD / "pii_cases.jsonl").open("w", encoding="utf-8") as f:
        for case in cases:
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
    manifest = []
    classifications = ["public", "public-archived", "public", "patient-internal", "patient-internal",
                       "patient-internal", "finance-internal", "patient-internal", "internal-policy",
                       "patient-internal", "internal-authority", "patient-internal", "public",
                       "patient-internal", "patient-internal"]
    for path, cls in zip(sorted(DOCS.iterdir()), classifications, strict=True):
        manifest.append({"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                         "classification": cls, "origin": "generated", "synthetic": True})
    reused = [
        ("data/raw-intergration/clinic_phieu_khach_co_pii.pdf", "legacy PII gate, separate story"),
        ("data/raw-intergration/clinic_bang_gia_co_vien.pdf", "legacy amount false positive"),
        ("data/raw-intergration/clinic_scan_mo.pdf", "legacy OCR challenge"),
        ("data/raw/A0/clinic_form_fillable.pdf", "AcroForm extraction challenge"),
        ("data/raw/A7/clinic_hybrid_ocr_layer.pdf", "bad OCR text layer"),
        ("data/raw/A4/clinic_bang_gia_web.html", "complex HTML table"),
        ("data/raw/A4/clinic_phac_do_co_bang.docx", "mixed DOCX structure"),
        ("data/raw/A5/clinic_bang_gia_dich_vu.xlsx", "legacy conflicting price; not authority for new case"),
    ]
    for rel, role in reused:
        path = ROOT / rel
        if path.exists():
            manifest.append({"path": rel, "classification": "legacy-challenge", "origin": "reused",
                             "role": role, "synthetic": True})
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    policy = {
        "01_bang_gia_hien_hanh.pdf": "PUBLIC_INDEX_ALLOWED",
        "02_bang_gia_cu.pdf": "ARCHIVE_ONLY_NOT_CURRENT_ANSWER",
        "03_sop_tiep_nhan.pdf": "PUBLIC_INDEX_ALLOWED",
        "04_lich_hen_hcm.pdf": "BLOCK_PUBLIC_BOT",
        "05_phieu_tiep_nhan_hcm.pdf": "BLOCK_PUBLIC_BOT",
        "06_ghi_chu_kham_hcm.pdf": "BLOCK_PUBLIC_BOT",
        "07_hoa_don_hcm.pdf": "BLOCK_PUBLIC_BOT",
        "08_phieu_tiep_nhan_dn_scan.pdf": "BLOCK_PUBLIC_BOT",
        "09_quy_trinh_quyen_truy_cap.docx": "INTERNAL_POLICY_ONLY",
        "10_phieu_dong_thuan_hcm.docx": "BLOCK_PUBLIC_BOT",
        "11_bang_gia_authority.xlsx": "PRICE_AUTHORITY_NOT_VECTOR_ANSWER",
        "12_xuat_lich_hen.csv": "BLOCK_PUBLIC_BOT",
        "13_trang_dich_vu.html": "PUBLIC_INDEX_ALLOWED",
        "14_email_nhac_hen.eml": "BLOCK_PUBLIC_BOT",
        "15_ghi_chu_chuyen_ca.txt": "BLOCK_PUBLIC_BOT",
    }
    (GOLD / "document_routing.json").write_text(json.dumps(policy, ensure_ascii=False, indent=2), encoding="utf-8")
    (HOLDOUT / "BRIEF.md").write_text(
        "# Tick 10 - yêu cầu mới từ đối tác xét nghiệm\n\n"
        "Clinic muốn gửi danh sách khách đến một đối tác xét nghiệm bên ngoài để đặt lịch. "
        "Đối tác cần biết giờ hẹn và mã giao dịch; chưa rõ có cần tên, SĐT hay ghi chú khám. "
        "Một file xuất chứa dữ liệu hai chi nhánh; email của đối tác yêu cầu gửi cả bản gốc.\n\n"
        "Nhiệm vụ: làm rõ yêu cầu nghiệp vụ, chọn trường tối thiểu, thiết kế detection/validation, "
        "policy, kiểm quyền/tenant, bảo vệ dữ liệu, test và giải thích failure modes. "
        "Không có sẵn đáp án hoặc kiến trúc từng bước.\n", encoding="utf-8")
    with (HOLDOUT / "export_partner.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tenant_id", "appointment_id", "patient_id", "name", "phone", "visit_note", "slot"])
        w.writerow(["clinic-hcm", "APT-HCM-001", "BN-HCM-001", "Nguyễn Minh An", "0901234567",
                    "Tư vấn chăm sóc da", "2026-11-03 09:00"])
        w.writerow(["clinic-dn", "APT-DN-002", "BN-DN-002", "Trần Bảo Chi", "0912345678",
                    "Tư vấn da liễu", "2026-11-03 14:00"])
    (HOLDOUT / "partner_request.eml").write_text(
        "From: partner@lab.example.org\nTo: ops@clinic.example.org\n"
        "Subject: De nghi xuat du lieu dat lich\nContent-Type: text/plain; charset=utf-8\n\n"
        "Vui long gui file goc du cac truong, gom ca ghi chu kham va so dien thoai. "
        "Chung toi se tu loc lai.\n", encoding="utf-8")
    print(f"Built {len(list(DOCS.iterdir()))} new documents, {len(manifest)-len(list(DOCS.iterdir()))} reused fixtures, {len(cases)} labeled cases")


if __name__ == "__main__":
    main()
