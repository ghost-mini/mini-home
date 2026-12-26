"""Tests for the nested 'and N more' fold in the week section (issue 20).

They run home_page.py on made-up JSON on stdin and check the page it
prints, the way BRIEF.md tests it: rendered folds and counts, never
inner functions.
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


class TestWeekMoreFold(unittest.TestCase):
    def test_sixth_item_goes_behind_an_and_one_more_fold(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix one"},
                  {"agent": "Scout", "text": "Fix two"},
                  {"agent": "Scout", "text": "Fix three"},
                  {"agent": "Scout", "text": "Fix four"},
                  {"agent": "Scout", "text": "Fix five"},
                  {"agent": "Scout", "text": "Fix six"}],
            unchecked=[]))
        section = week_html(page)
        for i, word in enumerate(("one", "two", "three", "four", "five"), 1):
            self.assertIn("Fix " + word, section.split("<summary>and 1 more</summary>", 1)[0], i)
        self.assertIn("<summary>and 1 more</summary>", section)
        folded = section.split("<summary>and 1 more</summary>", 1)[1]
        self.assertIn("Fix six", folded)

    def test_count_line_counts_every_item_including_the_folded_ones(self):
        items = [{"agent": "Scout", "text": "Fix %d" % i, "at": "2026-12-2%dT09:00:00-08:00" % (i % 9)}
                 for i in range(1, 10)]   # nine finished things
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertIn("9 things finished", section)          # count is shown + folded
        self.assertIn("and 4 more", section)                 # 9 - 5 = 4
        self.assertNotIn("and 5 more", section)

    def test_exactly_five_items_needs_no_fold(self):
        items = [{"agent": "Scout", "text": "Fix %d" % i} for i in range(1, 6)]
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertIn("5 things finished", section)
        # one fold on the page and no nested one: exactly five needs no fold
        self.assertEqual(section.count("<details>"), 1)   # only the section's own fold
        self.assertEqual(section.count("<summary>"), 1)

    def test_items_without_times_go_last_even_beyond_five(self):
        items = [{"agent": "Scout", "text": "No time one"},   # no at, first in the data
                 {"agent": "Scout", "text": "Timed one", "at": "2026-12-24T09:00:00-08:00"},
                 {"agent": "Scout", "text": "Timed two", "at": "2026-12-24T08:00:00-08:00"},
                 {"agent": "Scout", "text": "Timed three", "at": "2026-12-23T09:00:00-08:00"},
                 {"agent": "Scout", "text": "Timed four", "at": "2026-12-23T08:00:00-08:00"},
                 {"agent": "Scout", "text": "Timed five", "at": "2026-12-22T09:00:00-08:00"},
                 {"agent": "Scout", "text": "No time two"}]  # no at, last
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertIn("and 2 more", section)
        shown, folded = section.split("<summary>and 2 more</summary>", 1)
        for text in ("Timed one", "Timed two", "Timed three", "Timed four", "Timed five"):
            self.assertIn(text, shown)
        self.assertIn("No time one", folded)   # unreadable times sit last, in the fold
        self.assertIn("No time two", folded)

    def test_each_group_folds_on_its_own_over_five(self):
        items = ([{"agent": "Scout", "text": "S%d" % i} for i in range(1, 8)]   # seven
                 + [{"agent": "Librarian", "text": "L%d" % i} for i in (1, 2)])  # two
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertIn("9 things finished", section)
        self.assertIn("and 2 more", section)
        scout = section.split("<h3>Scout</h3>", 1)[1].split("<h3>", 1)[0]
        self.assertIn("S1", scout)
        self.assertIn("and 2 more", scout)
        librarian = section.split("<h3>Librarian</h3>", 1)[1]
        self.assertIn("L1", librarian)
        self.assertNotIn("<details>", librarian)   # no fold for two
        self.assertNotIn("and 2 more", librarian)

    def test_the_no_agent_group_folds_too(self):
        items = [{"agent": None, "text": "U%d" % i} for i in range(1, 8)]
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertIn("7 things finished", section)
        unnamed = section.split("<h3>(no agent)</h3>", 1)[1]
        self.assertIn("<summary>and 2 more</summary>", unnamed)
        self.assertIn("U7", unnamed.split("<summary>and 2 more</summary>", 1)[1])

    def test_one_agent_spelled_differently_folds_as_one_group(self):
        # NFC/NFD "Caf\u00e9", case and stray spaces are one agent, so all nine
        # items land in one group and its fold counts the whole remainder
        items = [{"agent": name, "text": "T%d" % i}
                 for i, name in enumerate(
                     ("Caf\u00e9", "Caf\u00e9", "Cafe\u0301", " CAFÉ ", "caf\u00e9",
                      "Caf\u00e9", "Caf\u00e9", "Cafe\u0301", " CAFÉ "), 1)]
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertEqual(section.count("<h3>"), 1)
        self.assertIn("9 things finished", section)
        self.assertIn("<summary>and 4 more</summary>", section)

    def test_two_groups_over_five_each_fold_their_own_remainder(self):
        items = ([{"agent": "Scout", "text": "S%d" % i} for i in range(1, 8)]     # seven
                 + [{"agent": "Librarian", "text": "L%d" % i} for i in range(1, 7)])  # six
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertIn("13 things finished", section)
        scout = section.split("<h3>Scout</h3>", 1)[1].split("<h3>", 1)[0]
        librarian = section.split("<h3>Librarian</h3>", 1)[1]
        self.assertIn("<summary>and 2 more</summary>", scout)   # 7 - 5
        self.assertIn("<summary>and 1 more</summary>", librarian)  # 6 - 5

    def test_folded_item_text_is_shown_escaped(self):
        items = ([{"agent": "Scout", "text": "Fix %d" % i} for i in range(1, 6)]
                 + [{"agent": "Scout", "text": "<b>bold &amp; loud</b>"}])
        _, page, _ = run(with_week(done=items, unchecked=[]))
        section = week_html(page)
        self.assertIn("<summary>and 1 more</summary>", section)
        folded = section.split("<summary>and 1 more</summary>", 1)[1]
        self.assertIn("&lt;b&gt;bold &amp;amp; loud&lt;/b&gt;", folded)
        self.assertNotIn("<b>bold", section)


if __name__ == "__main__":
    unittest.main()