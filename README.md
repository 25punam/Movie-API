# CineVault — Movie Search API & Discovery Platform

A full-stack movie discovery platform built with **Django REST Framework**, **PostgreSQL 15**, **Celery + Redis**, **Docker Compose**, and a dark-themed **React.js** frontend. Designed for searching, filtering, sorting, and paginating large TMDB movie catalogs with a concurrent, resumable bulk-ingestion pipeline.

---

## Key Features

- **Multi-parameter Search API (`GET /api/search/`)** — Filter by keyword (`title` and `overview`), original language, genres (by ID or name, comma-separated), minimum rating, and release year.
- **Flexible Sorting & Pagination** — Sort by popularity, rating, newest release, oldest release, or title (`A–Z`) with offset-based pagination (`limit` capped at `100` per request).
- **Modern React Discovery UI** — Dark streaming-style interface featuring a spotlight hero banner, sticky glassmorphism navbar, debounced search, collapsible filter drawer, genre chip filtering, movie details modal, shimmer loading skeletons, empty/error states with retry, and graceful poster fallbacks.
- **Optimized TMDB Ingestion Pipeline** — Controlled-concurrency HTTP fetching (`ThreadPoolExecutor`), thread-safe rate limiting with HTTP `429` `Retry-After` backoff, automatic genre syncing, in-batch deduplication, PostgreSQL bulk upserts (`bulk_create(update_conflicts=True)`), bulk M2M genre linking, and bounded memory usage.
- **Resumable Checkpointing & Progress Tracking** — Stores per-year progress in `IngestionCheckpoint` and task telemetry in `Status` (`processed`, `created`, `updated`, `skipped`, `failed_pages`, timestamps).
- **Background Processing** — Celery Worker executes ingestion tasks asynchronously; Celery Beat schedules a daily incremental sync (`sync_recent_movies_task`) for recent release years.
- **Containerized Backend Stack** — Docker Compose orchestrates Django, PostgreSQL 15, Redis 7, Celery Worker, Celery Beat, and Redis Commander with health checks and persistent volumes.
- **Operational Endpoints** — Built-in health check (`GET /api/health/`), genre catalog (`GET /api/genres/`), movie detail lookup (`GET /api/movies/<movie_id>/`), and ingestion status inspection (`GET /api/status/`).

---

## Screenshots

> Add updated screenshots of the redesigned UI here:
> - Hero spotlight & dark browsing grid (`docs/screenshots/home.png`)
> - Filter panel & active filter chips (`docs/screenshots/filters.png`)
> - Movie details modal (`docs/screenshots/modal.png`)

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend** | Python 3.12, Django 6.0, Django REST Framework 3.16, Gunicorn |
| **Frontend** | React 18, Axios, Modular CSS (custom dark theme) |
| **Database** | PostgreSQL 15 |
| **Broker / Result Backend** | Redis 7 (Memurai can be used locally on Windows) |
| **Task Queue & Scheduler** | Celery 5.6, `django-celery-beat`, `django-celery-results` |
| **Containerization** | Docker, Docker Compose, `uv` package installer |

---

## Architecture Diagram

```mermaid
flowchart LR
    React["React.js Frontend\n(localhost:3000)"] -->|HTTP / REST| Web["Django REST API\n(localhost:8000)"]
    Web --> PG[("PostgreSQL 15\n(localhost:5432)")]
    Web -->|Enqueue tasks| Redis[("Redis 7 Broker\n(localhost:6379)")]
    Beat["Celery Beat\n(Daily 03:00 UTC)"] -->|Schedule| Redis
    Redis --> Worker["Celery Worker\n(Concurrent TMDB fetch)"]
    Worker -->|HTTPS + rate limit| TMDB["TMDB v3 API"]
    Worker -->|Bulk upsert + checkpoints| PG
    UI["Redis Commander\n(localhost:8081)"] --> Redis
```

---

## Project Structure

