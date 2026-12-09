"""Generate clinic fixture files for L2P ingest sessions.

Each file encodes ONE failure mode. Prices are intentionally inconsistent
across sources (PDF handbook vs Excel) — that is part of the lesson.
Synthetic PII in PDF.7 is fake and for teaching only.
"""

from __future__ import annotations

import io
import json
import shutil
import unicodedata
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pypdf import PdfReader
from reportlab.lib.colors import Color, black, HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as pdf_canvas

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST_PATH = RAW / "FIXTURE_MANIFEST.md"

FONT_REG = Path(r"C:\Windows\Fonts\arial.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")

W, H = A4  # 595.27 x 841.89

PINK = HexColor("#C45C7A")
NAVY = HexColor("#1F3A5F")
GRAY = HexColor("#666666")
LIGHT = HexColor("#F6F1EC")
LINE = HexColor("#CCCCCC")


def register_fonts() -> None:
    pdfmetrics.registerFont(TTFont("VN", str(FONT_REG)))
    pdfmetrics.registerFont(TTFont("VN-Bold", str(FONT_BOLD)))


def pil_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(str(path), size)


def new_canvas(path: Path) -> pdf_canvas.Canvas:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = pdf_canvas.Canvas(str(path), pagesize=A4)
    c.setTitle(path.stem)
    c.setAuthor("Clinic RAG fixtures")
    return c


