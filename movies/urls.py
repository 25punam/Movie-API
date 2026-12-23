from django.urls import path
from .views import (
    FetchAllMoviesAPIView,
    GenreListAPIView,
    HealthCheckAPIView,
    IngestionStatusAPIView,
    MovieDetailAPIView,
    MovieSearchAPIView,
)

urlpatterns = [
    path("health/", HealthCheckAPIView.as_view(), name="health-check"),
    path("movie/", FetchAllMoviesAPIView.as_view(), name="fetch-movies"),
    path("movies/<int:movie_id>/", MovieDetailAPIView.as_view(), name="movie-detail"),
    path("genres/", GenreListAPIView.as_view(), name="genre-list"),
    path("status/", IngestionStatusAPIView.as_view(), name="ingestion-status"),
    path("status/<str:task_id>/", IngestionStatusAPIView.as_view(), name="ingestion-task-status"),
    path("search/", MovieSearchAPIView.as_view(), name="movie-search"),
]
