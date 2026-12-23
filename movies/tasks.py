import logging
from datetime import datetime, timezone

from celery import shared_task
from .ingestion import ingest_movies

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def fetch_movies_task(
    self,
    start_year: int | None = None,
    end_year: int | None = None,
    resume: bool = True,
    max_pages_per_year: int | None = None,
) -> str:
    """Backfill TMDB movies across configured release years with checkpoint resume support."""
    task_id = getattr(self.request, "id", None) or "manual-fetch-movies"
    logger.info("Executing fetch_movies_task (task_id=%s, resume=%s)", task_id, resume)
    stats = ingest_movies(
        task_id=task_id,
        start_year=start_year,
        end_year=end_year,
        resume=resume,
        max_pages_per_year=max_pages_per_year,
    )
    return f"Ingestion completed: {stats.to_summary()}"


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def sync_recent_movies_task(self, years_back: int = 1) -> str:
    """Scheduled incremental sync refreshing the current year and recent release years."""
    current_year = datetime.now(timezone.utc).year
    start_year = current_year - max(0, years_back)
    task_id = getattr(self.request, "id", None) or f"sync-recent-{current_year}"
    logger.info("Executing sync_recent_movies_task (%s..%s)", start_year, current_year)
    stats = ingest_movies(
        task_id=task_id,
        start_year=start_year,
        end_year=current_year,
        resume=False,
    )
    return f"Recent sync completed ({start_year}-{current_year}): {stats.to_summary()}"
