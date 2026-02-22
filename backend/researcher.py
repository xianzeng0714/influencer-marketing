"""Research pipeline — wraps src/ discovery + enrichment for background execution."""

import logging
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

# Ensure the project root is importable so `src.*` works.
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.config import DEFAULT_KEYWORDS, ENRICH_DELAY_MIN, ENRICH_DELAY_MAX
from src.discovery.searcher import discover
from src.enrichment.youtube import YouTubeEnricher
from src.enrichment.tiktok import TikTokEnricher
from src.enrichment.instagram import InstagramEnricher
from src.enrichment.twitter import TwitterEnricher
from src.enrichment.linkedin import LinkedInEnricher
from src.models import Influencer, Platform
from src.utils.http_client import create_session

log = logging.getLogger(__name__)

ENRICHERS = {
    Platform.YOUTUBE: YouTubeEnricher,
    Platform.TIKTOK: TikTokEnricher,
    Platform.INSTAGRAM: InstagramEnricher,
    Platform.TWITTER: TwitterEnricher,
    Platform.LINKEDIN: LinkedInEnricher,
}

VALID_PLATFORMS = {p.value for p in Platform}


def run_research(
    job_id: str,
    jobs: dict,
    platforms: List[str],
    keywords: List[str],
    max_results: int,
    min_followers: Optional[int],
    min_avg_views: Optional[int],
    email_required: bool,
) -> None:
    """Run the full discover → enrich → filter pipeline.

    Called in a background thread.  Mutates *jobs[job_id]* in place so the
    status endpoint can report live progress.
    """
    job = jobs[job_id]

    try:
        # ── Resolve platforms ────────────────────────────────────────────
        platform_enums = (
            [Platform(p) for p in platforms] if platforms else list(Platform)
        )
        kw = keywords or DEFAULT_KEYWORDS

        # ── Phase 1: Discovery ───────────────────────────────────────────
        job["progress"] = "Discovering influencers..."
        log.info("Job %s: discovery start — platforms=%s", job_id, [p.value for p in platform_enums])

        results: Dict[Platform, List[Influencer]] = discover(
            platforms=platform_enums,
            keywords=kw,
            max_results=max_results,
        )

        total = sum(len(v) for v in results.values())
        job["progress"] = f"Found {total} influencers. Starting enrichment..."
        log.info("Job %s: discovered %d influencers", job_id, total)

        # ── Phase 2: Enrichment ──────────────────────────────────────────
        session = create_session()
        enriched_count = 0

        for platform, influencers in results.items():
            enricher = ENRICHERS[platform](session)
            for i, inf in enumerate(influencers):
                enriched_count += 1
                job["progress"] = (
                    f"Enriching {platform.value.capitalize()}... "
                    f"{enriched_count}/{total}"
                )
                try:
                    influencers[i] = enricher.enrich(inf)
                except Exception as e:
                    log.warning("Job %s: enrich failed for %s: %s", job_id, inf.account_link, e)
                    inf.enrichment_status = "error"

                delay = random.uniform(ENRICH_DELAY_MIN, ENRICH_DELAY_MAX)
                time.sleep(delay)

        # ── Phase 3: Filter ──────────────────────────────────────────────
        job["progress"] = "Applying filters..."
        all_influencers: List[Influencer] = []
        for infs in results.values():
            all_influencers.extend(infs)

        filtered = _apply_filters(all_influencers, min_followers, min_avg_views, email_required)

        # ── Store results ────────────────────────────────────────────────
        job["results_by_platform"] = results
        job["results"] = filtered
        job["result_count"] = len(filtered)
        job["status"] = "completed"
        job["progress"] = f"Completed. {len(filtered)} influencers match filters."
        log.info("Job %s: completed — %d results", job_id, len(filtered))

    except Exception as e:
        log.exception("Job %s: failed", job_id)
        job["status"] = "failed"
        job["progress"] = f"Error: {e}"


def _apply_filters(
    influencers: List[Influencer],
    min_followers: Optional[int],
    min_avg_views: Optional[int],
    email_required: bool,
) -> List[Influencer]:
    """Return influencers that pass all active filters.

    A filter is *inactive* when its value is ``None`` (for ints) or
    ``False`` (for email_required), in which case it lets everything through.
    """
    filtered = influencers

    if min_followers is not None:
        filtered = [
            inf for inf in filtered
            if inf.follower_count is not None and inf.follower_count >= min_followers
        ]

    if min_avg_views is not None:
        filtered = [
            inf for inf in filtered
            if inf.avg_views_last_10 is not None and inf.avg_views_last_10 >= min_avg_views
        ]

    if email_required:
        filtered = [inf for inf in filtered if inf.email]

    return filtered
