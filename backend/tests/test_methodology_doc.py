from scripts.write_methodology import TARGET, render


def test_methodology_document_is_current() -> None:
    message = "Run: python -m scripts.write_methodology"
    assert TARGET.read_text(encoding="utf-8") == render(), message
