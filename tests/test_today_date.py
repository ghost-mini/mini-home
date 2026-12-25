"""Tests for the date line under the header: it must come from the facts'
'made' field, never from the computer's clock, and be left out when made
is missing or unreadable."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run

# Full weekday and month, day without a leading zero, four-digit year.
DATE_LINE = re.compile(r"[A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2}, \d{4}")


def head_of(page):
    """The page HTML before the first section: header and date line only, so a
    title that happens to read like a date can't be mistaken for the line."""
    return page.html.split("<section")[0]


class TestDateFromMade(unittest.TestCase):
    def test_date_comes_from_made_not_the_clock(self):
        # calm's made is 2026-12-24T09:10, a Thursday, whatever today is.
        _, page, _ = run(example("calm"))
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match, "no 'Weekday, Month D, YYYY' line on the page")
        self.assertEqual(match.group(0), "Thursday, December 24, 2026")

    def test_date_follows_a_made_on_a_different_day(self):
        data = example("calm")
        data["made"] = "2027-01-01T07:30:00-08:00"   # a Friday
        _, page, _ = run(data)
        self.assertIn("Friday, January 1, 2027", page.text)

    def test_no_date_when_made_is_missing(self):
        data = example("calm")
        del data["made"]
        code, page, err = run(data)
        self.assertEqual(code, 0, err)
        self.assertIsNone(DATE_LINE.search(head_of(page)),
                          "a date appeared with no 'made' in the data")

    def test_no_date_when_made_cannot_be_read(self):
        for made in (None, "", "garbage", 42, [], "2026-13-45T99:99:99"):
            data = example("calm")
            data["made"] = made
            code, page, err = run(data)
            self.assertEqual(code, 0, err)
            self.assertIsNone(DATE_LINE.search(head_of(page)), repr(made))

    def test_a_date_like_waiting_title_is_not_the_date_line(self):
        data = example("calm")
        del data["made"]
        data["waiting"] = [{"title": "Thursday, December 24, 2026", "from": None,
                            "added": None, "link": None}]
        code, page, err = run(data)
        self.assertEqual(code, 0, err)
        self.assertIn("Thursday, December 24, 2026", page.text)
        self.assertIsNone(DATE_LINE.search(head_of(page)),
                          "the title was counted as the date line")

    def test_date_line_sits_before_the_status_section(self):
        _, page, _ = run(example("calm"))
        match = DATE_LINE.search(page.text)
        self.assertIsNotNone(match)
        self.assertLess(match.start(), page.text.index("Status"))


if __name__ == "__main__":
    unittest.main()