def header_bar(c: pdf_canvas.Canvas, title: str) -> None:
    c.setFillColor(NAVY)
    c.rect(0, H - 48, W, 48, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("VN-Bold", 12)
    c.drawString(36, H - 30, title)


def footer_bar(c: pdf_canvas.Canvas, page: int, total: int, extra: str = "") -> None:
    text = f"Trang {page}/{total}  |  Clinic Demo  |  Hotline marketing 1800.0000  |  {extra}"
    c.setFillColor(PINK)
    c.rect(0, 0, W, 28, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("VN", 8)
    c.drawString(36, 10, text)


def wrap_draw(c: pdf_canvas.Canvas, text: str, x: float, y: float, max_width: float, font: str, size: int, leading: float) -> float:
    c.setFont(font, size)
    words = text.split()
    line = ""
    for word in words:
        trial = f"{line} {word}".strip()
        if c.stringWidth(trial, font, size) <= max_width:
            line = trial
        else:
            c.drawString(x, y, line)
            y -= leading
            line = word
    if line:
        c.drawString(x, y, line)
        y -= leading
    return y


# ---------------------------------------------------------------------------
# PDF.1
# ---------------------------------------------------------------------------

def make_digital_simple(path: Path) -> None:
    """1-column digital native SOP. Copyable text layer. No table, no form."""
    c = new_canvas(path)
    header_bar(c, "SOP NỘI BỘ — CHECK-IN MÁY HIFU")
    c.setFillColor(black)
    y = H - 80
    c.setFont("VN-Bold", 14)
    c.drawString(36, y, "Quy trình check-in máy HIFU (1 cột, text layer)")
    y -= 28
    paragraphs = [
        "Tài liệu này sinh từ máy tính (Word → PDF). Có lớp chữ thật — bôi đen copy được.",
        "Khác phiếu scan đã ký: file này KHÔNG phải ảnh trang.",
        "1. Lễ tân hỏi: khách có mang thai không? Nếu nghi ngờ → KHÔNG check-in máy.",
        "2. Kiểm tra phiếu đồng thuận giấy đã ký. Thiếu chữ ký = không vào phòng máy dù đã cọc.",
        "3. Cọc giữ máy HIFU: 500.000đ. Hotline đặt HIFU: 1900.8811 (không dùng 1800.0000).",
        "4. Gói Face 600 line: 8.900.000đ — đã gồm đầu tip, không giảm thêm hạng Diamond trên gói này.",
        "5. HIFU không phải Laser CO2. Không hẹn khách 'làm HIFU cho hết sẹo rỗ'.",
        "File-id: CLN-SOP-HIFU-CHECKIN-v2026.08 | digital native | 1 cột.",
    ]
    c.setFont("VN", 11)
    for p in paragraphs:
        y = wrap_draw(c, p, 36, y, W - 72, "VN", 11, 16)
        y -= 6
    footer_bar(c, 1, 1, "digital native")
    c.save()


def make_form_fillable(path: Path) -> None:
    """AcroForm: values live in fields, not in body text."""
    c = new_canvas(path)
    header_bar(c, "MẪU ĐIỀN MÁY — PHIẾU ĐỒNG THUẬN HIFU")
    c.setFillColor(black)
    c.setFont("VN", 10)
    c.drawString(36, H - 70, "File fillable. Chữ khách điền nằm trong FORM FIELD, không nằm ở đoạn văn.")
    c.setFont("VN-Bold", 11)
    c.drawString(36, H - 100, "Họ và tên:")
    c.drawString(36, H - 130, "Số điện thoại:")
    c.drawString(36, H - 160, "Mã hồ sơ:")
    c.drawString(36, H - 190, "Ngày thực hiện:")
    c.setFont("VN", 10)
    y = wrap_draw(
        c,
        "Tôi xác nhận không mang thai / không cho con bú. Cọc HIFU 500.000đ. "
        "Gói Face 600 line: 8.900.000đ. Hotline HIFU 1900.8811.",
        36,
        H - 230,
        W - 72,
        "VN",
        10,
        14,
    )
    c.setFont("VN-Bold", 11)
    c.drawString(36, y - 10, "Xác nhận chống chỉ định (tick):")
    c.setFont("VN", 10)
    c.drawString(56, y - 36, "Không mang thai / cho con bú")
    c.drawString(56, y - 62, "Không filler HA mặt trong 14 ngày")
    c.drawString(56, y - 88, "Đồng ý ảnh before/after lưu hồ sơ nội bộ")

    form = c.acroForm
    form.textfield(
        name="ho_ten",
        tooltip="Ho va ten khach",
        x=140,
        y=H - 108,
        width=280,
        height=18,
        borderColor=black,
        fillColor=white,
        textColor=black,
        forceBorder=True,
        fontName="Helvetica",
        fontSize=10,
        value="Nguyen Thi Lan",
    )
    form.textfield(
        name="sdt",
        tooltip="So dien thoai",
        x=140,
        y=H - 138,
        width=180,
        height=18,
        borderColor=black,
        fillColor=white,
        textColor=black,
        forceBorder=True,
        fontName="Helvetica",
        fontSize=10,
        value="0912345678",
    )
    form.textfield(
        name="ma_ho_so",
        tooltip="Ma ho so",
        x=140,
        y=H - 168,
        width=180,
        height=18,
        borderColor=black,
        fillColor=white,
        textColor=black,
        forceBorder=True,
        fontName="Helvetica",
        fontSize=10,
        value="HS-2026-0881",
    )
    form.textfield(
        name="ngay",
        tooltip="Ngay thuc hien",
        x=140,
        y=H - 198,
        width=180,
        height=18,
        borderColor=black,
        fillColor=white,
        textColor=black,
        forceBorder=True,
        fontName="Helvetica",
        fontSize=10,
        value="14/08/2026",
    )
    form.checkbox(
        name="khong_mang_thai",
        tooltip="Khong mang thai",
        x=36,
        y=y - 40,
        size=12,
        checked=True,
        buttonStyle="check",
        borderColor=black,
        fillColor=white,
        textColor=black,
        forceBorder=True,
    )
    form.checkbox(
        name="khong_filler_14n",
        x=36,
        y=y - 66,
        size=12,
        checked=True,
        buttonStyle="check",
        borderColor=black,
        fillColor=white,
        textColor=black,
        forceBorder=True,
    )
    form.checkbox(
        name="dong_y_anh_hs",
        x=36,
        y=y - 92,
        size=12,
        checked=False,
        buttonStyle="check",
        borderColor=black,
        fillColor=white,
        textColor=black,
        forceBorder=True,
    )
    footer_bar(c, 1, 1, "fillable form")
    c.save()


# ---------------------------------------------------------------------------
# PDF.2
# ---------------------------------------------------------------------------

def make_two_column(path: Path) -> None:
    """Same Y for left/right lines → naive extract_text mixes HIFU price with Laser price."""
    c = new_canvas(path)
    header_bar(c, "CẨM NANG 2 CỘT — HIFU | LASER (bẫy reading order)")
    c.setFillColor(black)
    c.setFont("VN", 9)
    c.drawString(36, H - 64, "Cột trái = HIFU. Cột phải = Laser. Cùng tọa độ Y → đọc ngang sẽ dính giá.")

    c.setStrokeColor(LINE)
    c.line(W / 2, 40, W / 2, H - 80)

    left_x, right_x = 36, W / 2 + 16
    col_w = W / 2 - 52
    left = [
        ("VN-Bold", 12, "CỘT TRÁI — HIFU 4D"),
        ("VN", 10, "Phòng Tầng 3. Không tạo vảy mài."),
        ("VN-Bold", 11, "Gói Face 600 line: 8.900.000đ"),
        ("VN", 10, "Đã gồm đầu tip. Không giảm Diamond."),
        ("VN", 10, "Cọc giữ máy: 500.000đ"),
        ("VN", 10, "Hủy > 24 giờ: hoàn 100% cọc."),
        ("VN", 10, "Hủy ≤ 24 giờ: clinic giữ 30% cọc."),
        ("VN", 10, "Hotline HIFU: 1900.8811"),
        ("VN", 10, "Chống chỉ định: mang thai, filler 14 ngày."),
        ("VN", 10, "Đau trung bình 4/10. Sưng hàm 1–3 ngày."),
        ("VN-Bold", 10, "Không dùng HIFU để trị sẹo rỗ."),
    ]
    right = [
        ("VN-Bold", 12, "CỘT PHẢI — LASER CO2"),
        ("VN", 10, "Phòng Tầng 2. Có vảy mài 5–7 ngày."),
        ("VN-Bold", 11, "Buổi lẻ Laser: 4.500.000đ"),
        ("VN", 10, "Cẩm nang KH. Excel kế toán có thể khác."),
        ("VN", 10, "Diamond giảm 20% trên Laser lẻ."),
        ("VN", 10, "72 giờ: cấm AHA/BHA/Retinol/Vitamin C."),
        ("VN", 10, "24 giờ đầu: rửa NaCl 0.9%."),
        ("VN", 10, "Hotline khiếu nại: 1900.7700"),
        ("VN", 10, "Cấm bóc vảy — sẹo lõm / PIH."),
        ("VN", 10, "Erythema 3–6 giờ là bình thường."),
        ("VN-Bold", 10, "Không nhầm giá Laser với giá HIFU."),
    ]
    y = H - 95
    for (lf, ls, lt), (rf, rs, rt) in zip(left, right, strict=True):
        c.setFillColor(NAVY if "Bold" in lf else black)
        c.setFont(lf, ls)
        c.drawString(left_x, y, lt[:42])
        c.setFillColor(PINK if "Bold" in rf else black)
        c.setFont(rf, rs)
        c.drawString(right_x, y, rt[:42])
        y -= 22
    c.setFillColor(GRAY)
    c.setFont("VN", 8)
    wrap_draw(
        c,
        "Failure mode: extract_text() đọc theo hàng ngang → 'Face 600 line' dính 'Laser CO2' "
        "và '8.900.000' đứng cạnh '4.500.000'. RAG sẽ báo giá sai dịch vụ.",
        36,
        50,
        W - 72,
        "VN",
        8,
        11,
    )
    footer_bar(c, 1, 1, "2 cột")
    c.save()


def make_brochure(path: Path) -> None:
    """3-panel brochure. Prices sit in colored boxes at the same baseline."""
    c = new_canvas(path)
    header_bar(c, "BROCHURE LASER — 3 PANEL (layout phức tạp)")
    panels = [
        (36, NAVY, "CHỈ ĐỊNH", "Sẹo rỗ, lỗ chân lông to, trẻ hóa nền da. Bước sóng 10.600nm."),
        (216, PINK, "GIÁ LẺ", "Laser CO2 Fractional 4.500.000đ / buổi. Không gồm Meso Premium."),
        (396, HexColor("#2E7D4F"), "SAU 72H", "Cấm BHA/AHA/Retinol/Vitamin C. Không bóc vảy mài."),
    ]
    y_box = H - 280
    for x, color, title, body in panels:
        c.setFillColor(color)
        c.roundRect(x, y_box, 164, 180, 8, fill=1, stroke=0)
        c.setFillColor(white)
        c.setFont("VN-Bold", 12)
        c.drawCentredString(x + 82, y_box + 150, title)
        c.setFont("VN", 9)
        wrap_draw(c, body, x + 10, y_box + 128, 144, "VN", 9, 12)
    c.setFillColor(black)
    c.setFont("VN-Bold", 11)
    c.drawString(36, H - 80, "Tờ gấp marketing — 3 cột ngang, giá nằm trong hộp màu.")
    c.setFont("VN", 10)
    wrap_draw(
        c,
        "Diamond giảm 20% trên Laser lẻ. HIFU Face 600 line (8.900.000đ) KHÔNG in trên brochure này. "
        "Hotline marketing 1800.0000 không dùng tư vấn y khoa.",
        36,
        H - 100,
        W - 72,
        "VN",
        10,
        14,
    )
    footer_bar(c, 1, 1, "brochure 3 panel")
    c.save()


# ---------------------------------------------------------------------------
# PDF.3 / PDF.4
# ---------------------------------------------------------------------------

PRICE_ROWS = [
    ("Laser CO2 Fractional 1 buổi", "4.500.000", "10.600nm", "Có vảy mài"),
    ("Meso Premium 1 buổi", "6.000.000", "HA + Glutathione", "Còn trên PDF cẩm nang"),
    ("Chemical Peel", "2.500.000", "Mandelic / BHA 20%", "Không máy"),
    ("Skin Cleaning", "800.000", "Hút bã nhờn", "CSKH"),
    ("HIFU Face 600 line", "8.900.000", "SMAS 1.5/3.0/4.5", "Không giảm Diamond"),
    ("HIFU Face+Neck 900", "12.500.000", "Mặt + cổ", "Gói"),
    ("IPL Acne 420nm", "1.800.000", "1 buổi", "Tầng 2"),
    ("Khám da soi da mụn", "350.000", "Bác sĩ da liễu", "Lần"),
]


def _draw_table_row(
    c: pdf_canvas.Canvas,
    y: float,
    cols: list[tuple[str, float]],
    header: bool,
    grid: bool,
) -> None:
    x = 36
    h = 22
    if header:
        c.setFillColor(NAVY)
        c.rect(36, y - 6, W - 72, h, fill=1, stroke=0)
        c.setFillColor(white)
        c.setFont("VN-Bold", 8)
    else:
        c.setFillColor(black)
        c.setFont("VN", 8)
    for text, width in cols:
        if grid:
            c.setStrokeColor(LINE if not header else white)
            c.rect(x, y - 6, width, h, fill=0, stroke=1)
        c.drawString(x + 4, y, text[: int(width / 6)])
        x += width


def make_table_ruled(path: Path) -> None:
    c = new_canvas(path)
    header_bar(c, "BẢNG GIÁ CÓ VIỀN — Lattice (line detection)")
    c.setFillColor(black)
    c.setFont("VN", 9)
    c.drawString(36, H - 68, "Bảng kẻ ô. PyPDF dễ dính cột. Lattice dò đường vector. Giá Laser = 4.500.000 (cẩm nang).")
    headers = [("Dịch vụ", 170), ("Giá (đ)", 80), ("Công nghệ", 150), ("Ghi chú", 123)]
    y = H - 100
    _draw_table_row(c, y, headers, header=True, grid=True)
    y -= 24
    for row in PRICE_ROWS:
        cols = list(zip(row, [170, 80, 150, 123], strict=True))
        _draw_table_row(c, y, cols, header=False, grid=True)
        y -= 24
    c.setFont("VN", 8)
    c.setFillColor(GRAY)
    wrap_draw(
        c,
        "Lưu ý: Excel kế toán Laser = 4.800.000. Meso Premium trên PDF còn bán; sheet Excel Da_ngung_ban thì ngừng.",
        36,
        y - 10,
        W - 72,
        "VN",
        8,
        11,
    )
    footer_bar(c, 1, 1, "lattice table")
    c.save()


def make_table_borderless(path: Path) -> None:
    c = new_canvas(path)
    header_bar(c, "BẢNG GIÁ KHÔNG VIỀN — Stream (whitespace)")
    c.setFillColor(black)
    c.setFont("VN", 9)
    c.drawString(36, H - 68, "Không có đường kẻ. Cột = khoảng trắng. Stream mode. Lattice sẽ fail.")
    headers = [("Dịch vụ", 170), ("Giá (đ)", 80), ("Công nghệ", 150), ("Ghi chú", 123)]
    y = H - 100
    _draw_table_row(c, y, headers, header=True, grid=False)
    y -= 24
    for row in PRICE_ROWS:
        cols = list(zip(row, [170, 80, 150, 123], strict=True))
        _draw_table_row(c, y, cols, header=False, grid=False)
        y -= 20
    footer_bar(c, 1, 1, "stream / no rules")
    c.save()


def make_table_multipage(path: Path) -> None:
    """Page 1 has header. Page 2 continues DATA ONLY — stitch test."""
    extra = [
        ("HIFU Body 1200 line", "15.000.000", "Body", "Gói"),
        ("IPL Acne 5 buổi", "7.500.000", "Gói IPL", "Combo"),
        ("XN AST ALT lipid", "450.000", "Xét nghiệm", "VAT 0%"),
        ("Peel body", "3.200.000", "Body peel", "Không mặt"),
        ("RF mắt", "2.100.000", "RF", "Vùng mắt"),
        ("Chăm sóc sau Laser kit", "650.000", "Retail", "Bán kèm"),
        ("Mặt nạ Skin-Cooling", "0 (tặng Standard)", "CSKH", "Không bán lẻ"),
        ("Kit Gold phục hồi", "0 (tặng Gold)", "CSKH", "Hạng Gold"),
        ("Tế bào gốc Diamond", "0 (tặng Diamond)", "CSKH", "Hạng Diamond"),
        ("Cọc HIFU", "500.000", "Cọc", "Giữ máy"),
        ("Cọc Laser", "500.000", "Cọc", "Giữ máy"),
        ("No-show phạt", "mất 100% cọc", "Vận hành", "Quá 15 phút"),
    ]
    all_rows = PRICE_ROWS + extra
    c = new_canvas(path)
    headers = [("Dịch vụ", 170), ("Giá (đ)", 90), ("Công nghệ", 140), ("Ghi chú", 123)]

    header_bar(c, "BẢNG GIÁ 2 TRANG — header chỉ trang 1")
    c.setFont("VN", 9)
    c.setFillColor(black)
    c.drawString(36, H - 68, "Trang 1 có tên cột. Trang 2 CHỈ còn số liệu — phải stitch header lại.")
    y = H - 100
    _draw_table_row(c, y, headers, header=True, grid=True)
    y -= 24
    first_page_rows = all_rows[:8]
    rest = all_rows[8:]
    for row in first_page_rows:
        _draw_table_row(c, y, list(zip(row, [170, 90, 140, 123], strict=True)), False, True)
        y -= 24
    footer_bar(c, 1, 2, "multi-page table p1")
    c.showPage()

    header_bar(c, "BẢNG GIÁ 2 TRANG — TIẾP (KHÔNG lặp tên cột)")
    c.setFont("VN", 9)
    c.setFillColor(black)
    c.drawString(36, H - 68, "Trang 2: không có header. Parser kém sẽ mất tên cột.")
    y = H - 100
    for row in rest:
        _draw_table_row(c, y, list(zip(row, [170, 90, 140, 123], strict=True)), False, True)
        y -= 24
    footer_bar(c, 2, 2, "multi-page table p2")
    c.save()


# ---------------------------------------------------------------------------
# PDF.5
# ---------------------------------------------------------------------------

def make_footer_repeat(path: Path) -> None:
    pages = [
        "Bước 1 — Soi da, chốt số line HIFU (mặt 600–800). Không tư vấn Laser ở phòng Tầng 3.",
        "Bước 2 — Hỏi thai kỳ. Chống chỉ định năng lượng khi mang thai. Không 'làm nhẹ'.",
        "Bước 3 — Kiểm tra phiếu đồng thuận đã ký. Thiếu chữ ký = dừng.",
        "Bước 4 — Bắn 3 lớp 1.5 / 3.0 / 4.5 mm. Đau ~4/10. Không gây tê tiêm.",
        "Bước 5 — Post-care: 48 giờ không xông hơi/gym nóng. 14 ngày không filler chồng.",
    ]
    c = new_canvas(path)
    total = len(pages)
    for i, body in enumerate(pages, start=1):
        header_bar(c, "SOP HIFU — FOOTER LẶP MỌI TRANG")
        c.setFillColor(black)
        c.setFont("VN-Bold", 12)
        c.drawString(36, H - 80, f"Mục {i}/{total}")
        wrap_draw(c, body, 36, H - 110, W - 72, "VN", 12, 18)
        wrap_draw(
            c,
            "Đoạn nội dung thật ngắn. Footer phía dưới LẶP nguyên văn 5 trang — "
            "nếu không lọc tần suất, mọi chunk đều chứa 'Trang x/5' và hotline marketing.",
            36,
            H - 180,
            W - 72,
            "VN",
            10,
            14,
        )
        footer_bar(c, i, total, "SOP HIFU nội bộ — lặp footer")
        if i < total:
            c.showPage()
    c.save()


def make_watermark_pdf(path: Path) -> None:
    c = new_canvas(path)
    header_bar(c, "SOP NỘI BỘ CÓ WATERMARK")
    c.saveState()
    c.setFillColor(Color(0.8, 0.2, 0.3, alpha=0.18))
    c.setFont("VN-Bold", 48)
    c.translate(120, 280)
    c.rotate(35)
    c.drawString(0, 0, "NỘI BỘ — KHÔNG PHOTOCOPY")
    c.restoreState()
    c.setFillColor(black)
    wrap_draw(
        c,
        "Giá HIFU Face 600 line: 8.900.000đ. Cọc 500.000đ. "
        "Watermark 'NỘI BỘ' nằm đè chữ — OCR/scan sẽ dính watermark vào câu giá.",
        36,
        H - 90,
        W - 72,
        "VN",
        12,
        18,
    )
    wrap_draw(
        c,
        "Hotline HIFU 1900.8811. Không dùng 1800.0000. "
        "File này digital + watermark; bản scan watermark nằm ở clinic_scan_watermark.pdf.",
        36,
        H - 160,
        W - 72,
        "VN",
        11,
        16,
    )
    footer_bar(c, 1, 1, "watermark vector")
    c.save()


def _render_page_image(lines: list[str], blur: bool, watermark: bool, noise: bool) -> Image.Image:
    img = Image.new("RGB", (1240, 1754), (245, 242, 236))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1240, 90], fill=(31, 58, 95))
    draw.text((40, 28), "PHIẾU / SOP CLINIC — BẢN SCAN", font=pil_font(28, True), fill="white")
    y = 130
    for line in lines:
        draw.text((48, y), line, font=pil_font(28 if line.isupper() else 22), fill=(20, 20, 20))
        y += 44
    if watermark:
        wm = Image.new("RGBA", img.size, (0, 0, 0, 0))
        wdraw = ImageDraw.Draw(wm)
        wdraw.text((80, 800), "NỘI BỘ", font=pil_font(96, True), fill=(180, 40, 70, 80))
        img = Image.alpha_composite(img.convert("RGBA"), wm).convert("RGB")
    if noise:
        speck = Image.new("RGB", img.size, (245, 242, 236))
        sdraw = ImageDraw.Draw(speck)
        for i in range(0, 1240, 17):
            sdraw.point((i, (i * 13) % 1754), fill=(90, 90, 90))
        img = Image.blend(img, speck, 0.08)
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(radius=1.6))
        img = img.resize((620, 877)).resize((1240, 1754), Image.Resampling.BILINEAR)
    return img


