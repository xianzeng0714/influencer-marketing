from src.extraction.follower_parser import parse_follower_count, format_follower_count


def test_plain_number():
    assert parse_follower_count("1234") == 1234


def test_comma_separated():
    assert parse_follower_count("1,234,567") == 1234567


def test_k_suffix():
    assert parse_follower_count("5.2K") == 5200


def test_k_lower():
    assert parse_follower_count("500k") == 500000


def test_m_suffix():
    assert parse_follower_count("1.5M") == 1500000


def test_m_lower():
    assert parse_follower_count("2m") == 2000000


def test_b_suffix():
    assert parse_follower_count("1.1B") == 1100000000


def test_with_subscribers():
    assert parse_follower_count("1.2M subscribers") == 1200000


def test_with_followers():
    assert parse_follower_count("500K followers") == 500000


def test_none_input():
    assert parse_follower_count(None) is None


def test_empty_string():
    assert parse_follower_count("") is None


def test_non_numeric():
    assert parse_follower_count("abc") is None


def test_format_millions():
    assert format_follower_count(1500000) == "1.5M"


def test_format_thousands():
    assert format_follower_count(5200) == "5.2K"


def test_format_small():
    assert format_follower_count(999) == "999"


def test_format_none():
    assert format_follower_count(None) == ""
