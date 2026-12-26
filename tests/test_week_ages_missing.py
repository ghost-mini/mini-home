"""Tests for the missing/unreadable time rule on week items (issue 19).

They run home_page.py on made-up JSON and check the page it prints:
an item with no readable `at` shows its text with no time and sits last
in its group, never crashing the section.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import run, example


def with_week(**week):
    """The calm example with a made-up week field."""
    data = example("calm")
    data["week"] = week
    return data


def week_html(page):
    """Just the week section of the page."""
    start = page.html.find('<section id="week"')
    return page.html[start:page.html.find("</section>", start)]


class TestWeekMissingAges(unittest.TestCase):
    def test_item_without_at_shows_no_time_and_sits_last_in_group(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup",
                   "at": "2026-12-24T07:10:00-08:00"},
                  {"agent": "Scout", "text": "Tidy the list"},          # no at at all
                  {"agent": "Scout", "text": "Name the notes",
                   "at": "2026-12-23T09:10:00-08:00"},
                  {"agent": "Scout", "text": "Check the inbox", "at": None}],
            unchecked=[]))
        section = week_html(page)
        scout = section.split("<h3>Scout</h3>", 1)[1]
        # the two items with a readable time come first, in their own order
        self.assertLess(scout.find("Fix the backup"), scout.find("Name the notes"))
        # every item without a readable time sits after them
        self.assertLess(scout.find("Name the notes"), scout.find("Tidy the list"))
        self.assertLess(scout.find("Name the notes"), scout.find("Check the inbox"))
        # and those items show no time of their own
        tidy = scout.split("Tidy the list", 1)[1].split("<li>", 1)[0]
        self.assertNotIn("ago", tidy)
        inbox = scout.split("Check the inbox", 1)[1].split("</li>", 1)[0]
        self.assertNotIn("ago", inbox)
        # all four are still shown, with only the two real ages
        self.assertEqual(scout.count("ago"), 2)

    def test_unreadable_at_is_treated_as_missing(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup",
                   "at": "2026-12-24T07:10:00-08:00"},
                  {"agent": "Scout", "text": "Bad time", "at": "yesterday-ish"},
                  {"agent": "Scout", "text": "Odd time", "at": 42}],
            unchecked=[]))
        section = week_html(page)
        self.assertLess(section.find("Fix the backup"), section.find("Bad time"))
        self.assertLess(section.find("Bad time"), section.find("Odd time"))
        self.assertEqual(section.count("ago"), 1)

    def test_without_made_no_item_shows_an_age(self):
        data = with_week(
            done=[{"agent": "Scout", "text": "Fix the backup",
                   "at": "2026-12-24T07:10:00-08:00"}],
            unchecked=[])
        del data["made"]
        _, page, _ = run(data)
        section = week_html(page)
        self.assertIn("Fix the backup", section)
        self.assertNotIn("ago", section)


if __name__ == "__main__":
    unittest.main()