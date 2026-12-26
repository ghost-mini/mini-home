"""Tests for Parker's review of pull request 23.

Two changes: the week section gets the heading "This week" like every
other section, and when sources didn't answer but finished things are
listed, the quiet line says they didn't answer "so some things may be
missing" instead of "Couldn't check this week".
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import run, example


def with_week(**week):
    data = example("calm")
    data["week"] = week
    return data


def week_section(page):
    start = page.html.find('<section id="week"')
    end = page.html.find("</section>", start)
    return page.html[start:end]


class TestThisWeekHeading(unittest.TestCase):
    def test_heading_in_every_state(self):
        weeks = (
            None,                                      # week missing: unknown
            {"done": [], "unchecked": []},             # none
            {"done": [{"agent": "Scout", "text": "Fix it"}], "unchecked": []},  # shown
            {"done": [], "unchecked": ["Squad"]},      # unknown, named source
            "junk",                                    # unknown, odd data
        )
        for week in weeks:
            data = example("calm")
            if week is not None:
                data["week"] = week
            else:
                data.pop("week", None)
            code, page, _ = run(data)
            self.assertEqual(code, 0)
            self.assertIn("<h2>This week</h2>", week_section(page), week)

    def test_heading_uses_the_same_element_as_latest_digest(self):
        _, page, _ = run(example("calm"))
        self.assertIn('<section id="digest" data-state="shown"><h2>Latest digest</h2>',
                      page.html)
        self.assertIn('<section id="week" data-state="unknown"><h2>This week</h2>',
                      page.html)


class TestMissingSourcesWording(unittest.TestCase):
    ITEM = {"agent": "Scout", "text": "Fix the backup"}

    def test_one_named_source_with_items_shown(self):
        _, page, _ = run(with_week(done=[self.ITEM], unchecked=["Squad"]))
        section = week_section(page)
        self.assertIn("Squad didn't answer, so some things may be missing", section)
        self.assertNotIn("Couldn't check this week", section)
        self.assertIn("1 thing finished", section)

    def test_two_sources_joined_with_and(self):
        _, page, _ = run(with_week(done=[self.ITEM],
                                   unchecked=["Squad", "Coding agent"]))
        section = week_section(page)
        self.assertIn("Squad and Coding agent didn't answer, so some things "
                      "may be missing", section)

    def test_three_sources_joined_with_commas_and(self):
        _, page, _ = run(with_week(done=[self.ITEM],
                                   unchecked=["Squad", "Coding agent", "Scout"]))
        section = week_section(page)
        self.assertIn("Squad, Coding agent and Scout didn't answer, so some "
                      "things may be missing", section)

    def test_old_wording_stays_when_nothing_finished_is_listed(self):
        # Parker's change is only for when finished things are listed;
        # with none shown, the old line stays.
        _, page, _ = run(with_week(done=[], unchecked=["Squad"]))
        section = week_section(page)
        self.assertIn("Couldn't check this week &mdash; Squad didn't answer",
                      section)

    def test_unnamed_fallback_line_unchanged(self):
        # When the sources can't be named, there is no name to put in the
        # new wording, so the fallback stays as it was.
        _, page, _ = run(with_week(done=[self.ITEM], unchecked=[7]))
        section = week_section(page)
        self.assertIn('class="quiet"', section)
        _, page, _ = run(with_week(done=[self.ITEM]))
        section = week_section(page)
        self.assertIn("Couldn't check this week", section)


if __name__ == "__main__":
    unittest.main()
