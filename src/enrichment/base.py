from abc import ABC, abstractmethod

import requests

from src.models import Influencer


class BaseEnricher(ABC):
    def __init__(self, session: requests.Session):
        self.session = session

    @abstractmethod
    def enrich(self, influencer: Influencer) -> Influencer:
        """Enrich an influencer with follower count and email.
        Should set enrichment_status to 'enriched' or 'skipped'."""
        ...
