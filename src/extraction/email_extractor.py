import re
from typing import List, Set

# Standard email regex
_EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
)

# Obfuscation patterns: "name [at] domain [dot] com"
_OBFUSCATED_RE = re.compile(
    r"([a-zA-Z0-9._%+\-]+)\s*[\[\(]\s*at\s*[\]\)]\s*"
    r"([a-zA-Z0-9.\-]+)\s*[\[\(]\s*dot\s*[\]\)]\s*"
    r"([a-zA-Z]{2,})",
    re.IGNORECASE,
)

# Domains to exclude (not real contact emails)
_EXCLUDED_DOMAINS = {
    "example.com", "example.org", "test.com",
    "email.com", "youremail.com", "domain.com",
    "sentry.io", "w3.org", "schema.org",
    "wixpress.com", "googleapis.com", "gstatic.com",
    "cloudfront.net", "amazonaws.com",
}

_EXCLUDED_PREFIXES = {
    "noreply", "no-reply", "donotreply", "mailer-daemon",
    "postmaster", "webmaster", "hostmaster",
}


def extract_emails(text: str) -> List[str]:
    emails: Set[str] = set()

    # Standard emails
    for match in _EMAIL_RE.finditer(text):
        email = match.group(0).lower().rstrip(".")
        if _is_valid_email(email):
            emails.add(email)

    # Obfuscated emails
    for match in _OBFUSCATED_RE.finditer(text):
        local, domain, tld = match.groups()
        email = f"{local}@{domain}.{tld}".lower()
        if _is_valid_email(email):
            emails.add(email)

    return sorted(emails)


def _is_valid_email(email: str) -> bool:
    local, _, domain = email.partition("@")
    if not domain:
        return False

    # Check excluded domains
    if domain in _EXCLUDED_DOMAINS:
        return False

    # Check excluded prefixes
    for prefix in _EXCLUDED_PREFIXES:
        if local.startswith(prefix):
            return False

    # Filter image/file extensions that look like emails
    if domain.endswith((".png", ".jpg", ".gif", ".svg", ".css", ".js")):
        return False

    # Must have at least one dot in domain
    if "." not in domain:
        return False

    return True
