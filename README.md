# Influencer Discovery Tool

Discover social-media influencers across YouTube, TikTok, Instagram, Twitter, and LinkedIn.
The tool scrapes public channel data, enriches profiles with follower counts, average view
counts, and contact emails, then exports everything to a formatted Excel spreadsheet — or
browse results live in the web dashboard.

<!-- Replace with an actual screenshot once the UI is running:
![Dashboard screenshot](docs/screenshot.png)
-->

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start with Docker](#quick-start-with-docker)
- [Local Development](#local-development)
- [Environment Variables](#environment-variables)
- [API Endpoints](#api-endpoints)
- [Adding a New Platform](#adding-a-new-platform)
- [Folder Structure](#folder-structure)

---

## Prerequisites

### Docker (recommended)

- [Docker](https://docs.docker.com/get-docker/) with Compose v2

### Local development

- **Python 3.9+** and `pip`
- **Node.js 18+** and `npm`

---

## Quick Start with Docker

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd influencer-marketing

# 2. Create your environment file
cp .env.example .env        # edit if needed

# 3. Start everything
make up                      # or: docker compose up -d --build
```

Open **http://localhost:3000** in your browser.

| Command      | What it does                              |
| ------------ | ----------------------------------------- |
| `make up`    | Build images and start both services      |
| `make down`  | Stop and remove containers                |
| `make logs`  | Stream logs from both services            |
| `make build` | Rebuild images without starting           |
| `make clean` | Stop containers, remove volumes and images |

---

## Local Development

### Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt      # also installs src/ dependencies
uvicorn main:app --reload            # http://localhost:8000
```

Verify:

```bash
curl http://localhost:8000/api/platforms
```

### Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

The Vite dev server proxies `/api/*` requests to `http://localhost:8000`
(configured in `vite.config.js`), so start the backend first.

### CLI (original)

The original CLI still works independently:

```bash
pip install -r requirements.txt
python -m src discover -p youtube -n 10
```

### Tests

```bash
python -m pytest tests/ -v
```

---

## Environment Variables

Defined in `.env` (copied from `.env.example`):

| Variable          | Default                                        | Description                                             |
| ----------------- | ---------------------------------------------- | ------------------------------------------------------- |
| `HOST`            | `0.0.0.0`                                      | Backend listen address                                  |
| `PORT`            | `8000`                                         | Backend listen port                                     |
| `CORS_ORIGINS`    | `http://localhost:3000,http://localhost:5173`   | Comma-separated origins allowed by CORS                 |
| `MAX_WORKERS`     | `3`                                            | Max concurrent research jobs (ThreadPoolExecutor size)   |
| `YOUTUBE_API_KEY` | *(unused — reserved for future)*               | YouTube Data API key for higher-quality enrichment       |

---

## API Endpoints

Base URL: `http://localhost:8000`

### `GET /api/platforms`

Returns the list of supported platforms.

```json
[
  { "value": "youtube",   "label": "Youtube" },
  { "value": "tiktok",    "label": "Tiktok" },
  { "value": "instagram", "label": "Instagram" },
  { "value": "twitter",   "label": "Twitter" },
  { "value": "linkedin",  "label": "Linkedin" }
]
```

### `POST /api/search`

Start a background discovery + enrichment job.

**Request body:**

```json
{
  "platforms": ["youtube", "tiktok"],
  "keywords": [],
  "max_results": 50,
  "min_followers": 10000,
  "min_avg_views": 5000,
  "email_required": true
}
```

All fields are optional. Empty `platforms` searches all; empty `keywords` uses
built-in AI marketing terms.

**Response:** `{ "job_id": "a1b2c3d4e5f6", "status": "started" }`

### `GET /api/status/{job_id}`

Poll a running job's progress.

```json
{
  "status": "running",
  "progress": "Enriching Youtube... 8/15",
  "result_count": 0
}
```

`status` is one of: `running`, `completed`, `failed`.

### `GET /api/results/{job_id}`

Fetch completed results as a JSON array. Returns `409` if the job is still
running.

```json
[
  {
    "name": "3Blue1Brown",
    "platform": "youtube",
    "account_name": "@3blue1brown",
    "account_link": "https://www.youtube.com/@3blue1brown",
    "follower_count": 8119999,
    "follower_count_display": "8.1M",
    "avg_views_last_10": 924067,
    "avg_views_display": "924.1K",
    "email": "",
    "bio_snippet": "...",
    "enrichment_status": "enriched"
  }
]
```

### `GET /api/export/{job_id}`

Download results as a formatted `.xlsx` file. Returns `409` if still running.

---

## Adding a New Platform

To add support for a new social platform (e.g., Threads):

### 1. Register the platform

In `src/models.py`, add a value to the `Platform` enum:

```python
class Platform(str, Enum):
    ...
    THREADS = "threads"
```

### 2. Add URL patterns

In `src/config.py`, add patterns so URLs are detected during discovery:

```python
PLATFORM_URL_PATTERNS = {
    ...
    "threads": ["threads.net/@"],
}
```

### 3. Add search queries

In `src/discovery/queries.py`, add a query builder:

```python
def _threads_queries(keywords=None):
    return [f'site:threads.net/@ {kw}' for kw in (keywords or DEFAULT_KEYWORDS)]
```

Wire it into `build_queries()`.

### 4. Create the enricher

Create `src/enrichment/threads.py`:

```python
from src.enrichment.base import BaseEnricher
from src.models import Influencer

class ThreadsEnricher(BaseEnricher):
    def enrich(self, influencer: Influencer) -> Influencer:
        # Fetch the profile page, extract followers/email/bio
        ...
        influencer.enrichment_status = "enriched"
        return influencer
```

### 5. Register the enricher

In `backend/researcher.py` (and `src/cli.py` for the CLI), add:

```python
from src.enrichment.threads import ThreadsEnricher

ENRICHERS = {
    ...
    Platform.THREADS: ThreadsEnricher,
}
```

### 6. Add a badge color (optional)

In `frontend/src/components/ResultsTable.jsx`, extend the `platformColor` map:

```js
threads: "bg-zinc-100 text-zinc-700",
```

No frontend or backend restart logic needs to change — the platform will
automatically appear in `GET /api/platforms` and in the sidebar checkboxes.

---

## Folder Structure

```
influencer-marketing/
│
├── src/                          # Core library (used by CLI + backend)
│   ├── models.py                 #   Influencer & Platform data models
│   ├── config.py                 #   Keywords, URL patterns, delays
│   ├── cli.py                    #   Click CLI (python -m src discover)
│   ├── discovery/
│   │   ├── searcher.py           #   DuckDuckGo + listicle scraping
│   │   └── queries.py            #   Platform-specific search queries
│   ├── enrichment/
│   │   ├── base.py               #   BaseEnricher abstract class
│   │   ├── youtube.py            #   Subscriber counts, avg views, emails
│   │   ├── tiktok.py             #   Follower counts from universal data
│   │   ├── instagram.py          #   Meta-tag extraction (login-walled)
│   │   ├── twitter.py            #   Stub (login-walled)
│   │   └── linkedin.py           #   Stub (login-walled)
│   ├── extraction/
│   │   ├── email_extractor.py    #   Regex email extraction + validation
│   │   └── follower_parser.py    #   "1.5M" ↔ 1500000 conversion
│   ├── export/
│   │   └── excel_writer.py       #   .xlsx export with formatting
│   └── utils/
│       ├── http_client.py        #   requests session with retries + UA rotation
│       └── logging_config.py     #   Rich logging setup
│
├── backend/                      # FastAPI API server
│   ├── main.py                   #   App, routes, CORS, job executor
│   ├── researcher.py             #   Background research pipeline
│   ├── models.py                 #   Pydantic request/response schemas
│   ├── export.py                 #   Temp .xlsx generation for download
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/                     # React SPA (Vite + Tailwind CSS)
│   ├── src/
│   │   ├── App.jsx               #   Main layout, search flow state
│   │   ├── api.js                #   API client functions
│   │   ├── index.css             #   Tailwind v4 import + accent theme
│   │   └── components/
│   │       ├── Sidebar.jsx       #   Filter panel + progress + run button
│   │       ├── FilterPanel.jsx   #   Platform checkboxes, inputs, toggle
│   │       ├── ResultsTable.jsx  #   Sortable, filterable, paginated table
│   │       ├── ProgressBar.jsx   #   Animated progress with status parsing
│   │       ├── ExportButton.jsx  #   .xlsx download trigger
│   │       └── EmptyState.jsx    #   Pre-search instructions
│   ├── vite.config.js            #   Dev proxy to backend
│   ├── Dockerfile                #   Multi-stage: Node build → nginx serve
│   └── nginx.conf                #   /api proxy + SPA fallback
│
├── tests/
│   ├── test_email_extractor.py
│   ├── test_excel_writer.py
│   └── test_follower_parser.py
│
├── docker-compose.yml            # Backend :8000 + Frontend :3000
├── Makefile                      # make up / down / logs / build / clean
├── .env.example                  # Environment variable template
└── requirements.txt              # CLI-only Python dependencies
```
