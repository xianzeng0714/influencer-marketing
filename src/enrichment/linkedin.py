from src.enrichment.base import BaseEnricher
from src.models import Influencer
from src.utils.logging_config import get_logger

log = get_logger(__name__)


class LinkedInEnricher(BaseEnricher):
    def enrich(self, influencer: Influencer) -> Influencer:
        # LinkedIn blocks all direct scraping; no enrichment possible
        influencer.enrichment_status = "skipped"
        log.debug(f"Skipping LinkedIn enrichment for {influencer.account_name} (no scraping)")
        return influencer
