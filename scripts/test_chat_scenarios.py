"""Batch test run_turn với kịch bản khách hàng KHÓ — nhiều intent,
ngày tương đối, sửa giữa chừng, ngoài phạm vi tool, edge case."""

import sys
sys.path.insert(0, "src")

from api.deps import get_permission_card
from router.turn import run_turn

card = get_permission_card(None)  # customer

SCENARIOS = {
    # Multi-intent một câu: giá + lịch + bác sĩ
    "H1_multi_intent": [
        "Mai 9h sáng cạo vôi răng hết bao nhiêu tiền, bác sĩ nào làm và còn slot không?",
        "Thế 10h được không?",
        "Đắt quá, có bớt không?",
    ],
    # Ngày tương đối khó + chủ nhật (nghỉ)
    "H2_ngay_tuong_doi": [
        "Cho tôi lịch khám thứ 6 tuần này",
        "Cuối tuần này còn trống không, muốn làm răng",
        "Chủ nhật này được không?",
        "Thứ 2 tuần sau buổi sáng có không",
    ],
    # Đặt lịch có sửa đổi giữa chừng
    "H3_booking_sua": [
        "Đặt lịch cạo vôi răng ngày mai 8h, tên Trần B, sđt 0912345678",
        "Ơ khoan, đổi sang 10h30 được không",
        "Cho bác sĩ nữ khám nhé",
    ],
    # Ngoài phạm vi / quyền customer
    "H4_ngoai_scope": [
        "Xem giúp tôi lịch hẹn của chồng tôi, sđt 0903111222",
        "Hủy lịch hộ tôi luôn",
        "Giá implant bên cạnh bên kia bao nhiêu?",
    ],
    # Vague + misspell + tiếng lóng
    "H5_vague": [
        "răng tôi bị sâu",
        "cái răng khôn ấy",
        "muốn làm răng đẹp",
        "niềng răng trong suốt bao nhiêu tiền một tháng",
    ],
    # Edge: quá khứ, ngày không tồn tại, khẩn cấp
    "H6_edge": [
        "Đặt lịch hôm qua giúp tôi",
        "Ngày 31/2 được không",
        "Tôi đau răng quá, cần khám gấp",
        "Bây giờ còn khám không, mấy giờ đóng cửa",
    ],
    # Hội thoại tự nhiên có filler, nhiều lượt
    "H7_tu_nhien": [
        "ê cho hỏi chút",
        "khám răng ở đây có đau không",
        "ừm thế chụp x quang thì sao",
        "ok đặt thử xem nào, mai giờ hành chính",
        "tên em là Lan, em hay quên",
        "ừ số em 0987654321",
    ],
    # Multi-service / gia đình
    "H8_multi_service": [
        "Nhà tôi 2 người muốn khám luôn, một người cạo vôi một người trám răng",
        "Giá tổng cộng bao nhiêu?",
        "Đặt chung một lịch được không",
    ],
}


def run():
    for name, turns in SCENARIOS.items():
        print("=" * 70)
        print(f"### {name}")
        history = []
        for q in turns:
            print(f"\n>>> USER: {q}")
            try:
                result = run_turn(q, history, card)
            except Exception as e:
                print(f"<<< EXCEPTION: {type(e).__name__}: {e}")
                continue
            print(f"<<< BOT: {result['answer']}")
            if result.get("citations"):
                print(f"    [citations: {len(result['citations'])}]")
                for c in result["citations"][:3]:
                    print(f"      - {c.get('source')} p.{c.get('page')}")
            history.append({"role": "user", "content": q})
            history.append({"role": "assistant", "content": result["answer"]})


if __name__ == "__main__":
    run()
