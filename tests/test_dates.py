from datetime import date
from unittest import TestCase
from unittest.mock import patch

import cinema_scraper


class DateParsingTests(TestCase):
    def test_future_and_already_released_films_keep_source_year(self):
        with patch.object(cinema_scraper, "date", wraps=date) as dates:
            dates.today.return_value = date(2026, 12, 16)
            self.assertEqual(cinema_scraper.parse_date("Released 1st Jan 2027"), date(2027, 1, 1))
            self.assertEqual(cinema_scraper.parse_date("Released 3rd Jun"), date(2026, 6, 3))

    def test_showtimes_at_year_boundary(self):
        today = date(2026, 12, 31)
        self.assertEqual(cinema_scraper.parse_uk_date("Tomorrow", today), date(2027, 1, 1))
        self.assertEqual(cinema_scraper.parse_uk_date("Friday 1st Jan", today), date(2027, 1, 1))
        self.assertEqual(cinema_scraper.parse_uk_date("1 January 2028", today), date(2028, 1, 1))

    def test_invalid_explicit_year_does_not_fall_back(self):
        self.assertIsNone(cinema_scraper.parse_uk_date("29 February 2027", date(2028, 1, 1)))
