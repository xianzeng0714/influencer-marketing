from typing import Dict, List

DEFAULT_KEYWORDS: List[str] = [
    "AI marketing",
    "artificial intelligence marketing",
    "AI digital marketing",
    "generative AI marketing",
    "AI content creation",
]

PLATFORM_URL_PATTERNS: Dict[str, List[str]] = {
    "youtube": ["youtube.com/@", "youtube.com/channel/", "youtube.com/c/"],
    "tiktok": ["tiktok.com/@"],
    "instagram": ["instagram.com/"],
    "twitter": ["twitter.com/", "x.com/"],
    "linkedin": ["linkedin.com/in/", "linkedin.com/company/"],
}

SEARCH_DELAY_MIN = 2.0
SEARCH_DELAY_MAX = 5.0

ENRICH_DELAY_MIN = 1.0
ENRICH_DELAY_MAX = 3.0

DEFAULT_MAX_RESULTS_PER_PLATFORM = 50

EXCLUDED_ACCOUNTS = {
    "instagram": {"explore", "accounts", "p", "reel", "stories", "about"},
    "twitter": {"search", "explore", "settings", "i", "home", "hashtag"},
    "youtube": {"results", "watch", "playlist", "feed", "gaming"},
    "tiktok": {"discover", "search", "foryou", "tag"},
    "linkedin": {"feed", "jobs", "messaging", "notifications"},
}
