from datetime import date
from unittest.mock import MagicMock, patch

import requests
from django.test import TestCase
from rest_framework.test import APIClient

from .ingestion import (
    TMDBClient,
    bulk_upsert_movies,
    ingest_movies,
    parse_movie_record,
    sync_genres,
)
from .models import Genre, IngestionCheckpoint, Movie, Status
from .serializers import MovieSerializer
from .tasks import fetch_movies_task, sync_recent_movies_task


class MovieSearchAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.action = Genre.objects.create(genre_id=28, name="Action")
        self.scifi = Genre.objects.create(genre_id=878, name="Science Fiction")
        self.drama = Genre.objects.create(genre_id=18, name="Drama")

        self.m1 = Movie.objects.create(
            movie_id=27205,
            title="Inception",
            original_title="Inception",
            original_language="en",
            overview="A thief steals corporate secrets through dream-sharing technology.",
            popularity=120.5,
            vote_average=8.4,
            vote_count=35000,
            release_date=date(2010, 7, 16),
            poster_path="https://image.tmdb.org/t/p/w500/inception.jpg",
            backdrop_path="https://image.tmdb.org/t/p/w500/inception-bg.jpg",
        )
        self.m1.genres.add(self.action, self.scifi)

        self.m2 = Movie.objects.create(
            movie_id=157336,
            title="Interstellar",
            original_title="Interstellar",
            original_language="en",
            overview="Explorers travel through a wormhole in space.",
            popularity=140.0,
            vote_average=8.7,
            vote_count=34000,
            release_date=date(2014, 11, 7),
            poster_path="https://image.tmdb.org/t/p/w500/interstellar.jpg",
        )
        self.m2.genres.add(self.scifi, self.drama)

        self.m3 = Movie.objects.create(
            movie_id=496243,
            title="Parasite",
            original_title="Gisaengchung",
            original_language="ko",
            overview="All unemployed, Ki-taek's family takes peculiar interest in the Parks.",
            popularity=90.0,
            vote_average=8.5,
            vote_count=17000,
            release_date=date(2019, 5, 30),
        )
        self.m3.genres.add(self.drama)

    def test_health_endpoint(self):
        resp = self.client.get("/api/health/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok", "database": "ok"})

    def test_genres_endpoint(self):
        resp = self.client.get("/api/genres/")
        self.assertEqual(resp.status_code, 200)
        names = [g["name"] for g in resp.json()["genres"]]
        self.assertEqual(names, ["Action", "Drama", "Science Fiction"])

    def test_movie_detail_endpoint(self):
        resp = self.client.get("/api/movies/27205/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["title"], "Inception")
        self.assertEqual(self.client.get("/api/movies/9999999/").status_code, 404)

    def test_search_default_response_and_ordering(self):
        resp = self.client.get("/api/search/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        for key in (
            "movies",
            "total_count",
            "returned_count",
            "page",
            "page_size",
            "limit",
            "total_pages",
            "has_next",
            "has_previous",
            "sort",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["total_count"], 3)
        self.assertEqual([m["title"] for m in data["movies"]], ["Interstellar", "Inception", "Parasite"])

    def test_search_query_title_and_overview(self):
        resp = self.client.get("/api/search/", {"q": "dream-sharing"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual([m["title"] for m in resp.json()["movies"]], ["Inception"])

    def test_search_filters_combined(self):
        resp = self.client.get(
            "/api/search/",
            {
                "language": "en",
                "genre": "Action,Science Fiction",
                "min_rating": "8.3",
                "release_year": "2010",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual([m["title"] for m in resp.json()["movies"]], ["Inception"])

    def test_genre_filter_by_id_no_duplicates(self):
        resp = self.client.get("/api/search/", {"genre": "28,878"})
        self.assertEqual(resp.status_code, 200)
        titles = [m["title"] for m in resp.json()["movies"]]
        self.assertEqual(len(titles), len(set(titles)))
        self.assertEqual(set(titles), {"Inception", "Interstellar"})

    def test_unknown_genre_returns_empty(self):
        resp = self.client.get("/api/search/", {"genre": "NonExistentGenre"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["total_count"], 0)
        self.assertEqual(resp.json()["movies"], [])

    def test_sort_options(self):
        by_rating = self.client.get("/api/search/", {"sort": "rating"}).json()["movies"]
        self.assertEqual([m["title"] for m in by_rating], ["Interstellar", "Parasite", "Inception"])

        by_oldest = self.client.get("/api/search/", {"sort": "oldest"}).json()["movies"]
        self.assertEqual([m["title"] for m in by_oldest], ["Inception", "Interstellar", "Parasite"])

        by_title = self.client.get("/api/search/", {"sort": "title"}).json()["movies"]
        self.assertEqual([m["title"] for m in by_title], ["Inception", "Interstellar", "Parasite"])

    def test_pagination_and_limit_cap(self):
        p1 = self.client.get("/api/search/", {"page": 1, "limit": 2}).json()
        p2 = self.client.get("/api/search/", {"page": 2, "limit": 2}).json()
        p3 = self.client.get("/api/search/", {"page": 3, "limit": 2}).json()
        self.assertEqual(p1["returned_count"], 2)
        self.assertTrue(p1["has_next"])
        self.assertFalse(p1["has_previous"])
        self.assertEqual(p2["returned_count"], 1)
        self.assertFalse(p2["has_next"])
        self.assertTrue(p2["has_previous"])
        self.assertEqual(p3["returned_count"], 0)

        capped = self.client.get("/api/search/", {"limit": 500}).json()
        self.assertEqual(capped["limit"], 100)

    def test_serializer_normalizes_encoded_urls_and_fallbacks(self):
        movie = Movie.objects.create(
            movie_id=101,
            title="Encoded Poster",
            original_title="Encoded Poster",
            original_language="en",
            poster_path="https%3A//image.tmdb.org/t/p/w500/encoded.jpg",
        )
        data = MovieSerializer(movie).data
        self.assertEqual(data["poster_url"], "https://image.tmdb.org/t/p/w500/encoded.jpg")
        self.assertEqual(data["poster_path"], "https://image.tmdb.org/t/p/w500/encoded.jpg")
        self.assertEqual(data["backdrop_url"], "https://image.tmdb.org/t/p/w500/encoded.jpg")
        self.assertTrue(data["has_poster"])

        missing_data = MovieSerializer(self.m3).data
        self.assertIsNone(missing_data["poster_url"])
        self.assertFalse(missing_data["has_poster"])

    @patch("movies.views.fetch_movies_task.delay")
    def test_trigger_fetch_endpoint(self, mock_delay):
        mock_delay.return_value = MagicMock(id="task-123")
        resp = self.client.post("/api/movie/", {"start_year": 2024, "end_year": 2025}, format="json")
        self.assertEqual(resp.status_code, 202)
        self.assertEqual(resp.json()["task_id"], "task-123")
        mock_delay.assert_called_once_with(start_year=2024, end_year=2025, resume=True)

        bad = self.client.post("/api/movie/", {"start_year": 2025, "end_year": 2020}, format="json")
        self.assertEqual(bad.status_code, 400)

    def test_status_endpoint(self):
        Status.objects.create(task_id="t-1", status="RUNNING", processed_movies=42, total_movies=3)
        resp = self.client.get("/api/status/t-1/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["processed_movies"], 42)
        list_resp = self.client.get("/api/status/")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list_resp.json()["total_movies_in_db"], 3)


class IngestionPipelineTests(TestCase):
    def test_parse_movie_record_validation(self):
        self.assertIsNone(parse_movie_record({"title": "Missing ID"}))
        self.assertIsNone(parse_movie_record({"id": 123, "title": ""}))
        movie, gids = parse_movie_record(
            {
                "id": 550,
                "title": "Fight Club",
                "original_title": "Fight Club",
                "original_language": "en",
                "overview": "Soap.",
                "popularity": 80.2,
                "vote_average": 8.4,
                "vote_count": 29000,
                "release_date": "invalid-date",
                "poster_path": "/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg",
                "genre_ids": [18, 53],
            }
        )
        self.assertEqual(movie.movie_id, 550)
        self.assertIsNone(movie.release_date)
        self.assertEqual(movie.poster_path, "https://image.tmdb.org/t/p/w500/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg")
        self.assertEqual(gids, [18, 53])

    def test_bulk_upsert_deduplicates_and_updates(self):
        genre_cache = sync_genres(client=None)
        batch = [
            {"id": 1, "title": "First Draft", "genre_ids": [28, 12], "popularity": 10},
            {"id": 1, "title": "Updated Draft", "genre_ids": [28, 12], "popularity": 25},
            {"id": 2, "title": "Second Movie", "genre_ids": [18], "popularity": 5},
            {"id": None, "title": "Bad Row"},
        ]
        created, updated, skipped = bulk_upsert_movies(batch, genre_cache)
        self.assertEqual((created, updated, skipped), (2, 0, 1))
        self.assertEqual(Movie.objects.count(), 2)
        m1 = Movie.objects.get(movie_id=1)
        self.assertEqual(m1.title, "Updated Draft")
        self.assertEqual(m1.genres.count(), 2)

        # Re-running updates without duplicating records or M2M links.
        created2, updated2, skipped2 = bulk_upsert_movies(
            [{"id": 1, "title": "Final Draft", "genre_ids": [28, 12, 18], "popularity": 50}],
            genre_cache,
        )
        self.assertEqual((created2, updated2, skipped2), (0, 1, 0))
        self.assertEqual(Movie.objects.count(), 2)
        m1.refresh_from_db()
        self.assertEqual(m1.title, "Final Draft")
        self.assertEqual(m1.genres.count(), 3)

    def test_ingest_movies_tracks_progress_and_resumes(self):
        fake_client = MagicMock()
        fake_client.fetch_genres.return_value = {28: "Action", 18: "Drama"}

        def fake_discover(year, page):
            return {
                "total_pages": 3,
                "results": [
                    {
                        "id": year * 100 + page,
                        "title": f"Movie {year}-{page}",
                        "genre_ids": [28],
                        "release_date": f"{year}-06-01",
                        "popularity": float(page),
                        "vote_average": 7.5,
                    }
                ],
            }

        fake_client.fetch_discover_page.side_effect = fake_discover

        stats = ingest_movies(
            task_id="ingest-test-1",
            start_year=2024,
            end_year=2024,
            resume=True,
            max_workers=2,
            batch_pages=2,
            client=fake_client,
        )
        self.assertEqual(stats.pages_fetched, 3)
        self.assertEqual(stats.created, 3)
        self.assertEqual(Movie.objects.count(), 3)

        status_obj = Status.objects.get(task_id="ingest-test-1")
        self.assertEqual(status_obj.status, "COMPLETED")
        self.assertEqual(status_obj.processed_movies, 3)

        cp = IngestionCheckpoint.objects.get(year=2024)
        self.assertEqual(cp.status, "COMPLETED")
        self.assertEqual(cp.last_completed_page, 3)

        # Resume should skip completed year 2024 completely.
        fake_client.fetch_discover_page.reset_mock()
        stats_resumed = ingest_movies(
            task_id="ingest-test-2",
            start_year=2024,
            end_year=2024,
            resume=True,
            client=fake_client,
        )
        self.assertEqual(stats_resumed.pages_fetched, 0)
        fake_client.fetch_discover_page.assert_not_called()

    @patch("movies.ingestion.time.sleep", return_value=None)
    def test_tmdb_client_retries_429_with_retry_after(self, _mock_sleep):
        resp_429 = MagicMock(spec=requests.Response)
        resp_429.status_code = 429
        resp_429.headers = {"Retry-After": "1"}

        resp_200 = MagicMock(spec=requests.Response)
        resp_200.status_code = 200
        resp_200.json.return_value = {"results": []}

        client = TMDBClient(read_access_token="dummy-token", api_key="", rate_limit_rps=100.0)
        fake_session = MagicMock()
        fake_session.get.side_effect = [resp_429, resp_200]
        with patch.object(client, "_get_session", return_value=fake_session):
            result = client.fetch_discover_page(2024, 1)
        self.assertEqual(result, {"results": []})
        self.assertEqual(fake_session.get.call_count, 2)
        client.close()

    @patch("movies.tasks.ingest_movies")
    def test_celery_tasks_delegate_cleanly(self, mock_ingest):
        mock_ingest.return_value = MagicMock(to_summary=lambda: "ok")
        res1 = fetch_movies_task.run(start_year=2024, end_year=2024, resume=True)
        self.assertIn("Ingestion completed", res1)
        res2 = sync_recent_movies_task.run(years_back=1)
        self.assertIn("Recent sync completed", res2)
