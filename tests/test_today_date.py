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


def date_of(moment):
    return "%s, %s %d, %d" % (moment.strftime("%A"), moment.strftime("%B"),
                              moment.day, moment.year)


class TestTodayDate(unittest.TestCase):
    def test_today_comes_from_the_clock_not_the_data(self):
        # The data's "made" is a fixed 2026 date; the page's date must follow
        # the moment the script runs, whatever day that is. The clock is read
        # on both sides of the run so a midnight flip can't fail a correct page.
        before = date_of(datetime.now())
        _, page, _ = run(example("calm"))
        after = date_of(datetime.now())
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match, "no 'Weekday, Month D, YYYY' line on the page")
        self.assertIn(match.group(0), (before, after))

    def test_date_line_sits_before_the_status_section(self):
        _, page, _ = run(example("calm"))
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match)
        self.assertLess(match.start(), page.text.index("Status"))


if __name__ == "__main__":
    unittest.main()
