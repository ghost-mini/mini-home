"""Tests for the date line under the header on the home screen.

The date comes from the data's "made" field, never from the computer's
clock. If "made" is missing or unreadable, the line is left out entirely.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run

# Full weekday and month, day without a leading zero, four-digit year.
DATE_LINE = re.compile(r"[A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2}, \d{4}")


class TestDateFromMade(unittest.TestCase):
    def test_date_comes_from_made(self):
        # calm.json's made is 2026-12-24T09:10:00-08:00, a Thursday.
        _, page, _ = run(example("calm"))
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match, "no 'Weekday, Month D, YYYY' line on the page")
        self.assertEqual(match.group(0), "Thursday, December 24, 2026")

    def test_date_follows_made_when_it_changes(self):
        # A different made must give a different date, whatever day the
        # computer's own clock happens to be on.
        data = example("calm")
        data["made"] = "2027-01-01T08:00:00-08:00"   # a Friday
        _, page, _ = run(data)
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(0), "Friday, January 1, 2027")

    def test_missing_made_leaves_the_date_out(self):
        data = example("calm")
        del data["made"]
        _, page, _ = run(data)
        self.assertIsNone(DATE_LINE.search(page.text),
                          "a date appeared with no made field")

    def test_unreadable_made_leaves_the_date_out(self):
        for made in (None, "garbage", "", 42):
            data = example("calm")
            data["made"] = made
            _, page, _ = run(data)
            self.assertIsNone(DATE_LINE.search(page.text),
                              "a date appeared for made=%r" % made)

    def test_date_line_sits_before_the_status_section(self):
        _, page, _ = run(example("calm"))
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match)
        self.assertLess(match.start(), page.text.index("Status"))


if __name__ == "__main__":
    unittest.main()
