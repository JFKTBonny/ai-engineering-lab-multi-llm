from src.redactor import redact


def test_groq_and_google_api_keys_are_redacted():
    groq = "gsk_" + "Ab3d" * 13
    google = "AIza" + "SyD-x_" * 5 + "Q9z7k"
    out = redact(f"GROQ={groq} url=https://x/?k={google}")
    assert groq not in out and google not in out
    assert "[REDACTED_GROQ_KEY]" in out and "[REDACTED_GOOGLE_KEY]" in out
