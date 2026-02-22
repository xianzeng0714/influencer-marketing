import random
import re
import time
from typing import Dict, List, Optional, Set
from urllib.parse import urlparse

from duckduckgo_search import DDGS
from duckduckgo_search.exceptions import RatelimitException
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.config import (
    DEFAULT_MAX_RESULTS_PER_PLATFORM,
    EXCLUDED_ACCOUNTS,
    PLATFORM_URL_PATTERNS,
    SEARCH_DELAY_MIN,
    SEARCH_DELAY_MAX,
)
from src.discovery.queries import build_queries
from src.models import Influencer, Platform
from src.utils.http_client import create_session, fetch_page
from src.utils.logging_config import get_logger

log = get_logger(__name__)

RATE_LIMIT_WAIT = 15  # seconds to wait on rate limit

# Listicle URLs known to contain lists of AI YouTube channels
LISTICLE_URLS = [
    "https://blog.feedspot.com/ai_youtube_channels/",
    "https://blog.feedspot.com/artificial_intelligence_youtube_channels/",
    "https://www.scrumball.com/top-ai-youtube-channels/",
    "https://usefulai.com/resource/ai-youtube-channels",
    "https://www.yourdreamai.com/best-ai-youtube-channels",
    "https://softspacesolutions.com/best-ai-youtube-channels/",
]

# Regex to match YouTube channel URLs in listicle HTML
_YT_CHANNEL_RE = re.compile(
    r'https?://(?:www\.)?youtube\.com/(?:@[\w.-]+|c/[\w.-]+|channel/[\w-]+)',
    re.IGNORECASE,
)


def detect_platform(url: str) -> Optional[Platform]:
    url_lower = url.lower()
    for platform_name, patterns in PLATFORM_URL_PATTERNS.items():
        for pattern in patterns:
            if pattern in url_lower:
                return Platform(platform_name)
    return None


def extract_account_name(url: str, platform: Platform) -> str:
    parsed = urlparse(url)
    path = parsed.path.strip("/")

    if platform == Platform.YOUTUBE:
        match = re.search(r"@([\w.-]+)", path)
        if match:
            return f"@{match.group(1)}"
        parts = path.split("/")
        if len(parts) >= 2 and parts[0] in ("c", "channel"):
            return parts[1]

    elif platform == Platform.TIKTOK:
        match = re.search(r"@([\w.-]+)", path)
        if match:
            return f"@{match.group(1)}"

    elif platform == Platform.INSTAGRAM:
        parts = path.split("/")
        if parts and parts[0]:
            return f"@{parts[0]}"

    elif platform in (Platform.TWITTER,):
        parts = path.split("/")
        if parts and parts[0]:
            return f"@{parts[0]}"

    elif platform == Platform.LINKEDIN:
        parts = path.split("/")
        for i, part in enumerate(parts):
            if part == "in" and i + 1 < len(parts):
                return parts[i + 1]
            if part == "company" and i + 1 < len(parts):
                return parts[i + 1]

    return path


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    host = host.replace("www.", "").replace("m.", "")
    # Normalize twitter.com/x.com
    if host == "twitter.com":
        host = "x.com"
    path = parsed.path.rstrip("/").lower()
    return f"{host}{path}"


def _is_excluded(account_name: str, platform: Platform) -> bool:
    clean = account_name.lstrip("@").lower()
    excluded = EXCLUDED_ACCOUNTS.get(platform.value, set())
    return clean in excluded


def _search_with_retry(query: str, max_results: int = 10, max_retries: int = 2) -> list:
    for attempt in range(max_retries + 1):
        try:
            ddgs = DDGS()
            return list(ddgs._text_lite(query, max_results=max_results))
        except RatelimitException:
            if attempt < max_retries:
                wait = RATE_LIMIT_WAIT * (attempt + 1)
                log.warning(f"Rate limited, waiting {wait}s before retry...")
                time.sleep(wait)
            else:
                log.warning(f"Rate limited on '{query}', skipping after {max_retries} retries")
                return []
        except Exception as e:
            log.warning(f"Search failed for '{query}': {e}")
            return []


