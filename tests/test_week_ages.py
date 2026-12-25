"""Tests for week item ages, counted from the collection time (issue 19).

They run home_page.py on made-up JSON and check the page it prints, the
way BRIEF.md tests it: the ages shown and the last-position rule on the
page, never inner functions.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import run, example


# calm.json has made 2026-12-24T09:10:00-08:00.
MADE = "2026-12-24T09:10:00-08:00"


def with_week(**week):
    """The calm example with a made-up week field."""
    data = example("calm")
    data["week"] = week
    return data


def week_html(page):
    """Just the week section of the page."""
    start = page.html.find('<section id="week"')
    return page.html[start:page.html.find("</section>", start)]


class TestWeekAges(unittest.TestCase):
    def test_item_ages_count_from_made_not_the_clock(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup",
                   "at": "2026-12-24T07:10:00-08:00"},        # 2 hours before made
                  {"agent": "Librarian", "text": "Name the notes",
                   "at": "2026-12-21T09:10:00-08:00"}],       # 3 days before made
            unchecked=[]))
        section = week_html(page)
        scout = section.split("<h3>Scout</h3>", 1)[1].split("<h3>", 1)[0]
        self.assertIn("2 hours ago", scout)
        librarian = section.split("<h3>Librarian</h3>", 1)[1]
        self.assertIn("3 days ago", librarian)

    def test_one_minute_and_just_now_ages_read_like_waiting_notes(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "One", "at": "2026-12-24T09:09:00-08:00"},
                  {"agent": "Scout", "text": "Two", "at": "2026-12-24T09:10:00-08:00"},
                  {"agent": "Scout", "text": "Three", "at": "2026-12-24T09:08:00-08:00"}],
            unchecked=[]))
        section = week_html(page)
        self.assertIn("1 minute ago", section)
        self.assertIn("just now", section)
        self.assertIn("2 minutes ago", section)


if __name__ == "__main__":
    unittest.main()