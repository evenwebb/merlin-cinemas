from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import requests

import cinema_scraper as scraper


class TmdbCacheUpdateTests(TestCase):
    def test_unchanged_entry_keeps_original_timestamp(self):
        cache = {
            "film": {
                "title": "Film",
                "overview": "Plot",
                "cached_at": "2026-12-01T00:00:00+00:00",
            }
        }
        changed = scraper.update_tmdb_cache_entry(
            cache, "film", {"title": "Film", "overview": "Plot"}
        )
        self.assertFalse(changed)
        self.assertEqual(cache["film"]["cached_at"], "2026-12-01T00:00:00+00:00")

    def test_new_and_changed_entries_are_stored_with_fresh_timestamp(self):
        cache = {}
        self.assertTrue(scraper.update_tmdb_cache_entry(cache, "film", {"title": "Film"}))
        self.assertIn("cached_at", cache["film"])
        with patch.object(scraper, "_utc_iso_now", return_value="2026-12-27T00:00:00+00:00"):
            self.assertTrue(scraper.update_tmdb_cache_entry(cache, "film", {"title": "Film 2"}))
        self.assertEqual(cache["film"]["title"], "Film 2")
        self.assertEqual(cache["film"]["cached_at"], "2026-12-27T00:00:00+00:00")


class CalendarValidationTests(TestCase):
    def test_source_year_and_sparse_cinema_match_feed(self):
        html = """
        <div class="filmCard" data-film="123-sample">
          <h2>Sample</h2><span class="release_date">Released 1st Jan 2027</span>
        </div>"""
        with patch.object(scraper, "fetch_with_retries", return_value=Mock(text=html)):
            films = [
                (*row, "bodmin")
                for row in scraper.extract_films("https://example.com/", "Bodmin", {})
            ]
        self.assertEqual(len(films), 1)
        self.assertEqual(films[0][0], date(2027, 1, 1))
        with TemporaryDirectory() as directory:
            out = Path(directory)
            feed = out / "merlin-bodmin.ics"
            empty = "BEGIN:VCALENDAR\nEND:VCALENDAR\n"
            (out / "merlin-falmouth.ics").write_text(empty)
            content = (
                "BEGIN:VCALENDAR\n" + scraper.make_ics_event(*films[0][:-1]) + "END:VCALENDAR\n"
            )
            expected = {"bodmin": films}
            enabled = {"bodmin": {}, "falmouth": {}}
            for text, matches in (
                (content, True),
                (empty, False),
                (content.replace("20270101", "20260101"), False),
                (content.replace("END:VEVENT", ""), False),
            ):
                feed.write_text(text)
                self.assertEqual(scraper._calendars_match(out, expected, enabled), matches)
            feed.unlink()
            self.assertFalse(scraper._calendars_match(out, expected, enabled))

    def test_failed_venue_is_not_treated_as_empty(self):
        with (
            patch.object(scraper, "validate_configuration"),
            patch.object(scraper, "load_cache", return_value={}),
            patch.object(scraper, "extract_films", side_effect=requests.ConnectionError("offline")),
            patch.object(scraper, "write_style_css") as publish,
        ):
            with self.assertRaises(requests.ConnectionError):
                scraper.main()
            publish.assert_not_called()