def search_platform(
    platform: Platform,
    keywords: List[str],
    max_results: int = DEFAULT_MAX_RESULTS_PER_PLATFORM,
) -> List[Influencer]:
    queries = build_queries(keywords, platform)
    seen_urls: Set[str] = set()
    influencers: List[Influencer] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        task = progress.add_task(f"Searching {platform.value}...", total=len(queries))

        for query in queries:
            if len(influencers) >= max_results:
                break

            progress.update(task, description=f"Searching {platform.value}: {query[:50]}...")

            results = _search_with_retry(query, max_results=10)

            for result in results:
                url = result.get("href", "")
                detected = detect_platform(url)
                if detected != platform:
                    continue

                norm = normalize_url(url)
                if norm in seen_urls:
                    continue
                seen_urls.add(norm)

                account_name = extract_account_name(url, platform)
                if _is_excluded(account_name, platform):
                    continue

                title = result.get("title", "")
                snippet = result.get("body", "")
                name = _extract_name_from_title(title, platform)

                influencers.append(Influencer(
                    name=name,
                    platform=platform,
                    account_name=account_name,
                    account_link=url,
                    bio_snippet=snippet[:300],
                ))

                if len(influencers) >= max_results:
                    break

            progress.advance(task)
            delay = random.uniform(SEARCH_DELAY_MIN, SEARCH_DELAY_MAX)
            time.sleep(delay)

    log.info(f"Found {len(influencers)} {platform.value} influencers")
    return influencers


def _extract_name_from_title(title: str, platform: Platform) -> str:
    separators = [" - YouTube", " | TikTok", " • Instagram", " on X:", " | LinkedIn"]
    for sep in separators:
        if sep in title:
            return title.split(sep)[0].strip()
    # Fallback: clean up parens
    name = re.sub(r"\(@[\w.]+\)", "", title).strip()
    name = re.sub(r"\s+", " ", name)
    return name[:100] if name else title[:100]


def _normalize_channel_url(url: str) -> str:
    """Strip trailing /videos, /about, /shorts, etc. from a channel URL."""
    url = url.split("?")[0].rstrip("/")
    for suffix in ("/videos", "/about", "/shorts", "/streams", "/playlists", "/community", "/featured"):
        if url.lower().endswith(suffix):
            url = url[: -len(suffix)]
    return url


def discover_from_listicles(max_channels: int = 50) -> List[Influencer]:
    """Scrape listicle pages for YouTube channel URLs and return Influencer stubs."""
    session = create_session()
    seen_urls: Set[str] = set()
    influencers: List[Influencer] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        task = progress.add_task("Scraping listicles for YouTube channels...", total=len(LISTICLE_URLS))

        for listicle_url in LISTICLE_URLS:
            if len(influencers) >= max_channels:
                break

            progress.update(task, description=f"Scraping: {listicle_url[:60]}...")
            html = fetch_page(session, listicle_url, timeout=20)

            if not html:
                log.warning(f"Could not fetch listicle: {listicle_url}")
                progress.advance(task)
                continue

            # Find all YouTube channel URLs in the page
            for match in _YT_CHANNEL_RE.finditer(html):
                if len(influencers) >= max_channels:
                    break

                raw_url = _normalize_channel_url(match.group(0))

                # Skip truncated channel IDs (valid ones are 24 chars starting with UC)
                channel_match = re.search(r'/channel/(UC[\w-]+)$', raw_url)
                if channel_match and len(channel_match.group(1)) < 24:
                    continue

                norm = normalize_url(raw_url)

                if norm in seen_urls:
                    continue
                seen_urls.add(norm)

                account_name = extract_account_name(raw_url, Platform.YOUTUBE)
                if _is_excluded(account_name, Platform.YOUTUBE):
                    continue

                influencers.append(Influencer(
                    name="",
                    platform=Platform.YOUTUBE,
                    account_name=account_name,
                    account_link=raw_url,
                ))

            progress.advance(task)
            time.sleep(random.uniform(1.0, 2.0))

    log.info(f"Found {len(influencers)} YouTube channels from listicles")
    return influencers


def discover(
    platforms: Optional[List[Platform]] = None,
    keywords: Optional[List[str]] = None,
    max_results: int = DEFAULT_MAX_RESULTS_PER_PLATFORM,
) -> Dict[Platform, List[Influencer]]:
    if platforms is None:
        platforms = list(Platform)
    if keywords is None:
        from src.config import DEFAULT_KEYWORDS
        keywords = DEFAULT_KEYWORDS

    results: Dict[Platform, List[Influencer]] = {}
    for platform in platforms:
        if platform == Platform.YOUTUBE:
            # Try listicle-based discovery first for YouTube
            yt_influencers = discover_from_listicles(max_channels=max_results)
            if len(yt_influencers) < max_results:
                # Supplement with DuckDuckGo search
                remaining = max_results - len(yt_influencers)
                seen = {normalize_url(inf.account_link) for inf in yt_influencers}
                search_results = search_platform(platform, keywords, remaining + 10)
                for inf in search_results:
                    if len(yt_influencers) >= max_results:
                        break
                    norm = normalize_url(inf.account_link)
                    if norm not in seen:
                        seen.add(norm)
                        yt_influencers.append(inf)
            results[platform] = yt_influencers[:max_results]
        else:
            results[platform] = search_platform(platform, keywords, max_results)

    return results
