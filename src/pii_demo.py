from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
analyzer = AnalyzerEngine()
class CCCDRecognizer(PatternRecognizer):
    PATTERNS = [
        Pattern(name="cccd", regex=r"\b\d{12}\b", score=0.6)
    ]
    CONTEXT = ["cccd", "căn cước", "công dân"]


    def __init__(self):
        super().__init__(
            supported_entities=["VN_CCCD"],
            patterns=self.PATTERNS,
            context=self.CONTEXT,
            supported_language="en", # Tạm để en vì mình chỉ dùng regex
        )

analyzer.registry.add_recognizer(CCCDRecognizer())

text = "CCCD 012345678901, mã đơn 098765432109"
results = analyzer.analyze(text)
for r in results:
    print(f"{text[r.start:r.end]} → {r.entity_type} (score={r.score})")