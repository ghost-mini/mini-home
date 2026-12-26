"""Tests for the week section (issue 17).

They run home_page.py on made-up JSON and check the page it prints,
the way BRIEF.md tests it: states, wording, order and safety on the
page, never inner functions.
"""
import copy
import json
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


class TestWeekStates(unittest.TestCase):
    def test_missing_week_is_one_couldnt_check_line(self):
        data = example("calm")          # no week field at all
        code, page, _ = run(data)
        self.assertEqual(code, 0)
        self.assertIn('id="week"', page.html)
        self.assertIn('data-state="unknown"', page.html)
        self.assertIn("Couldn't check this week", page.text)

    def test_null_week_is_one_couldnt_check_line(self):
        data = example("calm")
        data["week"] = None
        code, page, _ = run(data)
        self.assertEqual(code, 0)
        self.assertIn('data-state="unknown"', page.html)
        self.assertIn("Couldn't check this week", page.text)

    def test_one_item_is_one_thing_finished(self):
        _, page, _ = run(with_week(done=[{"agent": "Scout", "text": "Fix the backup",
                                          "at": "2026-12-24T07:00:00-08:00",
                                          "link": "https://chat.example.com/c/b1"}],
                                   unchecked=[], since="2026-12-17T09:10:00-08:00"))
        self.assertIn('data-state="shown"', page.html)
        self.assertIn("1 thing finished", page.text)
        self.assertIn("<details>", page.html)

    def test_several_items_count_the_ones_that_can_be_shown(self):
        _, page, _ = run(with_week(done=[{"agent": "Scout", "text": "Fix the backup"},
                                         {"agent": "Librarian", "text": "Tidy the list"},
                                         "not an item", None],
                                   unchecked=[], since="2026-12-17T09:10:00-08:00"))
        self.assertIn('data-state="shown"', page.html)
        self.assertIn("2 things finished", page.text)   # the junk rows don't count

    def test_all_answered_empty_week_says_nothing_finished(self):
        _, page, _ = run(with_week(done=[], unchecked=[],
                                   since="2026-12-17T09:10:00-08:00"))
        self.assertIn('data-state="none"', page.html)
        self.assertIn("Nothing finished in the last 7 days", page.text)
        self.assertNotIn("Couldn't check this week", page.text)

    def test_done_missing_or_null_is_couldnt_check(self):
        for week in ({"unchecked": []}, {"unchecked": [], "done": None}, {}):
            _, page, _ = run(with_week(**week))
            self.assertIn('data-state="unknown"', page.html, week)
            self.assertIn("Couldn't check this week", page.text, week)
            self.assertNotIn("Nothing finished", page.text, week)

    def test_fallback_couldnt_check_line_is_quiet_styled(self):
        # done missing, null or junk with a real empty unchecked list: the
        # fallback line carries the same quiet styling as the other paths.
        for week in ({"unchecked": []}, {"unchecked": [], "done": None},
                     {"unchecked": [], "done": "junk"}):
            _, page, _ = run(with_week(**week))
            self.assertIn('<p class="quiet">Couldn\'t check this week</p>',
                          page.html, week)

    def test_items_that_cannot_be_shown_are_couldnt_check(self):
        _, page, _ = run(with_week(done=["not an item", None, 7], unchecked=[]))
        self.assertIn('data-state="unknown"', page.html)
        self.assertIn("Couldn't check this week", page.text)

    def test_empty_done_with_unsettled_sources_is_couldnt_check(self):
        # Every source answered is needed for "nothing finished".
        for week in ({"done": []},                       # unchecked missing
                     {"done": [], "unchecked": None},     # unchecked null
                     {"done": [], "unchecked": ["Squad"]}):  # some didn't answer
            _, page, _ = run(with_week(**week))
            self.assertIn('data-state="unknown"', page.html, week)
            self.assertIn("Couldn't check this week", page.text, week)

    def test_sits_under_digest_above_the_chat_link(self):
        data = with_week(done=[{"text": "Fix the backup"}], unchecked=[])
        _, page, _ = run(data)
        digest = page.html.find('id="digest"')
        week = page.html.find('id="week"')
        footer = page.html.find("Open the chat app")
        self.assertLess(digest, week)
        self.assertLess(week, footer)

    def test_top_summary_line_does_not_mention_the_week(self):
        _, page, _ = run(with_week(done=[{"text": "Fix the backup"}], unchecked=[]))
        summary = page.html.split('<p class="summary">')[1].split("</p>")[0]
        self.assertNotIn("week", summary.lower())
        self.assertNotIn("finished", summary.lower())

    def test_since_is_never_displayed(self):
        _, page, _ = run(with_week(done=[{"text": "Fix the backup"}], unchecked=[],
                                   since="2026-12-17T09:10:00-08:00"))
        self.assertNotIn("2026-12-17", page.html)

    def test_odd_week_data_never_crashes(self):
        for week in ("a week", 7, [], [1, 2], {"done": {}}, {"done": [[]]},
                     {"done": [1, None, "x"]}, True):
            data = example("calm")
            data["week"] = week
            code, page, _ = run(data)
            self.assertEqual(code, 0, week)
            self.assertIn('id="week"', page.html, week)

    def test_item_text_is_plain_escaped_text(self):
        _, page, _ = run(with_week(
            done=[{"text": "<script>alert(1)</script>"},
                  {"text": "lone \ud800 surrogate"}], unchecked=[]))
        self.assertIn("&lt;script&gt;", page.html)
        self.assertNotIn("<script>", page.html)
        self.assertIn("\ufffd", page.html)   # the lone surrogate is replaced


if __name__ == "__main__":
    unittest.main()