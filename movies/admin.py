from django.contrib import admin
from .models import Genre, IngestionCheckpoint, Movie, Status


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("genre_id", "name")
    search_fields = ("name",)
    ordering = ("name",)


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = (
        "movie_id",
        "title",
        "original_language",
        "release_date",
        "vote_average",
        "popularity",
        "adult",
    )
    list_filter = ("original_language", "adult", "genres")
    search_fields = ("title", "original_title", "movie_id")
    filter_horizontal = ("genres",)
    ordering = ("-popularity", "-vote_average")
    list_per_page = 50


@admin.register(Status)
class StatusAdmin(admin.ModelAdmin):
    list_display = (
        "task_id",
        "status",
        "current_year",
        "current_page",
        "processed_movies",
        "created_movies",
        "updated_movies",
        "skipped_movies",
        "failed_movies",
        "updated_at",
    )
    list_filter = ("status",)
    search_fields = ("task_id",)
    readonly_fields = ("started_at", "completed_at", "updated_at")
    ordering = ("-updated_at",)


@admin.register(IngestionCheckpoint)
class IngestionCheckpointAdmin(admin.ModelAdmin):
    list_display = ("year", "status", "last_completed_page", "total_pages", "updated_at")
    list_filter = ("status",)
    ordering = ("year",)
