from urllib.parse import unquote
from rest_framework import serializers
from .models import Genre, IngestionCheckpoint, Movie, Status


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["genre_id", "name"]


class MovieSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    poster_url = serializers.SerializerMethodField()
    backdrop_url = serializers.SerializerMethodField()
    # Expose normalized URLs directly on poster_path/backdrop_path for backward compatibility.
    poster_path = serializers.SerializerMethodField()
    backdrop_path = serializers.SerializerMethodField()
    has_poster = serializers.SerializerMethodField()

    class Meta:
        model = Movie
        fields = "__all__"

    def _filefield_to_url(self, fieldfile) -> str | None:
        if not fieldfile:
            return None

        name = getattr(fieldfile, "name", None)
        if name:
            # Support stored external URLs (including percent-encoded values like https%3A/...).
            decoded = unquote(name).strip()
            if decoded.startswith(("http://", "https://")):
                return decoded
            if decoded.startswith(("http:/", "https:/")):
                scheme, rest = decoded.split(":", 1)
                return f"{scheme}://{rest.lstrip('/')}"

        try:
            request = self.context.get("request")
            url = fieldfile.url
            return request.build_absolute_uri(url) if request else url
        except Exception:
            return None

    def get_has_poster(self, obj) -> bool:
        return bool(self._filefield_to_url(obj.poster_path))

    def get_poster_url(self, obj) -> str | None:
        url = self._filefield_to_url(obj.poster_path)
        if url:
            return url
        return self._filefield_to_url(obj.backdrop_path)

    def get_backdrop_url(self, obj) -> str | None:
        url = self._filefield_to_url(obj.backdrop_path)
        if url:
            return url
        return self._filefield_to_url(obj.poster_path)

    def get_poster_path(self, obj) -> str | None:
        return self.get_poster_url(obj)

    def get_backdrop_path(self, obj) -> str | None:
        return self.get_backdrop_url(obj)


class StatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Status
        fields = [
            "task_id",
            "status",
            "total_movies",
            "processed_movies",
            "created_movies",
            "updated_movies",
            "skipped_movies",
            "failed_movies",
            "current_year",
            "current_page",
            "error_message",
            "started_at",
            "completed_at",
            "updated_at",
        ]


class IngestionCheckpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = IngestionCheckpoint
        fields = ["year", "last_completed_page", "total_pages", "status", "updated_at"]
