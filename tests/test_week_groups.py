"""Tests for week items grouped by agent (issue 18).

They run home_page.py on made-up JSON and check the page it prints,
the way BRIEF.md tests it: headings, order, membership and escaping
on the page, never inner functions.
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


class TestWeekGroups(unittest.TestCase):
    def test_same_agent_written_differently_is_one_group(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup"},
                  {"agent": " scout ", "text": "Tidy the list"},
                  {"agent": "Librarian", "text": "Name the notes"}],
            unchecked=[]))
        section = week_html(page)
        self.assertIn("<h3>Scout</h3>", section)
        self.assertIn("<h3>Librarian</h3>", section)
        self.assertEqual(section.count("<h3>"), 2)   # one Scout group, not two
        # both Scout items sit under the Scout heading
        scout = section.split("<h3>Scout</h3>", 1)[1].split("<h3>", 1)[0]
        self.assertIn("Fix the backup", scout)
        self.assertIn("Tidy the list", scout)

    def test_unnamed_items_group_under_no_agent_last(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup"},
                  {"text": "No agent field at all"},
                  {"agent": None, "text": "Null agent"},
                  {"agent": "Librarian", "text": "Name the notes"}],
            unchecked=[]))
        section = week_html(page)
        self.assertEqual(section.count("<h3>"), 3)
        self.assertIn("<h3>(no agent)</h3>", section)
        # the unnamed group sits after every named group
        self.assertLess(section.find("<h3>Librarian</h3>"), section.find("<h3>(no agent)</h3>"))
        unnamed = section.split("<h3>(no agent)</h3>", 1)[1]
        self.assertIn("No agent field at all", unnamed)
        self.assertIn("Null agent", unnamed)
        self.assertNotIn("Fix the backup", unnamed)
        self.assertNotIn("Name the notes", unnamed)

    def test_groups_come_in_the_order_agents_first_appear(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Librarian", "text": "One", "at": "2026-12-24T09:00:00-08:00"},
                  {"agent": "Scout", "text": "Two", "at": "2026-12-24T08:00:00-08:00"},
                  {"agent": "Librarian", "text": "Three", "at": "2026-12-23T09:00:00-08:00"}],
            unchecked=[]))
        section = week_html(page)
        after = section
        heads = []
        while "<h3>" in after:
            after = after.split("<h3>", 1)[1]
            heads.append(after.split("</h3>", 1)[0])
        # a later item by a known agent doesn't move that agent's group
        self.assertEqual(heads, ["Librarian", "Scout"])

    def test_agent_name_is_shown_escaped_as_written(self):
        _, page, _ = run(with_week(
            done=[{"agent": "<b>Scout &amp; Co</b>", "text": "Fix the backup"}],
            unchecked=[]))
        section = week_html(page)
        self.assertIn("<h3>&lt;b&gt;Scout &amp;amp; Co&lt;/b&gt;</h3>", section)
        self.assertNotIn("<b>Scout", section)

    def test_odd_agents_never_crash_and_go_unnamed(self):
        for agent in (7, True, ["Scout"], {"name": "Scout"}, ""):
            _, page, _ = run(with_week(
                done=[{"agent": agent, "text": "Fix the backup"}], unchecked=[]))
            section = week_html(page)
            self.assertEqual(section.count("<h3>"), 1, agent)
            self.assertIn("<h3>(no agent)</h3>", section, agent)
            self.assertIn("Fix the backup", section, agent)

    def test_lone_surrogate_in_agent_name_is_replaced(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout \ud800", "text": "Fix the backup"}], unchecked=[]))
        self.assertIn("<h3>Scout \ufffd</h3>", page.html)


if __name__ == "__main__":
    unittest.main()
