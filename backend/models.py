"""Pydantic request/response schemas for the API."""

from typing import List, Optional

from pydantic import BaseModel, Field


# ── Requests ──────────────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    platforms: List[str] = Field(
        default_factory=list,
        description="Platforms to search. Empty list means all.",
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Search keywords. Empty list uses defaults.",
    )
    max_results: int = Field(default=50, ge=1, le=200)
    min_followers: Optional[int] = Field(default=None, ge=0)
    min_avg_views: Optional[int] = Field(default=None, ge=0)
    email_required: bool = False


# ── Responses ─────────────────────────────────────────────────────────────────

class JobCreatedResponse(BaseModel):
    job_id: str
    status: str = "started"


class StatusResponse(BaseModel):
    status: str  # running | completed | failed
    progress: str = ""
    result_count: int = 0


class InfluencerResult(BaseModel):
    name: str = ""
    platform: str = ""
    account_name: str = ""
    account_link: str = ""
    follower_count: Optional[int] = None
    follower_count_display: str = ""
    avg_views_last_10: Optional[int] = None
    avg_views_display: str = ""
    email: str = ""
    bio_snippet: str = ""
    enrichment_status: str = "pending"


class PlatformInfo(BaseModel):
    value: str
    label: str