```text
Movie Search API/
├── movie_api/                      # Django project configuration
│   ├── settings.py                 # Env-driven Django, DB, Celery, TMDB & logging config
│   ├── celery_app.py               # Celery application setup
│   ├── urls.py                     # Root URL routing
│   ├── wsgi.py / asgi.py
│   └── __init__.py                 # Exports celery_app
├── movies/                         # Core movies Django app
│   ├── models.py                   # Genre, Movie (indexed), Status, IngestionCheckpoint
│   ├── serializers.py              # DRF serializers & URL normalization
│   ├── views.py                    # Search, detail, genres, health, status & trigger views
│   ├── urls.py                     # /api/* URL routes
│   ├── ingestion.py                # Pooled TMDB client, rate limiter, bulk upsert & checkpoints
│   ├── tasks.py                    # fetch_movies_task & sync_recent_movies_task
│   ├── admin.py                    # Customized Django admin views
│   ├── tests.py                    # API, serializer, ingestion & Celery unit tests
│   ├── migrations/
│   └── management/commands/
│       └── seed_genres.py          # Management command to seed TMDB genres
├── frontend/                       # React.js application
│   ├── public/index.html
│   └── src/
│       ├── App.js / App.css        # Main app state, debounced search & AbortController
│       ├── index.js / index.css    # Dark theme CSS custom properties
│       ├── utils/movieHelpers.js   # Shared genre map, languages, formatting & URL helpers
│       └── components/             # Navbar, HeroBanner, FilterPanel, MovieGrid, MovieCard,
│                                   # MovieModal, SkeletonGrid, EmptyState, ErrorMessage, Pagination
├── Dockerfile                      # Slim Python 3.12 non-root image with healthcheck
├── docker-compose.yml              # 6-service backend stack
├── .dockerignore
├── .env.example                    # Environment variable template
├── requirements.txt
└── manage.py
```

---

## Prerequisites

- **Docker & Docker Compose** (recommended for running the backend stack)
- **Node.js 18+** and **npm** (for the React frontend)
- **TMDB API credentials** — a TMDB v4 Read Access Token (recommended) or v3 API key
- *(For running without Docker)* **Python 3.12**, **PostgreSQL 15**, and **Redis 7** (or **Memurai** on Windows)

---

## TMDB API Key Configuration

