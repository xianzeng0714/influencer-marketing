import json
import re
from typing import Optional

import requests

from src.enrichment.base import BaseEnricher
from src.extraction.email_extractor import extract_emails
from src.extraction.follower_parser import parse_follower_count, format_follower_count
from src.models import Influencer
from src.utils.http_client import fetch_page
from src.utils.logging_config import get_logger

log = get_logger(__name__)


class YouTubeEnricher(BaseEnricher):
    def enrich(self, influencer: Influencer) -> Influencer:
        url = influencer.account_link
        if "/about" not in url:
            url = url.rstrip("/")

        html = fetch_page(self.session, url)
        if not html:
            influencer.enrichment_status = "skipped"
            return influencer

        # Try to extract ytInitialData JSON (works when full JS is served)
        data = self._extract_initial_data(html)
        if data:
            influencer = self._parse_initial_data(influencer, data)

        # Always try HTML fallback for anything not yet found
        influencer = self._parse_html_fallback(influencer, html)

        # Extract emails from page content
        emails = extract_emails(html)
        if emails:
            influencer.email = emails[0]

        # If no email found yet, try the /about page
        if not influencer.email:
            about_url = url.rstrip("/") + "/about"
            about_html = fetch_page(self.session, about_url)
            if about_html:
                about_emails = extract_emails(about_html)
                if about_emails:
                    influencer.email = about_emails[0]

        # Fetch average views from last 10 videos
        avg_views = self._fetch_avg_views(url)
        if avg_views is not None:
            influencer.avg_views_last_10 = avg_views

        if influencer.follower_count or influencer.email:
            influencer.enrichment_status = "enriched"
        else:
            influencer.enrichment_status = "partial"

        return influencer

    def _fetch_avg_views(self, channel_url: str) -> Optional[int]:
        """Fetch the /videos page and compute average views of the last 10 videos."""
        videos_url = channel_url.rstrip("/") + "/videos"
        html = fetch_page(self.session, videos_url)
        if not html:
            return None

        # Extract view counts from escaped JSON: "viewCountText":"12,345 views"
        view_matches = re.findall(
            r'\\x22viewCountText\\x22:\{\\x22simpleText\\x22:\\x22([\d,]+) views?\\x22\}',
            html,
        )
        if not view_matches:
            # Fallback: regular JSON pattern
            view_matches = re.findall(
                r'"viewCountText"\s*:\s*\{\s*"simpleText"\s*:\s*"([\d,]+) views?"',
                html,
            )
        if not view_matches:
            # Fallback: shorter escaped JSON pattern
            view_matches = re.findall(
                r'\\x22([\d,]+) views?\\x22',
                html,
            )

        if not view_matches:
            log.debug(f"No view counts found for {channel_url}")
            return None

        # Take the first 10 (most recent videos)
        recent = view_matches[:10]
        view_counts = []
        for v in recent:
            try:
                view_counts.append(int(v.replace(",", "")))
            except ValueError:
                continue

        if not view_counts:
            return None

        avg = sum(view_counts) // len(view_counts)
        log.debug(f"Avg views for {channel_url}: {avg} (from {len(view_counts)} videos)")
        return avg

    def _extract_initial_data(self, html: str) -> Optional[dict]:
        match = re.search(r"var ytInitialData\s*=\s*(\{.+?\});\s*</script>", html, re.DOTALL)
        if not match:
            match = re.search(r"window\[\"ytInitialData\"\]\s*=\s*(\{.+?\});\s*", html, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        return None

    def _parse_initial_data(self, influencer: Influencer, data: dict) -> Influencer:
        try:
            header = data.get("header", {}).get("c4TabbedHeaderRenderer", {})
            if not header:
                header = data.get("header", {}).get("pageHeaderRenderer", {})

            sub_text = header.get("subscriberCountText", {}).get("simpleText", "")
            if sub_text:
                count = parse_follower_count(sub_text)
                if count:
                    influencer.follower_count = count
                    influencer.follower_count_display = format_follower_count(count)

            title = header.get("title", "")
            if title and not influencer.name:
                influencer.name = title

        except (KeyError, TypeError, AttributeError):
            pass

        try:
            metadata = data.get("metadata", {}).get("channelMetadataRenderer", {})
            desc = metadata.get("description", "")
            if desc and not influencer.bio_snippet:
                influencer.bio_snippet = desc[:300]
            name = metadata.get("title", "")
            if name and not influencer.name:
                influencer.name = name
        except (KeyError, TypeError):
            pass

        return influencer

    def _parse_html_fallback(self, influencer: Influencer, html: str) -> Influencer:
        # --- Subscriber count ---
        if not influencer.follower_count:
            count = self._extract_subscriber_count(html, influencer.account_name)
            if count:
                influencer.follower_count = count
                influencer.follower_count_display = format_follower_count(count)

        # --- Channel name ---
        if not influencer.name or influencer.name == "Home":
            name = self._extract_channel_name(html)
            if name:
                influencer.name = name

        # --- Bio/description ---
        if not influencer.bio_snippet:
            desc_match = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', html)
            if desc_match:
                influencer.bio_snippet = desc_match.group(1)[:300]
            else:
                desc_match = re.search(
                    r'channelMetadataRenderer.*?\\x22description\\x22:\\x22([^\\]*?)\\x22', html
                )
                if desc_match:
                    influencer.bio_snippet = desc_match.group(1)[:300]

        return influencer

    def _extract_subscriber_count(self, html: str, account_name: str) -> Optional[int]:
        # Strategy 1: "ChannelName - 316K subscribers. Go to channel"
        # This is the most reliable pattern in YouTube's escaped JSON
        handle = account_name.lstrip("@")
        go_to_match = re.search(
            r'[- ]([\d,.]+\s*[KkMmBb]?)\s*subscribers?\.\s*Go to channel',
            html,
        )
        if go_to_match:
            count = parse_follower_count(go_to_match.group(1))
            if count:
                return count

        # Strategy 2: escaped JSON "content":"316K subscribers"
        escaped_match = re.search(
            r'\\x22content\\x22:\\x22([\d,.]+\s*[KkMmBb]?)\s*subscribers?\\x22',
            html,
        )
        if escaped_match:
            count = parse_follower_count(escaped_match.group(1))
            if count:
                return count

        # Strategy 3: regular JSON "content":"316K subscribers"
        json_match = re.search(
            r'"content"\s*:\s*"([\d,.]+\s*[KkMmBb]?)\s*subscribers?"',
            html,
        )
        if json_match:
            count = parse_follower_count(json_match.group(1))
            if count:
                return count

        # Strategy 4: Unicode-wrapped "316K subscribers" (with bidi chars)
        unicode_match = re.search(
            r'\u2068([\d,.]+[KkMmBb]?)\s*subscribers?\u2069',
            html,
        )
        if unicode_match:
            count = parse_follower_count(unicode_match.group(1))
            if count:
                return count

        return None

    def _extract_channel_name(self, html: str) -> Optional[str]:
        skip = {"Home", "YouTube", ""}

        # Strategy 1: og:title (most reliable)
        og = re.search(r'<meta\s+property="og:title"\s+content="([^"]+)"', html)
        if og and og.group(1) not in skip:
            return og.group(1)

        # Strategy 2: "ChannelName - NNK subscribers. Go to channel"
        go = re.search(
            r'\\x22([^\\]+?) - [\d,.]+[KkMmBb]? subscribers\. Go to channel\\x22',
            html,
        )
        if go and go.group(1) not in skip:
            return go.group(1)

        # Strategy 3: <title>ChannelName - YouTube</title>
        title = re.search(r'<title>([^<]+)</title>', html)
        if title:
            name = title.group(1)
            if name.endswith(" - YouTube"):
                name = name[:-10]
            if name not in skip:
                return name

        # Strategy 4: channelMetadataRenderer title (skip "Home")
        for m in re.finditer(
            r'\\x22channelMetadataRenderer\\x22.*?\\x22title\\x22:\\x22([^\\]+?)\\x22',
            html,
        ):
            if m.group(1) not in skip:
                return m.group(1)

        return None
