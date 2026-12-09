"""Generate public PDFs from the SQLite services table — fixtures for
normalization / table-joining exercises.

Source of truth: data/public/sql/clinic.db (services table).
Output: data/public/exports/

Each PDF exercises one parse failure mode when converting to markdown/DataFrame.
Does not read the legacy data archive / data/raw folders.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdf_canvas

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "public" / "sql" / "clinic.db"
OUT_DIR = ROOT / "data" / "public" / "exports"

FONT_REG = Path(r"C:\Windows\Fonts\arial.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")

W, H = A4
NAVY = HexColor("#1F3A5F")
PINK = HexColor("#C45C7A")
LINE = HexColor("#CCCCCC")

# Standard column widths: Code | Name | Unit | Price | Note
COL_W = [70, 145, 50, 80, 178]
HEADERS = ["Mã", "Tên dịch vụ", "Đơn vị", "Giá (đ)", "Ghi chú"]


def register_fonts() -> None:
    pdfmetrics.registerFont(TTFont("VN", str(FONT_REG)))
    pdfmetrics.registerFont(TTFont("VN-Bold", str(FONT_BOLD)))


def fmt_price(vnd: int | None) -> str:
    if vnd is None:
        return ""
    return f"{vnd:,}".replace(",", ".")


def load_services() -> list[dict]:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Missing {DB_PATH}. Run first: python data/public/sql/init_services.py"
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT service_id, category, service_name, unit, price_vnd, description
        FROM services
        ORDER BY category, service_id
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def new_canvas(path: Path) -> pdf_canvas.Canvas:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = pdf_canvas.Canvas(str(path), pagesize=A4)
    c.setTitle(path.stem)
    c.setAuthor("Clinic public fixtures (SQL-first)")
    return c


def header_bar(c: pdf_canvas.Canvas, title: str) -> None:
    c.setFillColor(NAVY)
    c.rect(0, H - 48, W, 48, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("VN-Bold", 12)
    c.drawString(36, H - 30, title)


def footer_bar(c: pdf_canvas.Canvas, page: int, total: int) -> None:
    text = f"Trang {page}/{total}  |  Nha Khoa Đông Nam  |  Hotline 0972.411.411"
    c.setFillColor(PINK)
    c.rect(0, 0, W, 28, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("VN", 8)
    c.drawString(36, 10, text)


def fit_text(c: pdf_canvas.Canvas, text: str, font: str, size: int, max_width: float) -> str:
    """Truncate by real width; prefer breaking at whitespace, never mid-word if possible."""
    text = text or ""
    if c.stringWidth(text, font, size) <= max_width:
        return text
    words = text.split()
    if not words:
        return ""
    line = ""
    for word in words:
        trial = f"{line} {word}".strip()
        if c.stringWidth(trial, font, size) <= max_width:
            line = trial
        else:
            break
    if line:
        return line
    # First word alone is too long -> hard character cut.
    out = ""
    for ch in text:
        if c.stringWidth(out + ch, font, size) > max_width:
            break
        out += ch
    return out


def draw_row(
    c: pdf_canvas.Canvas,
    y: float,
    cells: list[str],
    widths: list[float],
    *,
    header: bool,
    grid: bool,
) -> None:
    if len(cells) != len(widths):
        raise ValueError(f"cells ({len(cells)}) != widths ({len(widths)})")
    x = 36.0
    h = 22.0
    total_w = sum(widths)
    font = "VN-Bold" if header else "VN"
    size = 8
    if header:
        c.setFillColor(NAVY)
        c.rect(36, y - 6, total_w, h, fill=1, stroke=0)
        c.setFillColor(white)
    else:
        c.setFillColor(black)
    c.setFont(font, size)
    for text, width in zip(cells, widths, strict=True):
        if grid:
            c.setStrokeColor(LINE if not header else white)
            c.rect(x, y - 6, width, h, fill=0, stroke=1)
        shown = fit_text(c, text or "", font, size, width - 6)
        c.drawString(x + 3, y, shown)
        x += width


def wrap_paragraph(
    c: pdf_canvas.Canvas,
    text: str,
    x: float,
    y: float,
    *,
    font: str = "VN",
    size: int = 11,
    leading: float = 16,
    gap_after: float = 6,
) -> float:
    c.setFont(font, size)
    c.setFillColor(black)
    words = text.split()
    line = ""
    for word in words:
        trial = f"{line} {word}".strip()
        if c.stringWidth(trial, font, size) <= W - 72:
            line = trial
        else:
            c.drawString(x, y, line)
            y -= leading
            line = word
    if line:
        c.drawString(x, y, line)
        y -= leading + gap_after
    return y


def draw_heading(c: pdf_canvas.Canvas, text: str, y: float, *, size: int = 12) -> float:
    c.setFont("VN-Bold", size)
    c.setFillColor(black)
    c.drawString(36, y, text)
    return y - (size + 10)


def ensure_space(
    c: pdf_canvas.Canvas,
    y: float,
    need: float,
    *,
    title: str,
    page: list[int],
    total_pages: int,
) -> float:
    if y >= need:
        return y
    footer_bar(c, page[0], total_pages)
    c.showPage()
    page[0] += 1
    header_bar(c, title)
    return H - 80


def service_cells(
    row: dict,
    *,
    blank_unit: bool = False,
    note_override: str | None = None,
) -> list[str]:
    note = row["description"] or ""
    if note_override is not None:
        note = note_override
    return [
        row["service_id"],
        row["service_name"],
        "" if blank_unit else (row["unit"] or ""),
        fmt_price(row["price_vnd"]),
        note,
    ]


def make_co_vien(path: Path, rows: list[dict]) -> None:
    """Bordered table with a blank Unit cell (simulated forward-fill / rowspan)."""
    c = new_canvas(path)
    header_bar(c, "BẢNG GIÁ DỊCH VỤ")
    y = H - 80
    draw_row(c, y, HEADERS, COL_W, header=True, grid=True)
    y -= 24
    for row in rows:
        # DV_XRAY: leave Unit blank -> must be forward-filled from the row above.
        blank = row["service_id"] == "DV_XRAY"
        draw_row(
            c,
            y,
            service_cells(row, blank_unit=blank),
            COL_W,
            header=False,
            grid=True,
        )
        y -= 24
        if y < 60:
            break
    footer_bar(c, 1, 1)
    c.save()


def make_mat_ten_cot(path: Path, rows: list[dict]) -> None:
    """Single page, bordered table but NO header row from the start (not a page break)."""
    c = new_canvas(path)
    header_bar(c, "BẢNG GIÁ DỊCH VỤ")
    y = H - 80
    # Skip draw_row for HEADERS — data rows only.
    for row in rows[:12]:
        draw_row(c, y, service_cells(row), COL_W, header=False, grid=True)
        y -= 24
        if y < 60:
            break
    footer_bar(c, 1, 1)
    c.save()


def make_khong_vien(path: Path, rows: list[dict]) -> None:
    """No borders + first row merges Code|Name -> malformed 4-column layout."""
    c = new_canvas(path)
    header_bar(c, "BẢNG GIÁ DỊCH VỤ")
    y = H - 80
    draw_row(c, y, HEADERS, COL_W, header=True, grid=False)
    y -= 24

    # Row 1: merge Code + Name -> only 4 cells (schema mismatch).
    merged_w = [222, 55, 85, 161]
    first = rows[0]
    merged_cells = [
        f"{first['service_id']} {first['service_name']}",
        first["unit"] or "",
        fmt_price(first["price_vnd"]),
        first["description"] or "",
    ]
    draw_row(c, y, merged_cells, merged_w, header=False, grid=False)
    y -= 22

    for row in rows[1:]:
        draw_row(c, y, service_cells(row), COL_W, header=False, grid=False)
        y -= 22
        if y < 60:
            break
    footer_bar(c, 1, 1)
    c.save()


def make_2_trang(path: Path, rows: list[dict]) -> None:
    """Page 2 has no column header; page-1 notes are truncated mid-sentence."""
    if len(rows) < 10:
        raise ValueError("Need >=10 services to split into 2 meaningful pages.")

    split = 8
    page1, page2 = rows[:split], rows[split:]

    c = new_canvas(path)
    header_bar(c, "BẢNG GIÁ DỊCH VỤ")
    y = H - 80
    draw_row(c, y, HEADERS, COL_W, header=True, grid=True)
    y -= 24
    for row in page1:
        # Do not truncate descriptions — show them fully within column width.
        draw_row(c, y, service_cells(row), COL_W, header=False, grid=True)
        y -= 24
    footer_bar(c, 1, 2)
    c.showPage()

    # Page 2: do NOT redraw the column header — data rows only.
    header_bar(c, "BẢNG GIÁ DỊCH VỤ")
    y = H - 80
    for row in page2:
        draw_row(c, y, service_cells(row), COL_W, header=False, grid=True)
        y -= 24
    footer_bar(c, 2, 2)
    c.save()


def make_hai_bang_khac_nghia(path: Path, rows: list[dict]) -> None:
    """Price list + promo + holiday schedule (different structure, not a price table)."""
    niemyet = rows[:6]
    promo = []
    for row in rows[6:12]:
        r = dict(row)
        price = r["price_vnd"] or 0
        r["price_vnd"] = max(0, int(price * 0.85))
        r["description"] = "Ưu đãi tháng 11"
        promo.append(r)

    holiday_headers = ["Ngày", "Sự kiện", "Trạng thái"]
    holiday_w = [120, 220, 183]
    holidays = [
        ["01/01/2027", "Tết Dương lịch", "Nghỉ toàn bộ"],
        ["10/03/2027", "Giỗ Tổ Hùng Vương", "Nghỉ toàn bộ"],
    ]

    c = new_canvas(path)
    header_bar(c, "BẢNG GIÁ NIÊM YẾT")
    y = H - 80
    draw_row(c, y, HEADERS, COL_W, header=True, grid=True)
    y -= 24
    for row in niemyet:
        draw_row(c, y, service_cells(row), COL_W, header=False, grid=True)
        y -= 24
    footer_bar(c, 1, 3)
    c.showPage()

    header_bar(c, "CHƯƠNG TRÌNH KHUYẾN MÃI THÁNG 11")
    y = H - 80
    draw_row(c, y, HEADERS, COL_W, header=True, grid=True)
    y -= 24
    for row in promo:
        draw_row(c, y, service_cells(row), COL_W, header=False, grid=True)
        y -= 24
    footer_bar(c, 2, 3)
    c.showPage()

    header_bar(c, "LỊCH NGHỈ LỄ PHÒNG KHÁM")
    y = H - 80
    draw_row(c, y, holiday_headers, holiday_w, header=True, grid=True)
    y -= 24
    for cells in holidays:
        draw_row(c, y, cells, holiday_w, header=False, grid=True)
        y -= 24
    footer_bar(c, 3, 3)
    c.save()


def make_policy_narrative(path: Path) -> None:
    """Booking policy narrative + mixed fee table — does not match the services schema."""
    fee_headers = ["Trường hợp", "Hướng xử lý"]
    fee_w = [260, 263]
    fees = [
        ["Hủy / đổi lịch sớm", "Liên hệ lễ tân hoặc 0972.411.411"],
        ["Đến trễ giờ hẹn", "Có thể phải xếp lại slot trong ngày"],
        ["Không đến đúng lịch", "Liên hệ lại để đặt lịch mới"],
    ]

    c = new_canvas(path)
    header_bar(c, "CHÍNH SÁCH ĐẶT LỊCH — NHA KHOA ĐÔNG NAM")
    y = H - 80
    y = wrap_paragraph(
        c,
        "1. Đặt lịch trước qua hotline 0972.411.411 hoặc tổng đài 1900.7141.",
        36,
        y,
    )
    y = wrap_paragraph(
        c,
        "2. Giờ làm việc: Thứ Hai – Thứ Bảy, 08:00 – 18:00 tại hai cơ sở TP.HCM.",
        36,
        y,
    )
    y = wrap_paragraph(
        c,
        "3. Cơ sở 1: 411 Nguyễn Kiệm, Phường Đức Nhuận. Cơ sở 2: 614 Lê Hồng Phong, Phường Vườn Lài.",
        36,
        y,
    )

    y -= 8
    c.setFont("VN-Bold", 11)
    c.setFillColor(black)
    c.drawString(36, y, "Bảng xử lý khi thay đổi lịch hẹn:")
    y -= 24
    draw_row(c, y, fee_headers, fee_w, header=True, grid=True)
    y -= 24
    for cells in fees:
        draw_row(c, y, cells, fee_w, header=False, grid=True)
        y -= 24

    y -= 8
    y = wrap_paragraph(
        c,
        "4. Khám và tư vấn 1:1 được miễn phí; chụp CT Cone Beam 3D khi bác sĩ chỉ định đánh giá.",
        36,
        y,
    )
    y = wrap_paragraph(
        c,
        "5. Giá dịch vụ theo bảng giá niêm yết tại quầy / website nhakhoadongnam.com.",
        36,
        y,
    )
    footer_bar(c, 1, 1)
    c.save()


def make_gioi_thieu(path: Path) -> None:
    c = new_canvas(path)
    header_bar(c, "GIỚI THIỆU NHA KHOA ĐÔNG NAM")
    y = H - 80
    y = draw_heading(c, "1. Địa chỉ và giờ làm việc", y)
    y = wrap_paragraph(
        c,
        "Công ty TNHH Nha Khoa Đông Nam — Cơ sở 1: 411 Nguyễn Kiệm, Phường Đức Nhuận, TP.HCM. "
        "Cơ sở 2: 614 Lê Hồng Phong, Phường Vườn Lài, TP.HCM.",
        36,
        y,
    )
    y = wrap_paragraph(
        c,
        "Giờ làm việc: Thứ Hai – Thứ Bảy, 08:00 – 18:00. Hotline 0972.411.411 | "
        "Tổng đài 1900.7141 | (028) 7307.7141 | nhakhoadongnam@gmail.com",
        36,
        y,
    )
    y = draw_heading(c, "2. Đội ngũ bác sĩ", y)
    y = wrap_paragraph(
        c,
        "Bác sĩ Nguyễn Phú Nhân — CCHN 002254/HCM-CCHN; chuyên Implant, phục hình sứ trên Implant, "
        "Veneer và tiểu phẫu. Bác sĩ Trần Thị Xuân Dự — CCHN 008256/ĐL-CCHN; chuyên nha khoa tổng quát "
        "và phòng ngừa. Đội ngũ có chứng chỉ cấy ghép tại Bệnh viện Răng Hàm Mặt Trung ương TP.HCM.",
        36,
        y,
    )
    y = draw_heading(c, "3. Cơ sở vật chất", y)
    y = wrap_paragraph(
        c,
        "Trang bị X-quang, CT Cone Beam 3D, Scan 3Shape Trios, Piezotome và định vị Implant Navident; "
        "Lab CAD/CAM. Giấy phép: 03708/SYT-GPHĐ (Nguyễn Kiệm) và 01672/HCM-GPHĐ (Lê Hồng Phong).",
        36,
        y,
    )
    footer_bar(c, 1, 1)
    c.save()


def make_quy_trinh(path: Path) -> None:
    steps = [
        "1. Đặt lịch hẹn: Gọi 0972.411.411 hoặc 1900.7141. Khám/tư vấn miễn phí; CT Cone Beam 3D khi cần.",
        "2. Đến phòng khám: Có mặt trước giờ hẹn khoảng 15 phút. Mang CMND/CCCD; mang thêm phim cũ nếu có.",
        "3. Thăm khám và tư vấn: Bác sĩ khám, chỉ định chụp phim nếu cần, giải thích và báo giá trước điều trị.",
        "4. Thống nhất phác đồ: Xác nhận chi phí, lịch điều trị và điều kiện bảo hành (nếu có thẻ).",
        "5. Tiến hành điều trị: Thực hiện theo phác đồ đã thống nhất; tái khám theo lịch trên phiếu/thẻ.",
    ]
    c = new_canvas(path)
    header_bar(c, "QUY TRÌNH KHÁM — NHA KHOA ĐÔNG NAM")
    y = H - 80
    y = wrap_paragraph(
        c,
        "Để được đón tiếp đúng giờ tại 411 Nguyễn Kiệm hoặc 614 Lê Hồng Phong, vui lòng tuân thủ quy trình:",
        36,
        y,
    )
    for step in steps:
        y = wrap_paragraph(c, step, 36, y)
    y = wrap_paragraph(
        c,
        "Lưu ý: Thắc mắc lịch/chi phí/bảo hành — lễ tân hoặc hotline 0972.411.411 (T2–T7, 08:00–18:00).",
        36,
        y,
        font="VN-Bold",
        size=10,
    )
    footer_bar(c, 1, 1)
    c.save()


def make_bao_hanh(path: Path) -> None:
    warranty_headers = ["Loại phục hình", "Thời gian BH", "Ghi chú"]
    warranty_w = [180, 100, 243]
    warranty_rows = [
        ["Trụ Implant", "Trọn đời trụ", "Theo dòng trụ đã chọn"],
        ["Răng sứ Ceramco III", "3 năm", "BH khi sút/sứt do lỗi KT"],
        ["Răng sứ Titan", "5 năm", "Theo thẻ bảo hành"],
        ["Răng toàn sứ Zirconia", "10 năm", "Theo thẻ bảo hành"],
        ["Răng HI-Zirconia", "15 năm", "Theo thẻ bảo hành"],
        ["Veneer Laminate", "10 năm", "Theo thẻ bảo hành"],
    ]
    rejects = [
        "Răng gãy/vỡ do tai nạn, va đập hoặc ăn nhai đồ quá cứng (theo điều kiện trên chính sách).",
        "Dịch vụ điều trị bệnh lý (tủy, nha chu, nhổ răng, chỉnh nha, tẩy trắng…) theo danh mục không BH dài hạn.",
        "Không mang thẻ bảo hành khi yêu cầu hỗ trợ (với dịch vụ có phát hành thẻ).",
    ]

    c = new_canvas(path)
    header_bar(c, "CHÍNH SÁCH BẢO HÀNH — NHA KHOA ĐÔNG NAM")
    y = H - 80
    y = wrap_paragraph(
        c,
        "Theo công bố tại nhakhoadongnam.vn/chinh-sach-bao-hanh/. Dịch vụ có thẻ: mang thẻ đến nha khoa để được hỗ trợ.",
        36,
        y,
    )
    y = draw_heading(c, "1. Thời hạn bảo hành", y)
    draw_row(c, y, warranty_headers, warranty_w, header=True, grid=True)
    y -= 24
    for cells in warranty_rows:
        draw_row(c, y, cells, warranty_w, header=False, grid=True)
        y -= 24
    y -= 10
    y = draw_heading(c, "2. Trường hợp từ chối / không áp dụng", y)
    for item in rejects:
        y = wrap_paragraph(c, f"- {item}", 36, y)
    y = wrap_paragraph(c, "Hotline hỗ trợ: 0972.411.411", 36, y, font="VN-Bold", size=10)
    footer_bar(c, 1, 1)
    c.save()


def make_faq(path: Path) -> None:
    qa = [
        (
            "Hỏi: Khám và tư vấn răng tại nha khoa có mất phí không?",
            "Trả lời: Không. Miễn phí khám, tư vấn 1:1 cùng bác sĩ và chụp phim CT Cone Beam 3D. "
            "Đặt lịch: 0972.411.411 hoặc 1900.7141.",
        ),
        (
            "Hỏi: Chi phí trồng răng Implant tại Nha Khoa Đông Nam là bao nhiêu?",
            "Trả lời: Từ 16.500.000đ/trụ trọn gói (trụ Implant + Abutment + mão sứ kim loại), "
            "tùy dòng trụ (Biotem đến Straumann SLActive khoảng 34.000.000đ). Ghép xương, nâng xoang "
            "nếu cần được báo giá riêng sau khi chụp CT.",
        ),
        (
            "Hỏi: Mất răng toàn hàm thì có nhân giá 1 trụ với số răng không?",
            "Trả lời: Không. All-on-4 / All-on-6 chỉ cấy 4 hoặc 6 trụ giữ cả hàm. "
            "Giá Implant toàn hàm công bố từ khoảng 120.000.000đ/hàm tùy kỹ thuật.",
        ),
        (
            "Hỏi: Trồng răng Implant có đau không?",
            "Trả lời: Ca cấy dưới gây tê tại chỗ nên hầu như không đau trong lúc làm. "
            "Sau phẫu thuật có thể ê nhẹ vài ngày; bác sĩ kê thuốc và hướng dẫn chăm sóc.",
        ),
        (
            "Hỏi: Trụ Implant và răng sứ được bảo hành bao lâu?",
            "Trả lời: Trụ Implant bảo hành trọn đời theo công bố. Răng sứ theo dòng "
            "(ví dụ Zirconia 10 năm, Cercon/Zolid 15 năm, Lava đến 20 năm, Veneer 10 năm) kèm thẻ BH.",
        ),
        (
            "Hỏi: Bọc răng sứ mất bao lâu thì hoàn thành?",
            "Trả lời: Thông thường khoảng 5 ngày từ chuẩn bị răng, lấy dấu đến gắn sứ hoàn chỉnh; "
            "thời gian có thể đổi theo số lượng và tình trạng răng.",
        ),
        (
            "Hỏi: Nha Khoa Đông Nam có hỗ trợ trả góp không?",
            "Trả lời: Phòng khám không áp dụng trả góp 0% qua nha khoa hay bên thứ 3. "
            "Có thể cà thẻ tín dụng rồi tự chuyển đổi trả góp với ngân hàng phát hành thẻ.",
        ),
        (
            "Hỏi: Thanh toán Implant và răng sứ chia mấy đợt?",
            "Trả lời: Implant: 70% khi cấy trụ, 30% khi gắn sứ (thường sau 2–3 tháng). "
            "Răng sứ thẩm mỹ: 50% ngày mài/lấy dấu, 50% ngày gắn hoàn tất. "
            "Niềng răng: 70% ngày gắn mắc cài, 30% ngày tháo mắc cài.",
        ),
        (
            "Hỏi: Giờ làm việc và địa chỉ như thế nào?",
            "Trả lời: Thứ Hai – Thứ Bảy, 08:00 – 18:00. Cơ sở 1: 411 Nguyễn Kiệm, Phường Đức Nhuận. "
            "Cơ sở 2: 614 Lê Hồng Phong, Phường Vườn Lài, TP.HCM.",
        ),
        (
            "Hỏi: Có những dòng trụ Implant nào?",
            "Trả lời: Công bố gồm Biotem (Hàn Quốc), C-Tech (Ý), Himed HA (Mỹ), ETK Active (Pháp), "
            "Nobel Active (Thụy Điển), Straumann SLActive (Thụy Sĩ). Bác sĩ tư vấn dòng phù hợp sau CT.",
        ),
        (
            "Hỏi: Giá trọn gói Implant đã gồm những gì?",
            "Trả lời: Gồm trụ Implant, khớp nối Abutment và mão sứ kim loại. "
            "Muốn nâng cấp mão toàn sứ thì bù chênh lệch theo bảng giá sứ. "
            "Phẫu thuật hỗ trợ (ghép xương, nâng xoang) tính riêng khi cần.",
        ),
        (
            "Hỏi: Làm sao đặt lịch khám?",
            "Trả lời: Gọi hotline 0972.411.411, tổng đài 1900.7141, hoặc để lại SĐT trên website "
            "nhakhoadongnam.vn / nhakhoadongnam.com để được gọi lại trong giờ làm việc.",
        ),
    ]

    title = "CÂU HỎI THƯỜNG GẶP — NHA KHOA ĐÔNG NAM"
    # Split pages by estimated height (~100pt per Q&A block).
    pages: list[list[tuple[str, str]]] = [[]]
    used = 0
    budget = int(H - 80 - 50)
    for item in qa:
        block = 100
        if used + block > budget and pages[-1]:
            pages.append([])
            used = 0
        pages[-1].append(item)
        used += block

    total = len(pages)
    c = new_canvas(path)
    for pi, chunk in enumerate(pages, start=1):
        header_bar(c, title)
        y = H - 80
        for question, answer in chunk:
            y = wrap_paragraph(c, question, 36, y, font="VN-Bold", size=11)
            y = wrap_paragraph(c, answer, 36, y, size=10, leading=14, gap_after=4)
            y -= 8
        footer_bar(c, pi, total)
        if pi < total:
            c.showPage()
    c.save()


def write_readme(out: Path, files: list[tuple[str, str]]) -> None:
    lines = [
        "# Public PDF exports (SQL-first)",
        "",
        "Sinh từ `data/public/sql/clinic.db` bằng `scripts/generate_public_pdfs_from_sql.py`.",
        "",
        "| File | Case học |",
        "|---|---|",
    ]
    for name, purpose in files:
        lines.append(f"| `{name}` | {purpose} |")
    lines.append("")
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    register_fonts()
    rows = load_services()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    jobs: list[tuple[str, str]] = [
        (
            "services_bang_gia_co_vien.pdf",
            "Ô Đơn vị trống (DV_XRAY) → forward-fill",
        ),
        (
            "services_bang_gia_khong_vien.pdf",
            "Hàng đầu dính Mã+Tên → malformed / không SQL",
        ),
        (
            "services_bang_gia_2_trang.pdf",
            "Trang 2 không header cột → stitch",
        ),
        (
            "services_bang_gia_mat_ten_cot.pdf",
            "1 trang, không có hàng tên cột từ đầu (không phải cắt multi-page)",
        ),
        (
            "services_hai_bang_khac_nghia.pdf",
            "Niêm yết + KM + lịch nghỉ → không concat / lịch → narrative",
        ),
        (
            "chinh_sach_dat_huy.pdf",
            "Policy + bảng phụ phí mix → không khớp services → Vector",
        ),
        (
            "gioi_thieu_phong_kham.pdf",
            "Narrative thuần — chunking theo heading",
        ),
        (
            "quy_trinh_kham_benh.pdf",
            "Narrative list — chunking quy trình từng bước",
        ),
        (
            "chinh_sach_bao_hanh.pdf",
            "Narrative + bảng bảo hành mix → không SQL",
        ),
        (
            "cau_hoi_thuong_gap.pdf",
            "FAQ — semantic / từ đồng nghĩa",
        ),
    ]

    make_co_vien(OUT_DIR / "services_bang_gia_co_vien.pdf", rows)
    make_khong_vien(OUT_DIR / "services_bang_gia_khong_vien.pdf", rows)
    make_2_trang(OUT_DIR / "services_bang_gia_2_trang.pdf", rows)
    make_mat_ten_cot(OUT_DIR / "services_bang_gia_mat_ten_cot.pdf", rows)
    make_hai_bang_khac_nghia(OUT_DIR / "services_hai_bang_khac_nghia.pdf", rows)
    make_policy_narrative(OUT_DIR / "chinh_sach_dat_huy.pdf")
    make_gioi_thieu(OUT_DIR / "gioi_thieu_phong_kham.pdf")
    make_quy_trinh(OUT_DIR / "quy_trinh_kham_benh.pdf")
    make_bao_hanh(OUT_DIR / "chinh_sach_bao_hanh.pdf")
    make_faq(OUT_DIR / "cau_hoi_thuong_gap.pdf")

    for name, _ in jobs:
        print(f"OK  {(OUT_DIR / name).relative_to(ROOT)}")

    write_readme(OUT_DIR, jobs)
    print(f"README → {OUT_DIR / 'README.md'}")
    print(f"Generated {len(jobs)} PDFs.")


if __name__ == "__main__":
    main()