1. Create or log into an account at [themoviedb.org](https://www.themoviedb.org/).
2. Open **Settings → API** and generate credentials.
3. Add **one or both** of the following to your `.env` file:
   - `TMDB_READ_ACCESS_TOKEN` (v4 Bearer token — preferred)
   - `TMDB_API_KEY` (v3 query parameter — supported as fallback if no Bearer token is set)

---

## Environment Variables

Copy `.env.example` to `.env` before starting the project:

```bash
cp .env.example .env
```

| Variable | Default | Description |
| --- | --- | --- |
| `SECRET_KEY` | Dev fallback only when `DEBUG=True` | Django secret key (required when `DEBUG=False`) |
| `DEBUG` | `True` | Enable/disable Django debug mode |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0` (dev) | Comma-separated allowed hosts |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Allowed frontend origins for CORS |
| `CORS_ALLOW_ALL_ORIGINS` | Matches `DEBUG` | Allow all CORS origins (keep `False` in production) |
| `DB_NAME` | `Movies` | PostgreSQL database name |
| `DB_USER` | `postgres` | PostgreSQL username |
| `DB_PASSWORD` | *(required in Compose)* | PostgreSQL password |
| `DB_HOST` | `localhost` | Database host (overridden to `db` in Docker Compose) |
| `DB_PORT` | `5432` | PostgreSQL port |
| `DB_CONN_MAX_AGE` | `60` | Persistent DB connection lifetime in seconds |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Broker URL (overridden to `redis://redis:6379/0` in Compose) |
| `CELERY_RESULT_BACKEND` | Same as broker | Celery result backend URL |
| `TMDB_READ_ACCESS_TOKEN` | `""` | TMDB v4 Bearer token |
| `TMDB_API_KEY` | `""` | TMDB v3 API key fallback |
| `TMDB_VERIFY_SSL` | `True` | Verify TLS certificates when calling TMDB |
| `TMDB_MAX_WORKERS` | `4` | Concurrent worker threads per ingestion batch |
| `TMDB_RATE_LIMIT_RPS` | `8.0` | Maximum TMDB requests per second |
| `TMDB_BATCH_PAGES` | `20` | Pages fetched per concurrent batch before bulk upsert |
| `TMDB_START_YEAR` | `2000` | Default first release year for full ingestion |
| `TMDB_END_YEAR` | `2026` | Default last release year for full ingestion |
| `TMDB_CONNECT_TIMEOUT` | `5` | HTTP connect timeout (seconds) |
| `TMDB_READ_TIMEOUT` | `20` | HTTP read timeout (seconds) |
| `LOG_LEVEL` | `INFO` | Root & `movies` logger level |

> **Frontend env:** Create `frontend/.env` with:
> ```env
> REACT_APP_API_BASE_URL=http://localhost:8000
> ```

---

## Docker Setup (Recommended)

Docker Compose starts all 6 backend services:

| Service | Description | Port |
| --- | --- | --- |
| `web` | Django REST API (dev server override; Dockerfile defaults to Gunicorn) | `8000` |
| `db` | PostgreSQL 15 database with `postgres_db` named volume | `5432` |
| `redis` | Redis 7 broker with AOF persistence (`redis_data` volume) | `6379` |
| `redis-commander` | Web UI for inspecting Redis keys | `8081` |
| `celery_worker` | Executes background TMDB ingestion tasks | — |
| `celery_beat` | Schedules daily incremental sync (`03:00 UTC`) | — |

### 1. Build and start the stack

```bash
docker compose up --build -d
```

### 2. Apply database migrations & seed genres

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_genres
```

### 3. Verify health

- API Health Check: http://localhost:8000/api/health/
- Movie Search API: http://localhost:8000/api/search/
- Django Admin: http://localhost:8000/admin/
- Redis Commander: http://localhost:8081

### 4. Stop the stack

```bash
docker compose down      # Stop containers, keep database & Redis volumes
docker compose down -v   # Stop containers and remove volumes (deletes all data)
```

---

## Running Locally Without Docker

1. Ensure **PostgreSQL 15** (`localhost:5432`) and **Redis** / **Memurai** (`localhost:6379`) are running.
2. Set `DB_HOST=localhost` and `CELERY_BROKER_URL=redis://localhost:6379/0` in `.env`.
3. Create/activate the virtual environment and install dependencies:
   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Apply migrations, seed genres, and start Django:
   ```powershell
   python manage.py migrate
   python manage.py seed_genres
   python manage.py runserver
   ```
5. In separate terminals (with `venv` activated), start Celery:
   ```powershell
   # Worker (use --pool=solo on Windows)
   celery -A movie_api worker -l info --pool=solo

   # Beat scheduler
   celery -A movie_api beat -l info
   ```

---

## React Frontend Setup

The React app runs separately from the Docker backend:

```bash
cd frontend
npm install
npm start
```

Open http://localhost:3000.

To build the production bundle:

```bash
cd frontend
npm run build
```

---

## API Documentation

### 1. Search Movies — `GET /api/search/`

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `q` | string | — | Case-insensitive partial match across `title` and `overview` |
| `language` | string | — | Case-insensitive ISO language code (e.g. `en`, `hi`, `ko`) |
| `genre` | string | — | Comma-separated genre IDs or names (e.g. `28,878` or `Action,Drama`) |
| `min_rating` | float | — | Minimum `vote_average` (`0.0` to `10.0`) |
| `release_year` | integer | — | Filter by release year (e.g. `2010`) |
| `sort` | string | `popularity` | One of: `popularity`, `rating`, `release_date`, `oldest`, `title` |
| `page` | integer | `1` | 1-indexed page number |
| `limit` | integer | `100` | Results per page (clamped to `1`–`100`) |

**Example Requests**

```bash
curl "http://localhost:8000/api/search/?q=inception&release_year=2010"
curl "http://localhost:8000/api/search/?language=en&genre=Action,Science%20Fiction&min_rating=7.5&sort=rating&page=1&limit=20"
```

**Example Response**

```json
{
  "movies": [
    {
      "id": 1,
      "movie_id": 27205,
      "title": "Inception",
      "original_title": "Inception",
      "original_language": "en",
      "overview": "A thief steals corporate secrets through dream-sharing technology.",
      "adult": false,
      "video": false,
      "popularity": 120.5,
      "vote_average": 8.4,
      "vote_count": 35000,
      "release_date": "2010-07-16",
      "poster_path": "https://image.tmdb.org/t/p/w500/inception.jpg",
      "backdrop_path": "https://image.tmdb.org/t/p/w500/inception-bg.jpg",
      "poster_url": "https://image.tmdb.org/t/p/w500/inception.jpg",
      "backdrop_url": "https://image.tmdb.org/t/p/w500/inception-bg.jpg",
      "has_poster": true,
      "genres": [
        { "genre_id": 28, "name": "Action" },
        { "genre_id": 878, "name": "Science Fiction" }
      ]
    }
  ],
  "total_count": 1,
  "returned_count": 1,
  "page": 1,
  "page_size": 20,
  "limit": 20,
  "total_pages": 1,
  "has_next": false,
  "has_previous": false,
  "sort": "rating"
}
```

### 2. Movie Detail — `GET /api/movies/<movie_id>/`

Returns full serialized metadata for a single movie by its TMDB `movie_id` (`404` if not found).

### 3. List Genres — `GET /api/genres/`

Returns all genres sorted alphabetically:

```json
{
  "genres": [
    { "genre_id": 28, "name": "Action" },
    { "genre_id": 12, "name": "Adventure" }
  ]
}
```

### 4. Trigger Background Ingestion — `POST /api/movie/`

Queues `fetch_movies_task` via Celery. Optional JSON body:

```json
{
  "start_year": 2024,
  "end_year": 2026,
  "resume": true
}
```

Returns `202 Accepted` with `{"message": "Movie fetch task started", "task_id": "..."}`.

### 5. Ingestion Status & Checkpoints — `GET /api/status/` and `GET /api/status/<task_id>/`

- `GET /api/status/` returns `total_movies_in_db`, the 10 most recent `tasks`, and all per-year `checkpoints`.
- `GET /api/status/<task_id>/` returns detailed counters (`processed_movies`, `created_movies`, `updated_movies`, `skipped_movies`, `failed_movies`, `current_year`, `current_page`, `error_message`, timestamps) for one task.

### 6. Health Check — `GET /api/health/`

Executes `SELECT 1` against PostgreSQL and returns `200 OK` (`{"status": "ok", "database": "ok"}`) or `503 Service Unavailable`.

---

## Celery Background Processing & Data Ingestion Workflow

Two Celery tasks are registered in `movies/tasks.py`:

- **`fetch_movies_task(start_year=None, end_year=None, resume=True, max_pages_per_year=None)`** — Full backfill across `TMDB_START_YEAR..TMDB_END_YEAR` (resumes from saved `IngestionCheckpoint` rows by default).
- **`sync_recent_movies_task(years_back=1)`** — Scheduled daily at **03:00 UTC** via `CELERY_BEAT_SCHEDULE` to refresh the current and previous release years.

### Trigger manually via Django shell

```bash
docker compose exec web python manage.py shell
```

```python
from movies.tasks import fetch_movies_task
fetch_movies_task.delay()
```

### Monitor logs

```bash
docker compose logs -f celery_worker
docker compose logs -f celery_beat
```

### How the ingestion pipeline works (`movies/ingestion.py`)

1. Syncs TMDB genres from `/3/genre/movie/list` (falls back to built-in standard genre map on failure).
2. For each year, checks `IngestionCheckpoint`: skips already-`COMPLETED` years when `resume=True`.
3. Fetches the starting page first to learn TMDB's actual `total_pages` (capped at TMDB's discover limit of `500`).
4. Fetches remaining pages in bounded batches (`TMDB_BATCH_PAGES`) using `ThreadPoolExecutor(max_workers=TMDB_MAX_WORKERS)` behind a thread-safe `RateLimiter` (`TMDB_RATE_LIMIT_RPS`).
5. Handles HTTP `429` (`Retry-After` global cooldown), `5xx`, and transient network errors with exponential backoff and explicit `(connect, read)` timeouts.
6. Only the main thread writes to PostgreSQL: validates and deduplicates records by `movie_id`, performs bulk upsert via `bulk_create(..., update_conflicts=True)`, and bulk-inserts missing M2M genre links via `ignore_conflicts=True`.
7. Advances `IngestionCheckpoint.last_completed_page` only when every page in a batch succeeds, and updates `Status` telemetry after each batch.

