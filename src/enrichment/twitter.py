from src.enrichment.base import BaseEnricher
from src.models import Influencer
from src.utils.logging_config import get_logger

log = get_logger(__name__)


class TwitterEnricher(BaseEnricher):
    def enrich(self, influencer: Influencer) -> Influencer:
        # X/Twitter is heavily login-walled; no reliable scraping possible
        # We keep the data from search results as-is
        influencer.enrichment_status = "skipped"
        log.debug(f"Skipping Twitter enrichment for {influencer.account_name} (login wall)")
        return influencer