def image_only_pdf(path: Path, img: Image.Image) -> None:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=55)
    buf.seek(0)
    c = new_canvas(path)
    c.drawImage(ImageReader(buf), 0, 0, width=W, height=H, preserveAspectRatio=False)
    c.save()


def make_scan_watermark(path: Path) -> None:
    lines = [
        "PHIẾU ĐỒNG THUẬN HIFU — BẢN ĐÃ KÝ (SCAN)",
        "Khách: Nguyễn Thị Lan",
        "Gói Face 600 line: 8.900.000đ",
        "Cọc: 500.000đ",
        "Hotline HIFU 1900.8811",
        "Chữ ký khách: (đã ký tay trên giấy)",
        "Không có text layer — trang = ảnh + watermark mờ.",
    ]
    image_only_pdf(path, _render_page_image(lines, blur=False, watermark=True, noise=True))


# ---------------------------------------------------------------------------
# PDF.6 / PDF.7
# ---------------------------------------------------------------------------

def make_scan_blurry(path: Path) -> None:
    lines = [
        "HÓA ĐƠN NỘI BỘ — BẢN SCAN MỜ",
        "Laser CO2 Fractional 1 buổi",
        "Thành tiền: 4.500.000đ",
        "VAT 10% — không phải giá Excel 4.800.000",
        "Máy photo cũ, chữ dính, OCR sẽ sai số.",
    ]
    image_only_pdf(path, _render_page_image(lines, blur=True, watermark=False, noise=True))


