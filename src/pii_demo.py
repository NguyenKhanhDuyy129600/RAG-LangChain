"""Demo: register a custom Vietnamese CCCD recognizer with Presidio."""

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer

analyzer = AnalyzerEngine()


class CCCDRecognizer(PatternRecognizer):
    """Detect 12-digit Vietnamese citizen ID numbers."""

    PATTERNS = [
        Pattern(name="cccd", regex=r"\b\d{12}\b", score=0.6)
    ]
    CONTEXT = ["cccd", "căn cước", "công dân"]

    def __init__(self):
        super().__init__(
            supported_entities=["VN_CCCD"],
            patterns=self.PATTERNS,
            context=self.CONTEXT,
            # Keep "en" for now; the recognizer relies on regex only.
            supported_language="en",
        )


analyzer.registry.add_recognizer(CCCDRecognizer())

text = "CCCD 012345678901, mã đơn 098765432109"
results = analyzer.analyze(text)
for r in results:
    print(f"{text[r.start:r.end]} → {r.entity_type} (score={r.score})")
