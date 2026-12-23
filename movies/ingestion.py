"""High-performance, resumable TMDB movie ingestion pipeline."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date
import logging
import threading
import time
from typing import Any

import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from requests.adapters import HTTPAdapter

from .models import Genre, IngestionCheckpoint, Movie, Status

logger = logging.getLogger(__name__)

TMDB_API_BASE = "https://api.themoviedb.org/3"
TMDB_DISCOVER_URL = f"{TMDB_API_BASE}/discover/movie"
TMDB_GENRES_URL = f"{TMDB_API_BASE}/genre/movie/list"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
TMDB_MAX_DISCOVER_PAGE = 500

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

DEFAULT_GENRE_MAP = {
    28: "Action",
    12: "Adventure",
    16: "Animation",
    35: "Comedy",
    80: "Crime",
    99: "Documentary",
    18: "Drama",
    10751: "Family",
    14: "Fantasy",
    36: "History",
    27: "Horror",
    10402: "Music",
    9648: "Mystery",
    10749: "Romance",
    878: "Science Fiction",
    10770: "TV Movie",
    53: "Thriller",
    10752: "War",
    37: "Western",
}

UPDATE_FIELDS = [
    "title",
    "original_title",
    "original_language",
    "overview",
    "adult",
    "video",
    "popularity",
    "vote_average",
    "vote_count",
    "release_date",
    "poster_path",
    "backdrop_path",
]


@dataclass
class IngestionStats:
    processed: int = 0
    created: int = 0
    updated: int = 0
    skipped: int = 0
    failed_pages: int = 0
    pages_fetched: int = 0
    started_monotonic: float = field(default_factory=time.monotonic)

    @property
    def elapsed_seconds(self) -> float:
        return max(0.001, time.monotonic() - self.started_monotonic)

    def to_summary(self) -> str:
        rate = self.processed / self.elapsed_seconds
        return (
            f"processed={self.processed} created={self.created} updated={self.updated} "
            f"skipped={self.skipped} failed_pages={self.failed_pages} "
            f"pages={self.pages_fetched} elapsed={self.elapsed_seconds:.1f}s "
            f"rate={rate:.1f} movies/s"
        )


class RateLimiter:
    """Thread-safe interval rate limiter with global cooldown support for HTTP 429."""

    def __init__(self, requests_per_second: float = 8.0):
        self._min_interval = 1.0 / max(0.5, requests_per_second)
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                if now >= self._next_allowed:
                    self._next_allowed = now + self._min_interval
                    return
                wait = self._next_allowed - now
            time.sleep(wait)

    def backoff(self, delay_seconds: float) -> None:
        delay = max(0.5, min(delay_seconds, 60.0))
        with self._lock:
            target = time.monotonic() + delay
            if target > self._next_allowed:
                self._next_allowed = target


class TMDBClient:
    """Pooled HTTP client for TMDB v3 with retries, exponential backoff, and rate limiting."""

    def __init__(
        self,
        read_access_token: str | None = None,
        api_key: str | None = None,
        rate_limit_rps: float | None = None,
        max_retries: int = 4,
        verify_ssl: bool | None = None,
        connect_timeout: float | None = None,
        read_timeout: float | None = None,
        max_workers: int | None = None,
    ):
        self.read_access_token = (
            settings.TMDB_READ_ACCESS_TOKEN if read_access_token is None else read_access_token
        )
        self.api_key = settings.TMDB_API_KEY if api_key is None else api_key
        if not self.read_access_token and not self.api_key:
            raise ValueError(
                "TMDB credentials are missing. Set TMDB_READ_ACCESS_TOKEN or TMDB_API_KEY."
            )

        self.verify_ssl = settings.TMDB_VERIFY_SSL if verify_ssl is None else verify_ssl
        self.timeout = (
            settings.TMDB_CONNECT_TIMEOUT if connect_timeout is None else connect_timeout,
            settings.TMDB_READ_TIMEOUT if read_timeout is None else read_timeout,
        )
        self.max_retries = max_retries
        rps = settings.TMDB_RATE_LIMIT_RPS if rate_limit_rps is None else rate_limit_rps
        self.rate_limiter = RateLimiter(requests_per_second=rps)

        pool_size = max(4, (settings.TMDB_MAX_WORKERS if max_workers is None else max_workers) * 2)
        self._thread_local = threading.local()
        self._pool_size = pool_size
        self._sessions: list[requests.Session] = []
        self._sessions_lock = threading.Lock()

    def _get_session(self) -> requests.Session:
        session = getattr(self._thread_local, "session", None)
        if session is None:
            session = requests.Session()
            session.headers.update({"Accept": "application/json"})
            if self.read_access_token:
                session.headers["Authorization"] = f"Bearer {self.read_access_token}"
            adapter = HTTPAdapter(pool_connections=self._pool_size, pool_maxsize=self._pool_size)
            session.mount("https://", adapter)
            session.mount("http://", adapter)
            self._thread_local.session = session
            with self._sessions_lock:
                self._sessions.append(session)
        return session

    def close(self) -> None:
        with self._sessions_lock:
            for session in self._sessions:
                session.close()
            self._sessions.clear()

    def _parse_retry_after(self, response: requests.Response, attempt: int) -> float:
        raw = response.headers.get("Retry-After")
        if raw:
            try:
                return float(raw)
            except ValueError:
                pass
        return min(30.0, 1.5 * (2**attempt))

    def get_json(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        query = dict(params or {})
        if not self.read_access_token and self.api_key:
            query["api_key"] = self.api_key

        session = self._get_session()
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            self.rate_limiter.acquire()
            try:
                response = session.get(
                    url,
                    params=query,
                    timeout=self.timeout,
                    verify=self.verify_ssl,
                )
            except requests.RequestException as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                delay = min(20.0, 1.0 * (2**attempt))
                logger.warning(
                    "TMDB request error on %s (attempt %s/%s): %s; retrying in %.1fs",
                    url,
                    attempt + 1,
                    self.max_retries + 1,
                    exc,
                    delay,
                )
                time.sleep(delay)
                continue

            if response.status_code == 200:
                return response.json()

            if response.status_code in RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                delay = self._parse_retry_after(response, attempt)
                if response.status_code == 429:
                    self.rate_limiter.backoff(delay)
                logger.warning(
                    "TMDB HTTP %s on %s (attempt %s/%s); retrying in %.1fs",
                    response.status_code,
                    url,
                    attempt + 1,
                    self.max_retries + 1,
                    delay,
                )
                time.sleep(delay)
                continue

            raise RuntimeError(f"TMDB returned HTTP {response.status_code} for {url}")

        raise RuntimeError(f"TMDB request failed after retries for {url}: {last_error}")

    def fetch_genres(self) -> dict[int, str]:
        data = self.get_json(TMDB_GENRES_URL)
        genres: dict[int, str] = {}
        for item in data.get("genres", []):
            gid = item.get("id")
            name = (item.get("name") or "").strip()
            if gid and name:
                genres[int(gid)] = name
        return genres

    def fetch_discover_page(self, year: int, page: int) -> dict[str, Any]:
        return self.get_json(
            TMDB_DISCOVER_URL,
            params={
                "primary_release_year": year,
                "page": page,
                "sort_by": "popularity.desc",
            },
        )


def sync_genres(client: TMDBClient | None = None) -> dict[int, Genre]:
    """Sync TMDB genre definitions into PostgreSQL and return a genre_id -> Genre map."""
    genre_map = dict(DEFAULT_GENRE_MAP)
    if client is not None:
        try:
            remote = client.fetch_genres()
            if remote:
                genre_map.update(remote)
        except Exception as exc:
            logger.warning("Could not fetch TMDB genres (%s); using built-in genre map.", exc)

    objs = [Genre(genre_id=gid, name=name[:100]) for gid, name in genre_map.items()]
    Genre.objects.bulk_create(
        objs,
        update_conflicts=True,
        unique_fields=["genre_id"],
        update_fields=["name"],
    )
    return {g.genre_id: g for g in Genre.objects.all()}


def _parse_release_date(raw: Any) -> date | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def _build_image_url(path: Any) -> str | None:
    if not path or not isinstance(path, str):
        return None
    cleaned = path.strip()
    if not cleaned:
        return None
    if cleaned.startswith(("http://", "https://")):
        return cleaned[:500]
    if not cleaned.startswith("/"):
        cleaned = f"/{cleaned}"
    return f"{TMDB_IMAGE_BASE}{cleaned}"[:500]


def parse_movie_record(raw: dict[str, Any]) -> tuple[Movie, list[int]] | None:
    """Validate and convert a raw TMDB movie dict into an unsaved Movie + genre ID list."""
    if not isinstance(raw, dict):
        return None

    tmdb_id = raw.get("id")
    title = (raw.get("title") or "").strip()
    if not tmdb_id or not title:
        return None

    try:
        movie_id = int(tmdb_id)
        if movie_id <= 0:
            return None
    except (TypeError, ValueError):
        return None

    original_title = (raw.get("original_title") or title).strip()[:255]
    original_language = (raw.get("original_language") or "en").strip()[:10]
    overview = raw.get("overview") or ""

    try:
        popularity = float(raw.get("popularity") or 0.0)
    except (TypeError, ValueError):
        popularity = 0.0

    try:
        vote_average = float(raw.get("vote_average") or 0.0)
    except (TypeError, ValueError):
        vote_average = 0.0

    try:
        vote_count = max(0, int(raw.get("vote_count") or 0))
    except (TypeError, ValueError):
        vote_count = 0

    genre_ids: list[int] = []
    for gid in raw.get("genre_ids") or []:
        try:
            gid_int = int(gid)
            if gid_int > 0:
                genre_ids.append(gid_int)
        except (TypeError, ValueError):
            continue

    movie = Movie(
        movie_id=movie_id,
        title=title[:255],
        original_title=original_title,
        original_language=original_language,
        overview=overview,
        adult=bool(raw.get("adult", False)),
        video=bool(raw.get("video", False)),
        popularity=popularity,
        vote_average=vote_average,
        vote_count=vote_count,
        release_date=_parse_release_date(raw.get("release_date")),
        poster_path=_build_image_url(raw.get("poster_path")),
        backdrop_path=_build_image_url(raw.get("backdrop_path")),
    )
    return movie, genre_ids


def bulk_upsert_movies(
    raw_records: list[dict[str, Any]],
    genre_cache: dict[int, Genre],
) -> tuple[int, int, int]:
    """Deduplicate, bulk upsert movies, and bulk sync M2M genre links.

    Returns (created_count, updated_count, skipped_count).
    """
    deduped: dict[int, tuple[Movie, list[int]]] = {}
    skipped = 0

    for record in raw_records:
        parsed = parse_movie_record(record)
        if parsed is None:
            skipped += 1
            continue
        movie_obj, genre_ids = parsed
        # Keep the latest entry if TMDB repeats a movie across overlapping pages.
        deduped[movie_obj.movie_id] = (movie_obj, genre_ids)

    if not deduped:
        return 0, 0, skipped

    movie_ids = list(deduped.keys())
    movies_to_write = [pair[0] for pair in deduped.values()]

    # Ensure any previously unseen genre IDs exist before linking M2M rows.
    missing_genre_ids = {
        gid
        for _, gids in deduped.values()
        for gid in gids
        if gid not in genre_cache
    }
    if missing_genre_ids:
        Genre.objects.bulk_create(
            [
                Genre(genre_id=gid, name=DEFAULT_GENRE_MAP.get(gid, f"Genre {gid}"))
                for gid in missing_genre_ids
            ],
            ignore_conflicts=True,
        )
        for genre in Genre.objects.filter(genre_id__in=missing_genre_ids):
            genre_cache[genre.genre_id] = genre

    with transaction.atomic():
        existing_ids = set(
            Movie.objects.filter(movie_id__in=movie_ids).values_list("movie_id", flat=True)
        )
        created_count = len(movie_ids) - len(existing_ids)
        updated_count = len(existing_ids)

        Movie.objects.bulk_create(
            movies_to_write,
            update_conflicts=True,
            unique_fields=["movie_id"],
            update_fields=UPDATE_FIELDS,
            batch_size=500,
        )

        pk_by_movie_id = dict(
            Movie.objects.filter(movie_id__in=movie_ids).values_list("movie_id", "id")
        )
        through_model = Movie.genres.through
        existing_links = set(
            through_model.objects.filter(movie_id__in=pk_by_movie_id.values()).values_list(
                "movie_id", "genre_id"
            )
        )

        new_links = []
        for tmdb_id, (_, gids) in deduped.items():
            movie_pk = pk_by_movie_id.get(tmdb_id)
            if not movie_pk:
                continue
            for gid in set(gids):
                genre_obj = genre_cache.get(gid)
                if genre_obj and (movie_pk, genre_obj.id) not in existing_links:
                    new_links.append(through_model(movie_id=movie_pk, genre_id=genre_obj.id))

        if new_links:
            through_model.objects.bulk_create(new_links, ignore_conflicts=True, batch_size=1000)

    return created_count, updated_count, skipped


def _update_status(status_obj: Status | None, stats: IngestionStats, **extra: Any) -> None:
    if status_obj is None:
        return
    status_obj.processed_movies = stats.processed
    status_obj.created_movies = stats.created
    status_obj.updated_movies = stats.updated
    status_obj.skipped_movies = stats.skipped
    status_obj.failed_movies = stats.failed_pages
    for key, value in extra.items():
        setattr(status_obj, key, value)
    status_obj.save()


def ingest_movies(
    task_id: str | None = None,
    start_year: int | None = None,
    end_year: int | None = None,
    resume: bool = True,
    max_pages_per_year: int | None = None,
    max_workers: int | None = None,
    batch_pages: int | None = None,
    client: TMDBClient | None = None,
) -> IngestionStats:
    """Ingest TMDB discover pages across a year range with concurrency, bulk upsert, and checkpoints."""
    year_start = settings.TMDB_START_YEAR if start_year is None else start_year
    year_end = settings.TMDB_END_YEAR if end_year is None else end_year
    workers = max(1, settings.TMDB_MAX_WORKERS if max_workers is None else max_workers)
    chunk_size = max(1, settings.TMDB_BATCH_PAGES if batch_pages is None else batch_pages)
    page_cap = TMDB_MAX_DISCOVER_PAGE
    if max_pages_per_year is not None:
        page_cap = max(1, min(TMDB_MAX_DISCOVER_PAGE, max_pages_per_year))

    owns_client = client is None
    if owns_client:
        client = TMDBClient(max_workers=workers)

    stats = IngestionStats()
    status_obj = None
    if task_id:
        status_obj, _ = Status.objects.update_or_create(
            task_id=task_id,
            defaults={
                "status": "RUNNING",
                "started_at": timezone.now(),
                "completed_at": None,
                "error_message": "",
            },
        )

    logger.info(
        "Starting TMDB ingestion: years=%s..%s workers=%s batch_pages=%s resume=%s",
        year_start,
        year_end,
        workers,
        chunk_size,
        resume,
    )

    try:
        genre_cache = sync_genres(client)

        for year in range(year_start, year_end + 1):
            checkpoint, _ = IngestionCheckpoint.objects.get_or_create(year=year)
            if resume and checkpoint.status == "COMPLETED" and max_pages_per_year is None:
                logger.info("Skipping completed year %s (checkpoint status=COMPLETED).", year)
                continue

            next_page = (checkpoint.last_completed_page + 1) if resume else 1
            if max_pages_per_year is not None and next_page > page_cap:
                continue

            checkpoint.status = "RUNNING"
            checkpoint.save(update_fields=["status", "updated_at"])

            # Always fetch the starting page first to learn TMDB's actual total_pages.
            try:
                first_data = client.fetch_discover_page(year, next_page)
            except Exception as exc:
                stats.failed_pages += 1
                logger.error("Failed fetching year=%s page=%s: %s", year, next_page, exc)
                _update_status(status_obj, stats, current_year=year, current_page=next_page)
                continue

            stats.pages_fetched += 1
            total_pages = min(int(first_data.get("total_pages") or 1), page_cap)
            first_results = first_data.get("results") or []

            checkpoint.total_pages = total_pages
            checkpoint.save(update_fields=["total_pages", "updated_at"])

            if first_results:
                created, updated, skipped = bulk_upsert_movies(first_results, genre_cache)
                stats.created += created
                stats.updated += updated
                stats.skipped += skipped
                stats.processed += created + updated

            checkpoint.last_completed_page = next_page
            checkpoint.save(update_fields=["last_completed_page", "updated_at"])
            _update_status(
                status_obj,
                stats,
                current_year=year,
                current_page=next_page,
                total_movies=Movie.objects.count(),
            )

            remaining_pages = list(range(next_page + 1, total_pages + 1))

            # Fetch remaining pages in bounded concurrent batches; only main thread writes to DB.
            with ThreadPoolExecutor(max_workers=workers) as executor:
                for batch_start in range(0, len(remaining_pages), chunk_size):
                    page_batch = remaining_pages[batch_start : batch_start + chunk_size]
                    futures = {
                        executor.submit(client.fetch_discover_page, year, page): page
                        for page in page_batch
                    }
                    batch_records: list[dict[str, Any]] = []
                    batch_failed = False

                    for future in as_completed(futures):
                        page_num = futures[future]
                        try:
                            data = future.result()
                            stats.pages_fetched += 1
                            batch_records.extend(data.get("results") or [])
                        except Exception as exc:
                            batch_failed = True
                            stats.failed_pages += 1
                            logger.error("Failed fetching year=%s page=%s: %s", year, page_num, exc)

                    if batch_records:
                        created, updated, skipped = bulk_upsert_movies(batch_records, genre_cache)
                        stats.created += created
                        stats.updated += updated
                        stats.skipped += skipped
                        stats.processed += created + updated

                    # Only advance the checkpoint when every page in the batch succeeded.
                    if not batch_failed:
                        checkpoint.last_completed_page = page_batch[-1]
                        checkpoint.save(update_fields=["last_completed_page", "updated_at"])

                    _update_status(
                        status_obj,
                        stats,
                        current_year=year,
                        current_page=page_batch[-1],
                        total_movies=Movie.objects.count(),
                    )
                    logger.info("Year %s progress (up to page %s/%s): %s", year, page_batch[-1], total_pages, stats.to_summary())

            if checkpoint.last_completed_page >= total_pages and max_pages_per_year is None:
                checkpoint.status = "COMPLETED"
                checkpoint.save(update_fields=["status", "updated_at"])

        _update_status(
            status_obj,
            stats,
            status="COMPLETED",
            total_movies=Movie.objects.count(),
            completed_at=timezone.now(),
        )
        logger.info("TMDB ingestion completed: %s", stats.to_summary())
        return stats
    except Exception as exc:
        logger.exception("TMDB ingestion failed: %s", exc)
        _update_status(
            status_obj,
            stats,
            status="FAILED",
            error_message=str(exc),
            completed_at=timezone.now(),
        )
        raise
    finally:
        if owns_client and client is not None:
            client.close()