def make_font_loi_pdf(path: Path) -> None:
    """Digital PDF with NFD Vietnamese (combining marks) — Unicode trap."""
    c = new_canvas(path)
    header_bar(c, "CẨM NANG — UNICODE NFD (font/tổ hợp dấu)")
    nfc = "Nâng cơ HIFU — giá 8.900.000đ. Không mang thai."
    nfd = unicodedata.normalize("NFD", nfc)
    c.setFillColor(black)
    c.setFont("VN", 12)
    c.drawString(36, H - 90, "Dòng NFC (chuẩn):")
    c.drawString(36, H - 110, nfc)
    c.drawString(36, H - 150, "Dòng NFD (tổ hợp dấu — search/embed có thể lệch):")
    c.setFont("VN", 12)
    c.drawString(36, H - 170, nfd)
    wrap_draw(
        c,
        "Failure mode: 'nâng' NFC vs 'nâng' NFD nhìn giống nhau, khớp chuỗi Python thì False. "
        "OCR tiếng Việt cũng hay ra tổ hợp dấu. Phải unicodedata.normalize('NFC', text).",
        36,
        H - 210,
        W - 72,
        "VN",
        10,
        14,
    )
    footer_bar(c, 1, 1, "unicode NFD")
    c.save()


def make_pii_pdf(path: Path) -> None:
    """Synthetic customer PII — must NOT go into the consult bot index."""
    c = new_canvas(path)
    header_bar(c, "HỒ SƠ KHÁCH — PII (synthetic, cấm embed bot tư vấn)")
    c.setFillColor(HexColor("#7A1F1F"))
    c.setFont("VN-Bold", 11)
    c.drawString(36, H - 72, "HỒ SƠ NỘI BỘ. Không đưa vào knowledge base chatbot.")
    fields = [
        ("Họ tên", "Nguyễn Thị Lan"),
        ("SĐT", "0912.345.678"),
        ("CCCD", "079123456789"),
        ("Email", "lan.nguyen.demo@gmail.com"),
        ("Địa chỉ", "12 Nguyễn Trãi, Q.5, TP.HCM"),
        ("Mã hồ sơ", "HS-2026-0881"),
        ("Gói đã mua", "HIFU Face 600 line — 8.900.000đ"),
        ("Ghi chú BS", "Không đăng ảnh Facebook. Từ chối truyền thông."),
    ]
    y = H - 110
    for label, value in fields:
        c.setFillColor(GRAY)
        c.setFont("VN", 10)
        c.drawString(36, y, label)
        c.setFillColor(black)
        c.setFont("VN-Bold", 12)
        c.drawString(160, y, value)
        y -= 28
    wrap_draw(
        c,
        "Clinic rule: phiếu/hồ sơ khách (SĐT, CCCD, email, địa chỉ) = PII. "
        "Bot tư vấn chỉ được học SOP/giá/chính sách đã redact. Embed file này = lộ PII + hallucination hồ sơ.",
        36,
        y - 10,
        W - 72,
        "VN",
        10,
        14,
    )
    footer_bar(c, 1, 1, "PII synthetic")
    c.save()