---

## Performance Optimizations

- **Composite Database Indexes** — `Movie` defines indexes matching API sort/filter paths: `(-popularity, -vote_average)`, `(original_language, -popularity, -vote_average)`, `(-vote_average, -vote_count)`, and `(-release_date, -popularity)`.
- **Safe Text Indexing** — Removed the problematic PostgreSQL B-tree index on `Movie.overview` (`TextField`) so long synopses never exceed PostgreSQL's 2704-byte index row limit.
- **No N+1 Queries** — `prefetch_related("genres")` loads genres in one query; genre name filters resolve in a single `Q` query instead of looping; pagination uses `len(page_items)` instead of a redundant second `COUNT(*)`.
- **Bulk Upserts vs. Row-by-Row Writes** — Replaced per-movie `update_or_create()` + `get_or_create()` + `.genres.set()` loops with batched PostgreSQL `ON CONFLICT DO UPDATE` and M2M `bulk_create(ignore_conflicts=True)`.
- **Concurrent Batched Fetching** — Parallelizes TMDB page fetches with pooled keep-alive sessions while respecting configured RPS limits and flushing each batch immediately to bound memory.
- **Frontend Request Efficiency** — Fetches `/api/genres/` once on mount, debounces search input (`350ms`), cancels stale requests with `AbortController`, and lazy-loads poster images.
- **Lean Docker Builds** — `.dockerignore` excludes `venv/`, `node_modules/`, `.git/`, and `frontend/` from the backend build context; dependencies install before source copy for reliable layer caching.

