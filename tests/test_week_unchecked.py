"""Tests for the quiet line for sources that didn't answer (issue 21).

They run home_page.py on made-up JSON and check the page it prints,
the way BRIEF.md tests it: states, the quiet line and its wording on
the page, never inner functions.
"""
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


def week_section(page):
    """Just the week section of the page."""
    start = page.html.find('<section id="week"')
    end = page.html.find("</section>", start)
    return page.html[start:end]


class TestQuietLine(unittest.TestCase):
    def test_unchecked_sources_are_named_in_a_quiet_line(self):
        # done empty, one source didn't answer: the quiet line names it
        _, page, _ = run(with_week(done=[], unchecked=["Squad"],
                                   since="2026-12-17T09:10:00-08:00"))
        section = week_section(page)
        self.assertIn('data-state="unknown"', section)
        self.assertIn("Squad", section)
        self.assertNotIn("Nothing finished in the last 7 days", section)

    def test_both_sources_are_named_when_both_didnt_answer(self):
        _, page, _ = run(with_week(done=[],
                                   unchecked=["Squad", "Coding agent"]))
        section = week_section(page)
        self.assertIn("Squad", section)
        self.assertIn("Coding agent", section)
        self.assertIn('data-state="unknown"', section)

    def test_items_stay_shown_when_unchecked_is_missing_or_null(self):
        # We don't know which sources answered, but finished items still show.
        for week in ({"done": [{"agent": "Scout", "text": "Fix the backup"}]},
                     {"done": [{"agent": "Scout", "text": "Fix the backup"}],
                      "unchecked": None}):
            _, page, _ = run(with_week(**week))
            section = week_section(page)
            self.assertIn('data-state="unknown"', section, week)
            self.assertIn("1 thing finished", section, week)
            self.assertIn("Couldn't check this week", section, week)

    def test_unchecked_sources_are_named_and_items_stay_shown(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup"}],
            unchecked=["Squad"]))
        section = week_section(page)
        self.assertIn('data-state="unknown"', section)
        self.assertIn("1 thing finished", section)
        self.assertIn("Squad", section)

    def test_missing_done_with_named_sources_still_says_couldnt_check(self):
        # done missing or null never gets the "Nothing finished" wording.
        for week in ({"unchecked": ["Squad"]},
                     {"unchecked": ["Squad"], "done": None}):
            _, page, _ = run(with_week(**week))
            section = week_section(page)
            self.assertIn('data-state="unknown"', section, week)
            self.assertIn("Couldn't check this week", section, week)
            self.assertIn("Squad", section, week)
            self.assertNotIn("Nothing finished", section, week)

    def test_undisplayable_items_with_named_sources_is_unknown(self):
        _, page, _ = run(with_week(done=["not an item", None],
                                   unchecked=["Coding agent"]))
        section = week_section(page)
        self.assertIn('data-state="unknown"', section)
        self.assertIn("Couldn't check this week", section)
        self.assertIn("Coding agent", section)

    def test_nothing_finished_wording_never_shows_with_unchecked_sources(self):
        # The quiet empty week appears only with every source answered;
        # with a source named there is no "Nothing finished" wording.
        _, page, _ = run(with_week(done=[], unchecked=["Squad"]))
        section = week_section(page)
        self.assertNotIn("Nothing finished", section)
        _, page, _ = run(with_week(done=[], unchecked=["Squad",
                                   "Coding agent"]))
        section = week_section(page)
        self.assertNotIn("Nothing finished", section)

    def test_quiet_line_absent_when_every_source_answered(self):
        # A whole week: no quiet line at all.
        _, page, _ = run(with_week(done=[], unchecked=[]))
        section = week_section(page)
        self.assertIn('data-state="none"', section)
        self.assertNotIn("quiet", section)
        _, page, _ = run(with_week(done=[{"agent": "Scout", "text": "Fix it"}],
                                   unchecked=[]))
        section = week_section(page)
        self.assertIn('data-state="shown"', section)
        self.assertNotIn("quiet", section)

    def test_junk_only_unchecked_reads_as_unnamed_not_answered(self):
        # A list with nothing nameable in it can't name a source, so it is
        # not "every source answered": the quiet line falls back to
        # "Couldn't check this week", always visible before the fold, and
        # items still show.
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup"}],
            unchecked=[7, None, {}]))
        section = week_section(page)
        self.assertIn('data-state="unknown"', section)
        self.assertIn('class="quiet"', section)
        self.assertIn("Couldn't check this week", section)
        self.assertIn("1 thing finished", section)
        self.assertLess(section.index('class="quiet"'),
                        section.index("<details>"))
        # the same with an empty done list: the quiet class is on the line
        _, page, _ = run(with_week(done=[], unchecked=[7]))
        section = week_section(page)
        self.assertIn('<p class="quiet">Couldn\'t check this week</p>',
                      section)

    def test_odd_unchecked_data_never_crashes_and_names_nothing(self):
        # Junk in the list can't be named, so the quiet line falls back to
        # "Couldn't check this week"; odd types are skipped, never shown raw.
        for week in ({"done": [], "unchecked": [7, None, {}]},
                     {"done": [{"text": "Fix it"}], "unchecked": "Squad"},
                     {"done": [], "unchecked": 5}):
            code, page, _ = run(with_week(**week))
            self.assertEqual(code, 0, week)
            section = week_section(page)
            self.assertIn('id="week"', page.html)
            self.assertIn("Couldn't check this week", section, week)
            self.assertNotIn("&lt;dict&gt;", section)

    def test_source_names_are_escaped_text(self):
        # unchecked is only ever "Squad" or "Coding agent", but a name from
        # the data is untrusted text and is shown escaped.
        _, page, _ = run(with_week(done=[], unchecked=["<b>Squad</b>"]))
        section = week_section(page)
        self.assertIn("&lt;b&gt;Squad&lt;/b&gt;", section)
        self.assertNotIn("<b>Squad</b>", section)


    def test_names_are_stripped_and_deduplicated(self):
        # " Squad " and "Squad" are one source, and a name repeated three
        # times is still named once, with its first spelling stripped.
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup"}],
            unchecked=[" Squad ", "Squad", "Squad"]))
        section = week_section(page)
        self.assertIn("Squad didn't answer, so some things may be missing",
                      section)
        self.assertEqual(section.count("Squad"), 1)

    def test_case_variants_are_one_source(self):
        _, page, _ = run(with_week(
            done=[{"agent": "Scout", "text": "Fix the backup"}],
            unchecked=["squad", "SQUAD"]))
        section = week_section(page)
        # one source, shown with its first spelling as written
        self.assertIn("squad didn't answer, so some things may be missing",
                      section)

    def test_dedup_applies_to_the_old_wording_too(self):
        _, page, _ = run(with_week(done=[],
                                   unchecked=[" Squad ", "Squad"]))
        section = week_section(page)
        self.assertIn("Couldn't check this week &mdash; Squad didn't answer",
                      section)


if __name__ == "__main__":
    unittest.main()