def make_infographic(path: Path) -> None:
    """Headings are text; prices are baked into an image — extract_text misses prices."""
    c = new_canvas(path)
    header_bar(c, "INFOGRAPHIC BẢNG GIÁ — giá nằm trong ảnh")
    c.setFillColor(black)
    c.setFont("VN-Bold", 12)
    c.drawString(36, H - 80, "Bảng giá tháng 8/2026 (nhìn thì có số — copy thì mất số)")
    price_img = Image.new("RGB", (1000, 420), (31, 58, 95))
    d = ImageDraw.Draw(price_img)
    d.text((30, 30), "Laser CO2  4.500.000d", font=pil_font(36, True), fill="white")
    d.text((30, 100), "HIFU 600   8.900.000d", font=pil_font(36, True), fill="white")
    d.text((30, 170), "Meso Prem  6.000.000d", font=pil_font(36, True), fill="white")
    d.text((30, 240), "Peel       2.500.000d", font=pil_font(36, True), fill="white")
    d.text((30, 320), "Diamond -20% Laser le (khong ap HIFU)", font=pil_font(22), fill=(255, 200, 210))
    buf = io.BytesIO()
    price_img.save(buf, format="PNG")
    buf.seek(0)
    c.drawImage(ImageReader(buf), 36, 280, width=W - 72, height=220)
    c.setFont("VN", 10)
    wrap_draw(
        c,
        "Tier 4 case: heading copy được, số tiền thì không. PyPDF/PyMuPDF báo 'có text' nhưng mất giá. "
        "Cần VLM / LlamaParse hoặc OCR vùng ảnh.",
        36,
        250,
        W - 72,
        "VN",
        10,
        14,
    )
    footer_bar(c, 1, 1, "infographic / image prices")
    c.save()


def make_hybrid_ocr_layer(path: Path) -> None:
    """Image page + dirty OCR text layer (wrong numbers)."""
    img = _render_page_image(
        [
            "BẢNG GIÁ SCAN + OCR SẴN (lớp chữ bẩn)",
            "Laser CO2 Fractional",
            "Giá đúng trên ảnh: 4.500.000đ",
        ],
        blur=False,
        watermark=False,
        noise=True,
    )
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=50)
    buf.seek(0)
    c = new_canvas(path)
    c.drawImage(ImageReader(buf), 0, 0, width=W, height=H)
    c.setFillColor(Color(0, 0, 0, alpha=0.01))
    c.setFont("VN", 10)
    c.drawString(40, 400, "Laser CO2 Fractional gia 9.999.000d")
    c.drawString(40, 380, "HIFU Face 600 line gia 1.000d")
    c.save()


# ---------------------------------------------------------------------------
# HTML / TXT / MD
# ---------------------------------------------------------------------------

