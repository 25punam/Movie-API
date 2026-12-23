from django.db import models


class Genre(models.Model):
    genre_id = models.PositiveIntegerField(unique=True, null=False)
    name = models.CharField(max_length=100, db_index=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Movie(models.Model):
    id = models.BigAutoField(primary_key=True)
    movie_id = models.PositiveBigIntegerField(unique=True, null=False, db_index=True)
    title = models.CharField(max_length=255, db_index=True)
    original_title = models.CharField(max_length=255)
    original_language = models.CharField(max_length=10, db_index=True)
    # Note: TextField must not use a PostgreSQL B-tree index (rows > 2704 bytes fail to insert).
    overview = models.TextField(blank=True)
    adult = models.BooleanField(default=False)
    video = models.BooleanField(default=False)
    popularity = models.FloatField(default=0.0, db_index=True)
    vote_average = models.FloatField(default=0.0, db_index=True)
    vote_count = models.PositiveIntegerField(default=0)
    release_date = models.DateField(null=True, blank=True, db_index=True)
    poster_path = models.ImageField(
        upload_to="movies/posters/", max_length=500, null=True, blank=True
    )
    backdrop_path = models.ImageField(
        upload_to="movies/backdrops/", max_length=500, null=True, blank=True
    )
    genres = models.ManyToManyField(Genre, related_name="movies", blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["-popularity", "-vote_average"], name="movie_pop_rating_idx"),
            models.Index(
                fields=["original_language", "-popularity", "-vote_average"],
                name="movie_lang_pop_idx",
            ),
            models.Index(fields=["-vote_average", "-vote_count"], name="movie_rating_votes_idx"),
            models.Index(fields=["-release_date", "-popularity"], name="movie_release_pop_idx"),
        ]

    def __str__(self):
        return self.title


class Status(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "PENDING"),
        ("RUNNING", "RUNNING"),
        ("COMPLETED", "COMPLETED"),
        ("FAILED", "FAILED"),
    ]

    task_id = models.CharField(max_length=255, unique=True)
    total_movies = models.IntegerField(default=0)
    processed_movies = models.PositiveIntegerField(default=0)
    created_movies = models.PositiveIntegerField(default=0)
    updated_movies = models.PositiveIntegerField(default=0)
    skipped_movies = models.PositiveIntegerField(default=0)
    failed_movies = models.PositiveIntegerField(default=0)
    current_year = models.PositiveIntegerField(null=True, blank=True)
    current_page = models.PositiveIntegerField(null=True, blank=True)
    error_message = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name_plural = "Statuses"

    def __str__(self):
        return f"{self.task_id} ({self.status})"


class IngestionCheckpoint(models.Model):
    """Tracks the last successfully persisted TMDB discover page for each release year."""

    CHECKPOINT_CHOICES = [
        ("PENDING", "PENDING"),
        ("RUNNING", "RUNNING"),
        ("COMPLETED", "COMPLETED"),
    ]

    year = models.PositiveIntegerField(unique=True)
    last_completed_page = models.PositiveIntegerField(default=0)
    total_pages = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=CHECKPOINT_CHOICES, default="PENDING")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["year"]

    def __str__(self):
        return f"{self.year}: {self.last_completed_page}/{self.total_pages} ({self.status})"
