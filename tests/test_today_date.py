"""Tests for the date line under the header on the home screen.

The date comes from the data's "made" field, never from the computer's
clock. If "made" is missing or unreadable, the line is left out entirely.

The check is scoped to the date's own <p class="meta"> markup, so a
title that merely looks like a date can never set it off.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run

# The date line, and only the date line: its exact markup, with a full
# weekday and month, day without a leading zero, four-digit year.
DATE_LINE = re.compile(r'<p class="meta">([A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2}, \d{4})</p>')


def find_date(page):
    match = DATE_LINE.search(page.html)
    return match.group(1) if match else None


class TestDateFromMade(unittest.TestCase):
    def test_date_comes_from_made(self):
        # calm.json's made is 2026-12-24T09:10:00-08:00, a Thursday.
        _, page, _ = run(example("calm"))
        self.assertEqual(find_date(page), "Thursday, December 24, 2026")

    def test_date_follows_made_when_it_changes(self):
        # A different made must give a different date, whatever day the
        # computer's own clock happens to be on.
        data = example("calm")
        data["made"] = "2027-01-01T08:00:00-08:00"   # a Friday
        _, page, _ = run(data)
        self.assertEqual(find_date(page), "Friday, January 1, 2027")

    def test_date_is_the_made_zone_s_own_day_not_utc(self):
        # Half past midnight on New Year's Day, 14 hours ahead of UTC:
        # in UTC it is still December 31, but the facts were made on
        # January 1, so that is the day the page must show.
        data = example("calm")
        data["made"] = "2027-01-01T00:30:00+14:00"
        _, page, _ = run(data)
        self.assertEqual(find_date(page), "Friday, January 1, 2027")

    def test_missing_made_leaves_the_date_out(self):
        data = example("calm")
        del data["made"]
        _, page, _ = run(data)
        self.assertIsNone(find_date(page), "a date appeared with no made field")

    def test_unreadable_made_leaves_the_date_out(self):
        for made in (None, "garbage", "", 42):
            data = example("calm")
            data["made"] = made
            _, page, _ = run(data)
            self.assertIsNone(find_date(page), "a date appeared for made=%r" % made)

    def test_a_date_like_title_is_not_the_date_line(self):
        # No made, but a waiting title that looks exactly like a date:
        # the date line must still be absent, and the title untouched.
        data = example("busy")
        del data["made"]
        data["waiting"][0]["title"] = "Thursday, December 24, 2026"
        _, page, _ = run(data)
        self.assertIsNone(find_date(page),
                          "a waiting title set off the date line")
        self.assertIn("Thursday, December 24, 2026", page.text)

    def test_date_line_sits_before_the_status_section(self):
        _, page, _ = run(example("calm"))
        self.assertLess(page.html.index('<p class="meta">'),
                        page.positions["status"])


if __name__ == "__main__":
    unittest.main()