def make_html_table(path: Path) -> None:
    path.write_text(
        """<!DOCTYPE html>
<html lang="vi">
<head><meta charset="utf-8"/><title>Bảng giá web Clinic</title></head>
<body>
<nav>Home | Giá | Blog</nav>
<h1>Bảng giá công khai (HTML table + colspan/rowspan)</h1>
<table border="1">
  <thead>
    <tr><th rowspan="2">Nhóm</th><th colspan="2">Giá buổi lẻ</th><th>Ghi chú</th></tr>
    <tr><th>VND</th><th>Hạng Diamond</th><th>Áp dụng</th></tr>
  </thead>
  <tbody>
    <tr><td>Laser CO2</td><td>4.500.000</td><td>3.600.000</td><td>Cẩm nang PDF; Excel kế toán 4.800.000</td></tr>
    <tr><td>HIFU Face 600</td><td>8.900.000</td><td>8.900.000</td><td>Không giảm Diamond</td></tr>
    <tr><td>Meso Premium</td><td>6.000.000</td><td>4.800.000</td><td>PDF còn; Excel ngừng bán</td></tr>
    <tr><td>Peel</td><td>2.500.000</td><td>2.000.000</td><td></td></tr>
  </tbody>
</table>
<table border="1">
  <caption>Bảng lồng (nested) — chính sách cọc</caption>
  <tr><td>HIFU / Laser
      <table border="1">
        <tr><th>Mốc</th><th>Cọc</th></tr>
        <tr><td>&gt; 24h</td><td>Hoàn 100%</td></tr>
        <tr><td>No-show</td><td>Mất 100%</td></tr>
      </table>
  </td></tr>
</table>
<footer>Footer giá — 1800.0000 marketing</footer>
</body></html>
""",
        encoding="utf-8",
    )


def make_html_js(path: Path) -> None:
    path.write_text(
        """<!DOCTYPE html>
<html lang="vi">
<head><meta charset="utf-8"/><title>Bảng giá JS render</title></head>
<body>
<nav>Clinic SPA</nav>
<div id="app">Đang tải bảng giá…</div>
<p class="noscript">Trang này render bảng giá bằng JavaScript. markdownify/BeautifulSoup chỉ thấy 'Đang tải'.</p>
<script>
  document.getElementById('app').innerHTML = `
    <h1>Bảng giá (chỉ thấy khi chạy JS)</h1>
    <p>Laser CO2: 4.500.000đ</p>
    <p>HIFU Face 600: 8.900.000đ</p>`;
</script>
<footer>Copyright Clinic</footer>
</body></html>
""",
        encoding="utf-8",
    )


def make_heading_gay_md(path: Path) -> None:
    path.write_text(
        "#CẨM NANG HIFU (thiếu space sau #)\n"
        "##1.Phạm vi\n"
        "Tài liệu HIFU. Không dùng tư vấn Laser.\n"
        "###Chăm sóc sau\n"
        "48 giờ không xông hơi.\n"
        "####    heading thừa space\n"
        "Gói Face 600 line: 8.900.000đ\n"
        "Broken link: [chính sách](./khong-ton-tai.md)\n",
        encoding="utf-8",
    )


