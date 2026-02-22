"""FastAPI backend for the Influencer Discovery Tool.

Provides five endpoints:
    POST /api/search          — start a background discovery job
    GET  /api/status/{job_id} — poll job progress
    GET  /api/results/{job_id} — fetch completed results as JSON
    GET  /api/export/{job_id}  — download results as .xlsx
    GET  /api/platforms        — list available social platforms
"""

import logging
import os
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

# Ensure project root is on sys.path before any src.* imports
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from models import (
    InfluencerResult,
    JobCreatedResponse,
    PlatformInfo,
    SearchRequest,
    StatusResponse,
)
from researcher import VALID_PLATFORMS, run_research
from export import generate_excel
from src.models import Platform

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Influencer Discovery API",
    version="1.0.0",
    description="Discover, enrich, and export social-media influencers.",
)

# CORS origins — read from CORS_ORIGINS env var (comma-separated) or fall back
# to the standard local-dev origins.
_DEFAULT_ORIGINS = ["http://localhost:3000", "http://localhost:5173"]
_cors_raw = os.getenv("CORS_ORIGINS", "")
_cors_origins = [o.strip() for o in _cors_raw.split(",") if o.strip()] if _cors_raw else _DEFAULT_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory job store ───────────────────────────────────────────────────────

jobs: Dict[str, dict] = {}
# Limit concurrent research jobs — each job performs many HTTP requests.
_MAX_WORKERS = int(os.getenv("MAX_WORKERS", "3"))
_executor = ThreadPoolExecutor(max_workers=_MAX_WORKERS)

# ── Routes ────────────────────────────────────────────────────────────────────


@app.get("/api/platforms", response_model=List[PlatformInfo])
async def list_platforms():
    """Return the platforms available for search."""
    log.info("GET /api/platforms")
    return [
        PlatformInfo(value=p.value, label=p.value.capitalize())
        for p in Platform
    ]


@app.post("/api/search", response_model=JobCreatedResponse)
async def start_search(req: SearchRequest):
    """Kick off a discovery + enrichment job and return a job ID."""
    # Validate platform names
    for p in req.platforms:
        if p not in VALID_PLATFORMS:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown platform '{p}'. Valid: {sorted(VALID_PLATFORMS)}",
            )

    job_id = uuid.uuid4().hex[:12]
    jobs[job_id] = {
        "status": "running",
        "progress": "Starting...",
        "result_count": 0,
        "results": [],
        "results_by_platform": {},
    }

    log.info(
        "POST /api/search — job=%s platforms=%s max=%d filters(followers>=%s views>=%s email=%s)",
        job_id,
        req.platforms or "all",
        req.max_results,
        req.min_followers,
        req.min_avg_views,
        req.email_required,
    )

    _executor.submit(
        run_research,
        job_id=job_id,
        jobs=jobs,
        platforms=req.platforms,
        keywords=req.keywords,
        max_results=req.max_results,
        min_followers=req.min_followers,
        min_avg_views=req.min_avg_views,
        email_required=req.email_required,
    )

    return JobCreatedResponse(job_id=job_id, status="started")


@app.get("/api/status/{job_id}", response_model=StatusResponse)
async def job_status(job_id: str):
    """Poll progress of a running job."""
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    log.debug("GET /api/status/%s — %s", job_id, job["status"])
    return StatusResponse(
        status=job["status"],
        progress=job["progress"],
        result_count=job.get("result_count", 0),
    )


@app.get("/api/results/{job_id}", response_model=List[InfluencerResult])
async def job_results(job_id: str):
    """Return the full filtered results as a JSON array."""
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] == "running":
        raise HTTPException(status_code=409, detail="Job still running")
    if job["status"] == "failed":
        raise HTTPException(status_code=500, detail=f"Job failed: {job['progress']}")

    log.info("GET /api/results/%s — returning %d records", job_id, len(job["results"]))
    return [
        InfluencerResult(
            name=inf.name,
            platform=inf.platform.value,
            account_name=inf.account_name,
            account_link=inf.account_link,
            follower_count=inf.follower_count,
            follower_count_display=inf.display_followers,
            avg_views_last_10=inf.avg_views_last_10,
            avg_views_display=inf.avg_views_display,
            email=inf.email,
            bio_snippet=inf.bio_snippet,
            enrichment_status=inf.enrichment_status,
        )
        for inf in job["results"]
    ]


@app.get("/api/export/{job_id}")
async def export_job(job_id: str):
    """Download the results as a formatted .xlsx file."""
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] == "running":
        raise HTTPException(status_code=409, detail="Job still running")
    if job["status"] == "failed":
        raise HTTPException(status_code=500, detail=f"Job failed: {job['progress']}")

    log.info("GET /api/export/%s — generating Excel", job_id)
    path = generate_excel(job)
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=f"influencers_{job_id}.xlsx",
    )