---

## Testing & Verification

Run Django checks, migration drift check, and the automated test suite (`movies/tests.py` covers API endpoints, filter combinations, sorting, pagination, URL normalization, bulk upsert deduplication, checkpoint resume, 429 retry handling, and Celery task delegation):

```bash
python manage.py makemigrations --check --dry-run
python manage.py check
python manage.py test movies
```

Validate Docker Compose configuration:

```bash
docker compose config --quiet
```

Build the React frontend for production:

```bash
cd frontend
npm run build
```

---

## Troubleshooting

- **`could not translate host name "db"`** — You are running Django outside Docker with `DB_HOST=db`. Set `DB_HOST=localhost` in `.env` (Docker Compose overrides it back to `db` inside containers).
- **Empty database locally** — Local PostgreSQL is separate from Docker's `postgres_db` volume. Run `python manage.py migrate`, `python manage.py seed_genres`, and trigger `fetch_movies_task.delay()` if starting fresh locally.
- **Celery worker hangs or errors on Windows** — Pass `--pool=solo` when running Celery on Windows.
- **Frontend shows "Cannot reach the backend API"** — Confirm Django is running on port `8000`, `frontend/.env` has `REACT_APP_API_BASE_URL=http://localhost:8000`, and restart `npm start` after editing `frontend/.env`.
- **TMDB `401` / missing credentials error** — Verify `TMDB_READ_ACCESS_TOKEN` or `TMDB_API_KEY` is set in `.env` and restart the Celery worker.

---

## Security Best Practices

- Never commit `.env` or API credentials (ignored via `.gitignore` and `.dockerignore`).
- Set `DEBUG=False`, a strong random `SECRET_KEY`, explicit `ALLOWED_HOSTS`, and `CORS_ALLOW_ALL_ORIGINS=False` with specific `CORS_ALLOWED_ORIGINS` in production.
- Keep `TMDB_VERIFY_SSL=True` so TLS certificates are verified on TMDB API calls.
- The Docker image runs as the non-root `appuser`.

---

## Future Improvements

- [ ] Redis response caching for hot search queries
- [ ] PostgreSQL full-text search / `pg_trgm` trigram GIN indexing for large-scale fuzzy search
- [ ] Authentication & authorization on `POST /api/movie/` and user watchlists
- [ ] Rate limiting / throttling on public API endpoints
- [ ] CI/CD pipeline (linting, tests, and Docker build checks)
- [ ] Dedicated movie detail route in React and cloud deployment manifests

---

## License

MIT License — feel free to use, modify, and distribute.
