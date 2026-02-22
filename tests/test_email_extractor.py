from src.extraction.email_extractor import extract_emails


def test_standard_email():
    text = "Contact me at john@example.org for collabs"
    # example.org is excluded
    assert extract_emails(text) == []


def test_real_email():
    text = "Business inquiries: creator@gmail.com"
    assert extract_emails(text) == ["creator@gmail.com"]


def test_multiple_emails():
    text = "Email me at alice@company.com or bob@agency.net"
    result = extract_emails(text)
    assert "alice@company.com" in result
    assert "bob@agency.net" in result


def test_obfuscated_email():
    text = "contact me at john [at] gmail [dot] com"
    assert extract_emails(text) == ["john@gmail.com"]


def test_obfuscated_with_parens():
    text = "reach out: jane (at) outlook (dot) com"
    assert extract_emails(text) == ["jane@outlook.com"]


def test_no_reply_excluded():
    text = "noreply@company.com and real@company.com"
    result = extract_emails(text)
    assert "noreply@company.com" not in result
    assert "real@company.com" in result


def test_image_extension_excluded():
    text = "background@2x.png and user@website.com"
    result = extract_emails(text)
    assert "background@2x.png" not in result
    assert "user@website.com" in result


def test_empty_string():
    assert extract_emails("") == []


def test_no_emails():
    assert extract_emails("This text has no email addresses") == []


def test_deduplication():
    text = "Email: user@site.com and again user@site.com"
    assert extract_emails(text) == ["user@site.com"]
