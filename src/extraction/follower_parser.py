import re
from typing import Optional

_MULTIPLIERS = {
    "k": 1_000,
    "m": 1_000_000,
    "b": 1_000_000_000,
}

# Matches patterns like "1.2M", "500K", "1,234,567", "12.5k followers"
_FOLLOWER_RE = re.compile(
    r"([\d,]+\.?\d*)\s*([KkMmBb])?\s*(?:subscribers?|followers?|fans?)?",
    re.IGNORECASE,
)


def parse_follower_count(text: str) -> Optional[int]:
    if not text:
        return None

    # Clean up
    text = text.strip()

    # Try direct integer
    clean = text.replace(",", "").strip()
    try:
        val = int(clean)
        if val > 0:
            return val
    except ValueError:
        pass

    # Try with multiplier
    match = _FOLLOWER_RE.search(text)
    if match:
        number_str = match.group(1).replace(",", "")
        suffix = match.group(2)

        try:
            number = float(number_str)
        except ValueError:
            return None

        if suffix:
            multiplier = _MULTIPLIERS.get(suffix.lower(), 1)
            return int(number * multiplier)

        if number > 0:
            return int(number)

    return None


def format_follower_count(count: Optional[int]) -> str:
    if count is None:
        return ""
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    if count >= 1_000:
        return f"{count / 1_000:.1f}K"
    return str(count)
