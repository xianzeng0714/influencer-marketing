import re

from src.enrichment.base import BaseEnricher
from src.extraction.email_extractor import extract_emails
from src.extraction.follower_parser import parse_follower_count, format_follower_count
from src.models import Influencer
from src.utils.http_client import fetch_page
from src.utils.logging_config import get_logger

log = get_logger(__name__)


class InstagramEnricher(BaseEnricher):
    def enrich(self, influencer: Influencer) -> Influencer:
        html = fetch_page(self.session, influencer.account_link)
        if not html:
            influencer.enrichment_status = "skipped"
            return influencer

        # Instagram is heavily login-walled; best effort with meta tags
        influencer = self._parse_meta_tags(influencer, html)

        emails = extract_emails(html)
        if emails:
            influencer.email = emails[0]

        if influencer.follower_count or influencer.email:
            influencer.enrichment_status = "enriched"
        else:
            influencer.enrichment_status = "partial"

        return influencer

    def _parse_meta_tags(self, influencer: Influencer, html: str) -> Influencer:
        # og:title or title
        title_match = re.search(
            r'<meta\s+property="og:title"\s+content="([^"]+)"', html
        )
        if title_match and not influencer.name:
            name = title_match.group(1).split("(@")[0].strip()
            name = name.split(" •")[0].strip()
            influencer.name = name

        # og:description often contains follower count
        desc_match = re.search(
            r'<meta\s+property="og:description"\s+content="([^"]+)"', html
        )
        if desc_match:
            desc = desc_match.group(1)
            if not influencer.bio_snippet:
                influencer.bio_snippet = desc[:300]

            # Parse "1.2M Followers"
            follower_match = re.search(
                r"([\d,.]+[KkMmBb]?)\s*[Ff]ollowers?", desc
            )
            if follower_match:
                count = parse_follower_count(follower_match.group(1))
                if count:
                    influencer.follower_count = count
                    influencer.follower_count_display = format_follower_count(count)

        return influencer
