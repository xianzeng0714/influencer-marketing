import json
import re
from typing import Optional

from src.enrichment.base import BaseEnricher
from src.extraction.email_extractor import extract_emails
from src.extraction.follower_parser import parse_follower_count, format_follower_count
from src.models import Influencer
from src.utils.http_client import fetch_page
from src.utils.logging_config import get_logger

log = get_logger(__name__)


class TikTokEnricher(BaseEnricher):
    def enrich(self, influencer: Influencer) -> Influencer:
        html = fetch_page(self.session, influencer.account_link)
        if not html:
            influencer.enrichment_status = "skipped"
            return influencer

        data = self._extract_universal_data(html)
        if data:
            influencer = self._parse_data(influencer, data)
        else:
            influencer = self._parse_html_fallback(influencer, html)

        emails = extract_emails(html)
        if emails:
            influencer.email = emails[0]

        if influencer.follower_count or influencer.email:
            influencer.enrichment_status = "enriched"
        else:
            influencer.enrichment_status = "partial"

        return influencer

    def _extract_universal_data(self, html: str) -> Optional[dict]:
        match = re.search(
            r'<script\s+id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>\s*(\{.+?\})\s*</script>',
            html,
            re.DOTALL,
        )
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        return None

    def _parse_data(self, influencer: Influencer, data: dict) -> Influencer:
        try:
            default_scope = data.get("__DEFAULT_SCOPE__", {})
            user_detail = default_scope.get("webapp.user-detail", {})
            user_info = user_detail.get("userInfo", {})

            user = user_info.get("user", {})
            stats = user_info.get("stats", {})

            if not influencer.name:
                influencer.name = user.get("nickname", "")

            bio = user.get("signature", "")
            if bio and not influencer.bio_snippet:
                influencer.bio_snippet = bio[:300]

            follower_count = stats.get("followerCount")
            if follower_count:
                influencer.follower_count = int(follower_count)
                influencer.follower_count_display = format_follower_count(int(follower_count))

        except (KeyError, TypeError, ValueError):
            pass

        return influencer

    def _parse_html_fallback(self, influencer: Influencer, html: str) -> Influencer:
        # Meta tag fallback
        title_match = re.search(r'<title>([^<]+)</title>', html)
        if title_match and not influencer.name:
            name = title_match.group(1).split("|")[0].split("(@")[0].strip()
            influencer.name = name

        desc_match = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', html)
        if desc_match and not influencer.bio_snippet:
            influencer.bio_snippet = desc_match.group(1)[:300]

        # Try to find follower count in meta
        follower_match = re.search(r"([\d,.]+[KkMmBb]?)\s*[Ff]ollowers?", html)
        if follower_match:
            count = parse_follower_count(follower_match.group(1))
            if count:
                influencer.follower_count = count
                influencer.follower_count_display = format_follower_count(count)

        return influencer
