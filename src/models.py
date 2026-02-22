from pydantic import BaseModel
from typing import Optional
from enum import Enum


class Platform(str, Enum):
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"


class Influencer(BaseModel):
    name: str = ""
    platform: Platform
    account_name: str = ""
    account_link: str = ""
    follower_count: Optional[int] = None
    follower_count_display: str = ""
    email: str = ""
    bio_snippet: str = ""
    avg_views_last_10: Optional[int] = None
    enrichment_status: str = "pending"

    @property
    def avg_views_display(self) -> str:
        if self.avg_views_last_10 is not None:
            if self.avg_views_last_10 >= 1_000_000:
                return f"{self.avg_views_last_10 / 1_000_000:.1f}M"
            if self.avg_views_last_10 >= 1_000:
                return f"{self.avg_views_last_10 / 1_000:.1f}K"
            return str(self.avg_views_last_10)
        return ""

    @property
    def display_followers(self) -> str:
        if self.follower_count_display:
            return self.follower_count_display
        if self.follower_count is not None:
            if self.follower_count >= 1_000_000:
                return f"{self.follower_count / 1_000_000:.1f}M"
            if self.follower_count >= 1_000:
                return f"{self.follower_count / 1_000:.1f}K"
            return str(self.follower_count)
        return ""
