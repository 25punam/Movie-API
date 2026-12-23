import math
from django.db import connection
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Genre, IngestionCheckpoint, Movie, Status
from .serializers import (
    GenreSerializer,
    IngestionCheckpointSerializer,
    MovieSerializer,
    StatusSerializer,
)
from .tasks import fetch_movies_task

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 100

SORT_OPTIONS = {
    "popularity": ("-popularity", "-vote_average"),
    "rating": ("-vote_average", "-vote_count", "-popularity"),
    "release_date": ("-release_date", "-popularity"),
    "oldest": ("release_date", "-popularity"),
    "title": ("title", "-popularity"),
}


class HealthCheckAPIView(APIView):
    """Lightweight health check used by Docker Compose and uptime monitors."""

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            db_ok = True
        except Exception:
            db_ok = False

        payload = {"status": "ok" if db_ok else "error", "database": "ok" if db_ok else "error"}
        return Response(
            payload,
            status=status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class GenreListAPIView(APIView):
    """Return all known movie genres sorted alphabetically."""

    def get(self, request):
        genres = Genre.objects.all().order_by("name")
        return Response({"genres": GenreSerializer(genres, many=True).data})


class MovieDetailAPIView(APIView):
    """Return full details for a single movie by TMDB movie_id."""

    def get(self, request, movie_id: int):
        movie = get_object_or_404(Movie.objects.prefetch_related("genres"), movie_id=movie_id)
        serializer = MovieSerializer(movie, context={"request": request})
        return Response(serializer.data)


class FetchAllMoviesAPIView(APIView):
    """Trigger the background TMDB ingestion task via Celery."""

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        start_year = data.get("start_year")
        end_year = data.get("end_year")
        resume = data.get("resume", True)

        if start_year is not None:
            try:
                start_year = int(start_year)
            except (TypeError, ValueError):
                return Response(
                    {"detail": "start_year must be an integer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if end_year is not None:
            try:
                end_year = int(end_year)
            except (TypeError, ValueError):
                return Response(
                    {"detail": "end_year must be an integer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if start_year is not None and end_year is not None and start_year > end_year:
            return Response(
                {"detail": "start_year cannot be greater than end_year."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        task = fetch_movies_task.delay(
            start_year=start_year,
            end_year=end_year,
            resume=bool(resume),
        )
        return Response(
            {"message": "Movie fetch task started", "task_id": task.id},
            status=status.HTTP_202_ACCEPTED,
        )


class IngestionStatusAPIView(APIView):
    """Return recent ingestion task statuses and per-year checkpoints."""

    def get(self, request, task_id: str | None = None):
        if task_id:
            status_obj = get_object_or_404(Status, task_id=task_id)
            return Response(StatusSerializer(status_obj).data)

        recent_statuses = Status.objects.all()[:10]
        checkpoints = IngestionCheckpoint.objects.all()
        return Response(
            {
                "total_movies_in_db": Movie.objects.count(),
                "tasks": StatusSerializer(recent_statuses, many=True).data,
                "checkpoints": IngestionCheckpointSerializer(checkpoints, many=True).data,
            }
        )


class MovieSearchAPIView(APIView):
    """Search, filter, sort, and paginate movies."""

    def get(self, request):
        queryset = Movie.objects.all().prefetch_related("genres")

        q = (request.GET.get("q") or "").strip()
        language = (request.GET.get("language") or "").strip()
        genre = (request.GET.get("genre") or "").strip()
        min_rating_raw = request.GET.get("min_rating")
        release_year_raw = request.GET.get("release_year")
        sort_key = (request.GET.get("sort") or "popularity").strip().lower()
        page_raw = request.GET.get("page", 1)
        limit_raw = request.GET.get("limit")

        if q:
            queryset = queryset.filter(Q(title__icontains=q) | Q(overview__icontains=q))

        if language:
            queryset = queryset.filter(original_language__iexact=language)

        if release_year_raw:
            try:
                year = int(release_year_raw)
                queryset = queryset.filter(release_date__year=year)
            except (ValueError, TypeError):
                pass

        if genre:
            tokens = [token.strip() for token in genre.split(",") if token.strip()]
            genre_ids: list[int] = []
            name_tokens: list[str] = []

            for token in tokens:
                if token.isdigit():
                    genre_ids.append(int(token))
                else:
                    name_tokens.append(token)

            if name_tokens:
                name_query = Q()
                for name in name_tokens:
                    name_query |= Q(name__iexact=name)
                matched_ids = Genre.objects.filter(name_query).values_list("genre_id", flat=True)
                genre_ids.extend(matched_ids)

            if genre_ids:
                # Filter via distinct M2M join without duplicating rows in paginated output.
                matching_pks = Movie.genres.through.objects.filter(
                    genre__genre_id__in=genre_ids
                ).values("movie_id")
                queryset = queryset.filter(id__in=matching_pks)
            else:
                queryset = queryset.none()

        if min_rating_raw not in (None, ""):
            try:
                min_rating = float(min_rating_raw)
                if 0.0 <= min_rating <= 10.0:
                    queryset = queryset.filter(vote_average__gte=min_rating)
            except (ValueError, TypeError):
                pass

        order_fields = SORT_OPTIONS.get(sort_key, SORT_OPTIONS["popularity"])
        if sort_key not in SORT_OPTIONS:
            sort_key = "popularity"
        queryset = queryset.order_by(*order_fields)

        try:
            page = max(1, int(page_raw))
        except (ValueError, TypeError):
            page = 1

        if limit_raw not in (None, ""):
            try:
                limit = max(1, min(int(limit_raw), MAX_PAGE_SIZE))
            except (ValueError, TypeError):
                limit = DEFAULT_PAGE_SIZE
        else:
            limit = DEFAULT_PAGE_SIZE

        total_count = queryset.count()
        total_pages = max(1, math.ceil(total_count / limit)) if total_count else 1
        offset = (page - 1) * limit
        page_items = list(queryset[offset : offset + limit])

        serializer = MovieSerializer(page_items, many=True, context={"request": request})
        return Response(
            {
                "movies": serializer.data,
                "total_count": total_count,
                "returned_count": len(page_items),
                "page": page,
                "page_size": limit,
                "limit": limit,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_previous": page > 1,
                "sort": sort_key,
            }
        )
