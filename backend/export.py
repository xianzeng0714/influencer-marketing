"""Excel export helper — generates a temp .xlsx from job results."""

import logging
import tempfile
from collections import defaultdict
from typing import Dict, List

import sys
from pathlib import Path

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src.export.excel_writer import export_to_excel
from src.models import Influencer, Platform

log = logging.getLogger(__name__)


def generate_excel(job: dict) -> str:
    """Write job results to a temporary .xlsx file and return its path.

    Prefers the *results_by_platform* dict (preserves per-platform sheets).
    Falls back to regrouping the flat *results* list.
    """
    by_platform: Dict[Platform, List[Influencer]] = job.get("results_by_platform") or {}

    if not by_platform:
        by_platform = defaultdict(list)
        for inf in job.get("results", []):
            by_platform[inf.platform].append(inf)

    # delete=False so the file outlives this function — FastAPI's FileResponse
    # streams it then the OS reclaims it on process exit.  For a long-running
    # production deployment, swap this for a proper temp-dir cleanup task.
    tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
    tmp.close()

    export_to_excel(dict(by_platform), tmp.name)
    log.info("Exported %d influencers to %s", sum(len(v) for v in by_platform.values()), tmp.name)
    return tmp.name