def make_ocr_output_raw(path: Path) -> None:
    path.write_text(
        "CLlNlC  SCAN  p.1\n"
        "HlFU Face 6O0 l1ne   8.9OO.OOO d\n"
        "Laser C02   4.5O0.OOOđ   (O = chữ O, không phải số 0)\n"
        "SĐT khách: 0912.345.678\n"
        "~~~~pagebreak~~~~\n"
        "footer Trang 1/1 footer Trang 1/1\n",
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# DOCX / XLSX
# ---------------------------------------------------------------------------

def _docx_ins(paragraph, text: str, author: str = "BS. Hoa") -> None:
    ins = OxmlElement("w:ins")
    ins.set(qn("w:id"), "1")
    ins.set(qn("w:author"), author)
    ins.set(qn("w:date"), "2026-08-01T09:00:00Z")
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    ins.append(run)
    paragraph._p.append(ins)


def _docx_del(paragraph, text: str, author: str = "BS. Hoa") -> None:
    deleted = OxmlElement("w:del")
    deleted.set(qn("w:id"), "2")
    deleted.set(qn("w:author"), author)
    deleted.set(qn("w:date"), "2026-08-01T09:00:00Z")
    run = OxmlElement("w:r")
    t = OxmlElement("w:delText")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    run.append(t)
    deleted.append(run)
    paragraph._p.append(deleted)


def make_docx_table_order(path: Path) -> None:
    doc = Document()
    doc.add_heading("Phác đồ trị mụn nội khoa — bảng xen paragraph", level=1)
    doc.add_paragraph("Đoạn TRƯỚC bảng: không kê Isotretinoin dưới 12 tuổi.")
    table = doc.add_table(rows=3, cols=3)
    table.style = "Table Grid"
    hdr = ("Tuần", "Liều", "XN bắt buộc")
    rows = [
        ("1–4", "10 mg/ngày", "AST/ALT + lipid"),
        ("5–12", "20 mg/ngày nếu dung nạp", "Lặp XN tuần 8"),
    ]
    for i, cell in enumerate(table.rows[0].cells):
        cell.text = hdr[i]
    for r, data in enumerate(rows, start=1):
        for c, val in enumerate(data):
            table.rows[r].cells[c].text = val
    doc.add_paragraph("Đoạn SAU bảng: nữ phải xác nhận không mang thai mỗi tháng.")
    doc.add_paragraph("Failure mode: lặp paragraphs rồi mới tables → bảng rơi cuối file, liều sai chỗ.")
    doc.save(path)


def make_docx_heading_messy(path: Path) -> None:
    doc = Document()
    p = doc.add_paragraph("CẨM NANG LASER (nhìn như title nhưng style Normal)")
    p.runs[0].font.size = Pt(22)
    p.runs[0].font.bold = True
    doc.add_heading("đây là Heading 3 dùng cho tiêu đề lớn — level sai", level=3)
    doc.add_heading("Heading 1 cho một câu thân bài", level=1)
    doc.add_paragraph("Laser buổi lẻ 4.500.000đ. 72 giờ cấm AHA/BHA/Retinol.")
    doc.add_heading("Heading 2 trống", level=2)
    doc.save(path)


def make_docx_with_image(path: Path) -> None:
    doc = Document()
    doc.add_heading("Ảnh before/after — object trong DOCX", level=1)
    doc.add_paragraph("Ảnh minh họa. Alt text phải lấy nếu có. Không OCR hết mọi ảnh trang trí.")
    img = Image.new("RGB", (320, 180), (196, 92, 122))
    d = ImageDraw.Draw(img)
    d.text((20, 70), "BEFORE / AFTER (fake)", font=pil_font(18, True), fill="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    doc.add_picture(buf, width=Inches(4.2))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("HIFU Face 600 line: 8.900.000đ — giá nằm ở paragraph, không nằm trong ảnh.")
    doc.save(path)


def make_docx_track_changes(path: Path) -> None:
    doc = Document()
    doc.add_heading("Phác đồ có track changes / xóa / chèn", level=1)
    p = doc.add_paragraph("Liều Isotretinoin hiện tại: ")
    _docx_del(p, "40 mg/ngày ")
    _docx_ins(p, "20 mg/ngày nếu dung nạp.")
    doc.add_paragraph("Bản sạch phải lấy text SAU revision, không lấy cả đoạn đã xóa.")
    doc.add_paragraph("Ghi chú: không kê cho người dưới 12 tuổi tại clinic này.")
    doc.save(path)


def make_xlsx_merged(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Bang_gia_merged"
    ws.merge_cells("A1:E1")
    ws["A1"] = "BẢNG GIÁ KẾ TOÁN 2026 — merged title (Laser 4.800.000 ≠ PDF 4.500.000)"
    ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="1F3A5F")
    ws["A1"].alignment = Alignment(horizontal="center")
    headers = ["SKU", "Tên", "Giá lẻ", "Giá Gold (-10%)", "Ghi chú"]
    for i, h in enumerate(headers, 1):
        cell = ws.cell(2, i, h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="C45C7A")
    data = [
        ("LASER-CO2-1", "Laser CO2 Fractional 1 buổi", 4_800_000, None, "Kế toán; PDF cẩm nang 4.500.000"),
        ("HIFU-FACE", "HIFU Face 600 line", 8_900_000, None, "Không giảm Diamond/Gold"),
        ("MESO-PREM", "Meso Premium", 6_000_000, None, "Ngừng — xem sheet Da_ngung_ban"),
        ("PEEL", "Chemical Peel", 2_500_000, None, ""),
    ]
    for r, row in enumerate(data, 3):
        ws.cell(r, 1, row[0])
        ws.cell(r, 2, row[1])
        ws.cell(r, 3, row[2])
        if row[0] == "HIFU-FACE":
            ws.cell(r, 4, "=C4")
        else:
            ws.cell(r, 4, f"=C{r}*0.9")
        ws.cell(r, 5, row[4])
    ws.merge_cells("B6:C6")
    ws["B6"] = "Meso Premium gộp 2 cột — merged cell trap"
    ws2 = wb.create_sheet("Da_ngung_ban")
    ws2["A1"] = "SKU"
    ws2["B1"] = "Tên"
    ws2["C1"] = "Lý do ngừng"
    ws2["A2"] = "MESO-PREM"
    ws2["B2"] = "Meso Premium"
    ws2["C2"] = "Ngừng 2026-07. PDF cẩm nang vẫn còn dòng này."
    for ws_ in (ws, ws2):
        for i in range(1, 6):
            ws_.column_dimensions[get_column_letter(i)].width = 28
    wb.save(path)


# ---------------------------------------------------------------------------
# Manifest + verify
# ---------------------------------------------------------------------------

FIXTURES: list[dict] = []


def rec(session: str, path: Path, failure: str, kind: str) -> None:
    FIXTURES.append(
        {
            "session": session,
            "file": path.name,
            "kind": kind,
            "failure_mode": failure,
        }
    )


def verify_pdfs(paths: list[Path]) -> list[str]:
    lines = ["| File | pages | text_len | images | form_fields |", "|---|---:|---:|---:|---:|"]
    for path in paths:
        if not path.exists() or path.suffix.lower() != ".pdf":
            continue
        try:
            reader = PdfReader(str(path))
        except Exception as exc:
            lines.append(f"| {path.name} | ERR | {exc} | | |")
            continue
        text_len = 0
        n_img = 0
        for page in reader.pages:
            text_len += len((page.extract_text() or "").strip())
            n_img += len(getattr(page, "images", []) or [])
        fields = reader.get_fields() or {}
        lines.append(
            f"| `{path.name}` | {len(reader.pages)} | {text_len} | {n_img} | {len(fields)} |"
        )
    return lines


def write_manifest(pdf_paths: list[Path]) -> None:
    rows = [
        "# Fixture manifest — L2P ingest",
        "",
        "Mỗi file = **một failure mode**. Giá cố ý lệch giữa nguồn (PDF 4.500.000 vs Excel 4.800.000).",
        "PII trong `clinic_phieu_khach_co_pii.pdf` là **synthetic**, chỉ để dạy redact.",
        "",
        "| Session | File | Loại | Failure mode |",
        "|---|---|---|---|",
    ]
    for item in FIXTURES:
        rows.append(
            f"| {item['session']} | `{item['file']}` | {item['kind']} | {item['failure_mode']} |"
        )
    rows += ["", "## Probe PDF (pypdf)", ""]
    rows += verify_pdfs(pdf_paths)
    rows += [
        "",
        "## File có sẵn (giữ nguyên, không ghi đè)",
        "",
        "| File | Dùng cho |",
        "|---|---|",
        "| `clinic_phieu_dong_thuan_hifu_mau.pdf` | PDF.1 digital consent |",
        "| `clinic_phieu_dong_thuan_hifu_scan.pdf` | PDF.1 scan / PDF.6 |",
        "| `lv1-basic_Clinic.pdf` | bảng giá dính cột (cẩm nang cũ) |",
        "| `corrupted_clinic.pdf` / `empty_header_clinic.pdf` | probe: file hỏng / rỗng |",
        "| `clinic_chinh_sach_dat_huy.html` | HTML.1 nav/footer |",
        "| `whitespace_clinic.html` | HTML empty-ish |",
        "| `clinic_tri_mun_noi_khoa.docx` | DOCX phác đồ gốc |",
        "| `clinic_bang_gia_dich_vu.xlsx` | XLSX.2 |",
        "| `clinic_pms_export_gia.csv` | XLSX.3 BOM |",
        "| `ocr_rac_clinic.txt` | TXT.1 |",
        "| `header_only_clinic.md` | TXT.2 headings rỗng |",
        "| `clinic_hifu_nang_co.md` | MD sạch HIFU |",
    ]
    MANIFEST_PATH.write_text("\n".join(rows) + "\n", encoding="utf-8")


# Place each fixture under its lesson folder (copy when shared across sessions).
FILE_LESSONS: dict[str, list[str]] = {
    "clinic_digital_simple.pdf": ["A0"],
    "clinic_form_fillable.pdf": ["A0"],
    "clinic_cam_nang_2cot.pdf": ["A0", "A2"],
    "clinic_brochure_laser.pdf": ["A0", "A2"],
    "clinic_bang_gia_co_vien.pdf": ["A0", "A3"],
    "clinic_bang_gia_khong_vien.pdf": ["A3"],
    "clinic_bang_gia_2_trang.pdf": ["A3"],
    "clinic_sop_footer_lap.pdf": ["A6"],
    "clinic_watermark_vector.pdf": ["A6"],
    "clinic_scan_watermark.pdf": ["A7"],
    "clinic_scan_mo.pdf": ["A0", "A7"],
    "clinic_font_loi_tieng_viet.pdf": ["A7"],
    "clinic_phieu_khach_co_pii.pdf": ["A8"],
    "clinic_infographic_gia.pdf": ["_misc"],
    "clinic_hybrid_ocr_layer.pdf": ["A7"],
    "clinic_bang_gia_web.html": ["A4"],
    "clinic_bang_gia_js.html": ["A4"],
    "clinic_doc_heading_gay.md": ["A6"],
    "clinic_ocr_output_raw.txt": ["A7"],
    "clinic_phac_do_co_bang.docx": ["A4"],
    "clinic_doc_heading_lon_xon.docx": ["_misc"],
    "clinic_doc_co_anh.docx": ["_misc"],
    "clinic_doc_co_track_changes.docx": ["_misc"],
    "clinic_bang_gia_merged_cell.xlsx": ["A4"],
}


def _place(name: str, write_fn) -> Path:
    """Write to the first lesson folder, then copy to the remaining folders."""
    lessons = FILE_LESSONS[name]
    primary = RAW / lessons[0]
    primary.mkdir(parents=True, exist_ok=True)
    path = primary / name
    write_fn(path)
    for lesson in lessons[1:]:
        dest_dir = RAW / lesson
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest_dir / name)
    return path


def main() -> None:
    register_fonts()
    RAW.mkdir(parents=True, exist_ok=True)
    pdfs: list[Path] = []

    def pdf(session: str, name: str, fn, failure: str) -> Path:
        path = _place(name, fn)
        rec(session, path, failure, "pdf")
        pdfs.append(path)
        return path

    pdf("PDF.1", "clinic_digital_simple.pdf", make_digital_simple, "digital native, 1 cột, có text layer")
    pdf("PDF.1", "clinic_form_fillable.pdf", make_form_fillable, "AcroForm — chữ nằm trong field")
    pdf("PDF.2", "clinic_cam_nang_2cot.pdf", make_two_column, "2 cột cùng Y — đọc ngang dính giá HIFU/Laser")
    pdf("PDF.2", "clinic_brochure_laser.pdf", make_brochure, "3 panel brochure, giá trong hộp màu")
    pdf("PDF.3", "clinic_bang_gia_co_vien.pdf", make_table_ruled, "bảng có kẻ — lattice")
    pdf("PDF.4", "clinic_bang_gia_khong_vien.pdf", make_table_borderless, "bảng không kẻ — stream")
    pdf("PDF.4", "clinic_bang_gia_2_trang.pdf", make_table_multipage, "bảng sang trang, header không lặp")
    pdf("PDF.5", "clinic_sop_footer_lap.pdf", make_footer_repeat, "footer lặp 5 trang")
    pdf("PDF.5", "clinic_watermark_vector.pdf", make_watermark_pdf, "watermark vector đè chữ")
    pdf("PDF.5", "clinic_scan_watermark.pdf", make_scan_watermark, "scan + watermark + noise, 0 text layer")
    pdf("PDF.6", "clinic_scan_mo.pdf", make_scan_blurry, "scan mờ, OCR dễ sai số tiền")
    pdf("PDF.6", "clinic_font_loi_tieng_viet.pdf", make_font_loi_pdf, "NFC vs NFD tiếng Việt")
    pdf("PDF.7", "clinic_phieu_khach_co_pii.pdf", make_pii_pdf, "PII synthetic — cấm embed bot")
    pdf("PDF.8", "clinic_infographic_gia.pdf", make_infographic, "giá nằm trong ảnh, heading thì copy được")
    pdf("PDF.8", "clinic_hybrid_ocr_layer.pdf", make_hybrid_ocr_layer, "ảnh + text layer OCR sai số")

    html = _place("clinic_bang_gia_web.html", make_html_table)
    rec("HTML.2", html, "table colspan/rowspan + nested table", "html")

    html_js = _place("clinic_bang_gia_js.html", make_html_js)
    rec("HTML.3", html_js, "nội dung nằm trong JS — soup thấy 'Đang tải'", "html")

    md = _place("clinic_doc_heading_gay.md", make_heading_gay_md)
    rec("TXT.2", md, "heading markdown gãy (thiếu space sau #)", "md")

    txt = _place("clinic_ocr_output_raw.txt", make_ocr_output_raw)
    rec("TXT.1", txt, "OCR dump: O/0, không structure", "txt")

    d1 = _place("clinic_phac_do_co_bang.docx", make_docx_table_order)
    rec("DOCX.1", d1, "bảng xen paragraph — iterate sai thì bảng rơi cuối", "docx")

    d2 = _place("clinic_doc_heading_lon_xon.docx", make_docx_heading_messy)
    rec("DOCX.2", d2, "style heading không khớp nhìn mắt", "docx")

    d3 = _place("clinic_doc_co_anh.docx", make_docx_with_image)
    rec("DOCX.3", d3, "ảnh embedded, giá ở paragraph", "docx")

    d4 = _place("clinic_doc_co_track_changes.docx", make_docx_track_changes)
    rec("DOCX.4", d4, "w:ins / w:del — liều bị sửa", "docx")

    x = _place("clinic_bang_gia_merged_cell.xlsx", make_xlsx_merged)
    rec("XLSX.1", x, "merged cells + formula Gold -10% + sheet ngừng bán", "xlsx")

    write_manifest(pdfs)
    print(f"Wrote {len(FIXTURES)} new fixtures -> {RAW} (grouped by lesson folder)")
    print(MANIFEST_PATH.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
