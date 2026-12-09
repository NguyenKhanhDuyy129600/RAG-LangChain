"""Regenerate 5 slim internal PDFs (Receptionist) for the MVP demo.

Drops demo-irrelevant content: deposits, no-show penalties, paper forms,
detailed shift handover. Keeps: check-in flow, book/change/cancel
appointments, counter situations, and the chatbot "pending confirmation"
status (QT-LT-17).

Output: data/private/exports/*.pdf (overwrites the earlier full versions).
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "private" / "exports"

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "C:/Windows/Fonts/arialbd.ttf"))

TITLE = ParagraphStyle("t", fontName="Arial-Bold", fontSize=14, spaceAfter=4)
META = ParagraphStyle("m", fontName="Arial", fontSize=9, textColor="#555555",
                      spaceAfter=10)
H = ParagraphStyle("h", fontName="Arial-Bold", fontSize=11, spaceBefore=10,
                   spaceAfter=4)
BODY = ParagraphStyle("b", fontName="Arial", fontSize=10, leading=14,
                      spaceAfter=4)
BULLET = ParagraphStyle("bl", fontName="Arial", fontSize=10, leading=14)


def para(text: str, style: ParagraphStyle = BODY) -> Paragraph:
    return Paragraph(text, style)


def bullets(items: list[str]) -> ListFlowable:
    return ListFlowable(
        [ListItem(Paragraph(t, BULLET), leftIndent=12) for t in items],
        bulletType="bullet",
    )


def build(filename: str, doc_title: str, meta: str, flow) -> None:
    path = OUT_DIR / filename
    doc = SimpleDocTemplate(
        str(path), pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
    )
    doc.build([para(doc_title, TITLE), para(meta, META), *flow])
    print(f"wrote {path.name}")


META_LINE = (
    "Nha Khoa Đông Nam — Tài liệu nội bộ, chỉ dùng cho bộ phận Lễ tân "
    "| Phiên bản 1.0 | Hiệu lực 01/11/2026"
)
FOOTER_NOTE = "Tài liệu nội bộ, không phát hành ra ngoài."

COMMON_FACTS = [
    "Hai cơ sở: Cơ sở 1 — 411 Nguyễn Kiệm, Phường Đức Nhuận, TP.HCM; "
    "Cơ sở 2 — 614 Lê Hồng Phong, Phường Vườn Lài, TP.HCM.",
    "Giờ làm việc: Thứ Hai – Thứ Bảy, 08:00 – 18:00.",
    "Kênh liên hệ: hotline 0972.411.411, tổng đài 1900.7141, Zalo, chatbot website.",
    "Đội ngũ bác sĩ: BS Nguyễn Phú Nhân (Implant, phục hình sứ, Veneer, tiểu phẫu); "
    "BS Trần Thị Xuân Dự (nha khoa tổng quát và phòng ngừa).",
]


def doc16() -> None:
    build(
        "quy_trinh_tiep_don_checkin.pdf",
        "QUY TRÌNH TIẾP ĐÓN VÀ CHECK-IN TẠI QUẦY",
        META_LINE,
        [
            para("<b>1. Mục đích.</b> Tiếp đón khách tại quầy, xác nhận thông tin "
                 "và vào phòng chờ trong vòng 5 phút. Áp dụng cho khách có lịch, "
                 "khách walk-in và khách tái khám, tại cả hai cơ sở.", H),
            bullets(COMMON_FACTS),
            para("<b>2. Khách đã có lịch hẹn.</b>", H),
            bullets([
                "Chào khách, hỏi họ tên và số điện thoại đã dùng khi đặt lịch.",
                "Đối chiếu danh sách lịch trong ngày trên hệ thống, kiểm tra đúng cơ sở.",
                "Nếu lịch đang ở trạng thái <b>chờ xác nhận</b> mà khách đã đến "
                "trực tiếp: xác nhận luôn tại quầy, chuyển sang <b>đã xác nhận</b>.",
                "Xác nhận lại dịch vụ và bác sĩ phụ trách (nếu khách yêu cầu cụ thể).",
                "Khách mới: phát phiếu thông tin. Khách cũ: mở sẵn hồ sơ cho bác sĩ.",
                "Thông báo thời gian chờ dự kiến, mời vào phòng chờ, báo điều dưỡng.",
            ]),
            para("<b>3. Khách walk-in (chưa có lịch).</b>", H),
            bullets([
                "Hỏi nhu cầu và tình trạng hiện tại (đau cấp, sưng, chảy máu?).",
                "Có dấu hiệu gấp: áp dụng mục 4, không xếp hàng chờ thường.",
                "Không gấp: kiểm tra lịch trống trong ngày tại cơ sở đang đến; "
                "còn chỗ thì tạo lịch và check-in như khách có lịch.",
                "Nếu cơ sở kín: đề xuất cơ sở còn lại hoặc ngày gần nhất còn trống, "
                "ghi số điện thoại để gọi lại khi có lịch trống.",
            ]),
            para("<b>4. Thứ tự ưu tiên khi quầy đông.</b>", H),
            bullets([
                "Khách có dấu hiệu cấp cứu nha khoa (đau dữ dội, sưng mặt, "
                "chảy máu không cầm, chấn thương răng).",
                "Khách có lịch đến đúng giờ.",
                "Khách có lịch đến trễ trong 15 phút.",
                "Khách walk-in theo thứ tự đến.",
            ]),
            para("<b>5. Lưu ý.</b>", H),
            bullets([
                "Không đọc to thông tin cá nhân, bệnh lý hay chi phí của khách "
                "khi đang có khách khác chờ.",
                "Mọi thay đổi giờ hẹn, bác sĩ, cơ sở phải cập nhật ngay trên hệ thống.",
            ]),
            para(FOOTER_NOTE, META),
        ],
    )


def doc17() -> None:
    build(
        "quy_trinh_dat_doi_huy_lich.pdf",
        "QUY TRÌNH ĐẶT, ĐỔI VÀ HỦY LỊCH HẸN",
        META_LINE,
        [
            para("<b>1. Kênh đặt lịch.</b> 5 kênh: tại quầy, hotline 0972.411.411, "
                 "tổng đài 1900.7141, Zalo, chatbot trên website. Mọi lịch từ mọi "
                 "kênh ghi vào cùng một hệ thống, kèm cơ sở khách chọn.", H),
            para("<b>2. Đặt lịch mới.</b>", H),
            bullets([
                "Xin đủ 4 thông tin: họ tên, số điện thoại, nhu cầu/dịch vụ, cơ sở.",
                "Kiểm tra lịch trống thực tế trên hệ thống — không hứa giờ theo cảm tính.",
                "Lịch qua điện thoại/Zalo/tại quầy: nhập trạng thái <b>đã xác nhận</b>, "
                "đọc lại ngày giờ cơ sở dịch vụ cho khách kiểm tra.",
                "Lịch do chatbot ghi: trạng thái <b>chờ xác nhận</b> — chatbot không "
                "tự xác nhận với khách.",
            ]),
            para("<b>3. Xử lý lịch chờ xác nhận (từ chatbot).</b>", H),
            bullets([
                "Kiểm tra danh sách chờ xác nhận đầu mỗi ca và mỗi 2 giờ trong ca.",
                "Gọi lại khách trong 30 phút (trong giờ làm việc); lịch ngoài giờ "
                "làm việc gọi trước 9h sáng ngày làm việc kế tiếp.",
                "Gọi tối đa 3 lần/ngày, cách nhau ít nhất 1 giờ; không được thì "
                "chuyển trạng thái <b>chưa liên lạc được</b>.",
                "Khi liên lạc được: xác nhận lại thông tin, chuyển <b>đã xác nhận</b>.",
                "Chờ xác nhận quá 24 giờ không liên lạc được: hủy khỏi danh sách chờ, "
                "giữ số điện thoại để gọi lại khi có lịch trống.",
            ]),
            para("<b>4. Đổi lịch.</b>", H),
            bullets([
                "Khách được đổi lịch miễn phí nếu báo trước ít nhất 4 giờ so với giờ hẹn.",
                "Hủy khung giờ cũ trên hệ thống trước, rồi mới đặt khung giờ mới.",
                "Gửi lại tin nhắn xác nhận với giờ mới — không dùng lại tin cũ.",
            ]),
            para("<b>5. Hủy lịch.</b>", H),
            bullets([
                "Ghi lý do hủy (nếu khách chia sẻ) vào ghi chú của lịch.",
                "Hủy trên hệ thống ngay trong cuộc gọi để giải phóng khung giờ.",
                "Khách hủy sát giờ hoặc không đến: xử lý theo tài liệu quy định "
                "hủy/no-show.",
            ]),
            para(FOOTER_NOTE, META),
        ],
    )


def doc18() -> None:
    build(
        "xu_ly_tinh_huong_tai_quay.pdf",
        "HƯỚNG DẪN XỬ LÝ TÌNH HUỐNG TẠI QUẦY LỄ TÂN",
        META_LINE,
        [
            para("<b>1. Khách đến trễ quá 15 phút.</b>", H),
            bullets([
                "Giữ thái độ bình thường, không nhắc lỗi trước mặt khách khác.",
                "Còn đủ thời gian: giữ nguyên lịch, báo khách vào chờ.",
                "Không đủ: đề xuất khung trống tiếp theo trong ngày (kể cả cơ sở "
                "còn lại) hoặc đổi ngày — để khách chọn.",
                "Ghi chú \"đến trễ\" vào lịch trên hệ thống.",
            ]),
            para("<b>2. Khách có dấu hiệu cần xử lý gấp.</b>", H),
            bullets([
                "Dấu hiệu: đau dữ dội không chịu được, sưng mặt/nướu lan rộng, "
                "chảy máu sau nhổ răng không cầm, gãy răng do chấn thương, "
                "sốt kèm sưng vùng hàm mặt.",
                "Đưa vào khu vực chờ riêng, báo ngay bác sĩ trực và điều dưỡng.",
                "Hoàn tất thủ tục giấy tờ sau khi bác sĩ tiếp nhận.",
            ]),
            para("<b>3. Khách khiếu nại về giá hoặc thời gian chờ.</b>", H),
            bullets([
                "Lắng nghe hết, không cắt lời, không tranh luận tại quầy.",
                "Về giá: mở bảng giá đang áp dụng đối chiếu cùng khách; nếu giá "
                "tư vấn qua điện thoại/chatbot khác giá tại phòng khám thì ghi "
                "nhận và báo quản lý — không tự ý giảm giá.",
                "Về thời gian chờ: thông báo thời gian chờ thực tế và lý do, "
                "đề xuất quay lại sau hoặc đổi lịch.",
                "Khách vẫn không đồng ý: mời trao đổi riêng với quản lý ca trực. "
                "Lễ tân không tự hứa bồi thường.",
            ]),
            para("<b>4. Khách yêu cầu đúng một bác sĩ cụ thể.</b>", H),
            bullets([
                "Ca Implant, phục hình sứ, Veneer, tiểu phẫu → BS Nguyễn Phú Nhân; "
                "ca tổng quát, phòng ngừa → BS Trần Thị Xuân Dự.",
                "Bác sĩ còn lịch: đặt theo yêu cầu. Kín lịch: báo ngày gần nhất "
                "còn trống, giới thiệu bác sĩ còn lại nếu phù hợp chuyên môn.",
                "Không tự ý chuyển khách sang bác sĩ khác khi khách đã chỉ định.",
            ]),
            para("<b>5. Phòng khám kín lịch nhưng khách cần khám trong ngày.</b>", H),
            bullets([
                "Ghi khách vào danh sách chờ trong ngày.",
                "Kiểm tra cơ sở còn lại cùng ngày; có và khách đồng ý thì chốt ở đó.",
                "Có khách hủy/đến trễ quá giờ giữ: gọi danh sách chờ theo thứ tự.",
            ]),
            para(FOOTER_NOTE, META),
        ],
    )


def doc19() -> None:
    # Slim version: drop all deposit content; keep late-cancel + no-show at process level.
    build(
        "quy_dinh_huy_no_show.pdf",
        "QUY ĐỊNH NỘI BỘ: HỦY LỊCH VÀ NO-SHOW",
        META_LINE,
        [
            para("<b>1. Hủy lịch.</b>", H),
            bullets([
                "Hủy trước giờ hẹn từ 4 giờ trở lên: hủy bình thường, không ghi "
                "nhận vi phạm.",
                "Hủy trong vòng dưới 4 giờ trước giờ hẹn: ghi nhận 1 lần "
                "\"hủy sát giờ\" vào hồ sơ khách trên hệ thống.",
                "Khách hủy sát giờ nhưng chủ động đề xuất giờ mới ngay trong "
                "cuộc gọi: xử lý như đổi lịch, không ghi vi phạm.",
            ]),
            para("<b>2. No-show (đặt lịch nhưng không đến, không báo).</b>", H),
            bullets([
                "Quá giờ hẹn 15 phút mà khách chưa đến và không liên lạc được: "
                "đánh dấu lịch là <b>no_show</b> trên hệ thống.",
                "Gửi tin nhắn xin lỗi và mời đặt lại lịch.",
                "Khách no-show lặp lại: lễ tân nhắc nhẹ khi khách đặt lại; "
                "trường hợp đặc biệt phải xin ý kiến quản lý ca trực.",
            ]),
            para("<b>3. Quyền hạn.</b>", H),
            bullets([
                "Lễ tân được tự quyết: đổi lịch, hủy lịch, ghi nhận hủy sát "
                "giờ/no-show, đề xuất khách chuyển cơ sở.",
                "Lễ tân phải xin quản lý ca trực: mọi quyết định ngoại lệ; "
                "ghi chú kèm tên người quyết định vào hồ sơ.",
            ]),
            para(FOOTER_NOTE, META),
        ],
    )


def doc20() -> None:
    build(
        "mau_bieu_mau_tin_nhan.pdf",
        "MẪU TIN NHẮN DÀNH CHO LỄ TÂN",
        META_LINE,
        [
            para("<b>1. Xác nhận lịch hẹn</b> (gửi ngay sau khi đặt thành công):",
                 H),
            para("Nha Khoa Đông Nam xin xác nhận lịch hẹn của anh/chị [HỌ TÊN] "
                 "vào lúc [GIỜ] ngày [NGÀY] tại cơ sở [NGUYỄN KIỆM / LÊ HỒNG PHONG] "
                 "cho dịch vụ [DỊCH VỤ]. Anh/chị vui lòng đến trước 10 phút. "
                 "Cần đổi hoặc hủy lịch, anh/chị trả lời tin nhắn này hoặc gọi "
                 "hotline 0972.411.411. Cảm ơn anh/chị.", BODY),
            para("<b>2. Nhắc lịch trước 1 ngày:</b>", H),
            para("Nha Khoa Đông Nam nhắc lịch hẹn của anh/chị [HỌ TÊN] vào lúc "
                 "[GIỜ] ngày mai [NGÀY] tại cơ sở [NGUYỄN KIỆM / LÊ HỒNG PHONG] "
                 "với dịch vụ [DỊCH VỤ]. Nếu anh/chị cần đổi giờ, vui lòng báo "
                 "lại trước ít nhất 4 giờ. Hẹn gặp anh/chị tại phòng khám.", BODY),
            para("<b>3. Sau khi khách lỡ hẹn (no-show):</b>", H),
            para("Nha Khoa Đông Nam rất tiếc vì hôm nay chưa gặp được anh/chị "
                 "[HỌ TÊN] theo lịch hẹn lúc [GIỜ] ngày [NGÀY]. Khi nào thuận "
                 "tiện, anh/chị nhắn lại hoặc gọi hotline 0972.411.411 để phòng "
                 "khám xếp lịch mới cho mình nhé. Cảm ơn anh/chị.", BODY),
            para("<b>4. Thông báo đổi giờ do phòng khám:</b>", H),
            para("Nha Khoa Đông Nam xin lỗi anh/chị [HỌ TÊN] vì phải điều chỉnh "
                 "lịch hẹn ngày [NGÀY] tại cơ sở [NGUYỄN KIỆM / LÊ HỒNG PHONG]. "
                 "Phòng khám đề xuất giờ mới là [GIỜ MỚI] cùng ngày, hoặc anh/chị "
                 "có thể chọn ngày khác. Anh/chị trả lời tin nhắn này để phòng "
                 "khám chốt lại lịch.", BODY),
            para(FOOTER_NOTE, META),
        ],
    )


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc16()
    doc17()
    doc18()
    doc19()
    doc20()
    # Remove duplicates: numbered-prefix copies and the legacy coc_huy_no_show file.
    for stale in OUT_DIR.glob("*.pdf"):
        name = stale.stem
        if name[:2].isdigit() or name == "quy_dinh_coc_huy_no_show":
            stale.unlink()
            print(f"removed {stale.name}")
