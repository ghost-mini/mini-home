"""Tests for the today's-date line under the header on the home screen."""
import os
import re
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run

# Full weekday and month, day without a leading zero, four-digit year.
DATE_LINE = re.compile(r"[A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2}, \d{4}")


class TestTodayDate(unittest.TestCase):
    def test_today_comes_from_the_clock_not_the_data(self):
        # The data's "made" is a fixed 2026 date; the page's date must follow
        # the moment the script runs, whatever day that is.
        _, page, _ = run(example("calm"))
        today = datetime.now()
        expected = "%s, %s %d, %d" % (today.strftime("%A"), today.strftime("%B"),
                                      today.day, today.year)
        self.assertIn(expected, page.text)

    def test_date_line_sits_before_the_status_section(self):
        _, page, _ = run(example("calm"))
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match)
        self.assertLess(match.start(), page.text.index("Status"))


if __name__ == "__main__":
    unittest.main()
