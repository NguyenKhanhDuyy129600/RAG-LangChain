if __name__ == "__main__":

    from ingestion.pii.pii_analyzer import analyze_pii, create_analyzer


    texts = [
        "Họ tên khách hàng: Nguyễn Văn An",
        "Bác sĩ Nguyễn Văn An khám cho bệnh nhân Trần Thị Bình",
        "Tên dịch vụ: Khám tổng quát",
        "Mã phiếu đặt lịch: BK-001",
    ]
    for text in texts:
        results = analyze_pii(
            text=text,
            analyzer=create_analyzer(),
            entities=["PERSON"],
        )
        for result in results:
            print(
                result.entity_type,
                result.start,
                result.end,
                result.score,
                repr(text[result.start:result.end]),
            )