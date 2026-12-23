from django.conf import settings
from django.core.management.base import BaseCommand
from movies.ingestion import TMDBClient, sync_genres


class Command(BaseCommand):
    help = "Seed TMDB movie genres using the TMDB API when configured, or the built-in genre map."

    def handle(self, *args, **options):
        client = None
        if settings.TMDB_READ_ACCESS_TOKEN or settings.TMDB_API_KEY:
            try:
                client = TMDBClient()
            except ValueError:
                client = None
        try:
            genres = sync_genres(client=client)
        finally:
            if client is not None:
                client.close()
        self.stdout.write(self.style.SUCCESS(f"Synced {len(genres)} genres."))
