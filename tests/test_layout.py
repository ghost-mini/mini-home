"""Tests for the home-screen layout redesign: the summary line at the top,
waiting notes grouped by writer with a quiet mark on old ones, and the
folding of everything that isn't a first-few-lines answer.

They run home_page.py on data and check the page it prints, never its
inner functions. All data here is invented for the tests.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run


class TestSummaryLine(unittest.TestCase):
    def test_summary_line_is_first_and_answers_all_three(self):
        _, page, _ = run(example("calm"))   # all parts fine, nothing waiting,
        # digest posted Thu 8:45 AM with no "needs" items
        line = "All 6 parts running · Nothing waiting · Digest Thu 8:45 AM"
        self.assertIn(line, page.text)
        self.assertLess(page.text.index(line), page.text.index("Status"))

    def test_summary_names_broken_and_unchecked_parts(self):
        _, page, _ = run(example("trouble"))   # Gateway and Backups broken,
        # Web search uncheckable, 2 notes waiting (oldest added 9 hours before
        # made), digest Tue 10:00 PM
        line = ("Not fine: Gateway, Backups; couldn't check: Web search · "
                "2 notes waiting, the oldest for 9 hours · Digest Tue 10:00 PM")
        self.assertIn(line, page.text)
        self.assertLess(page.text.index(line), page.text.index("Status"))

    def test_summary_says_what_it_could_not_check(self):
        _, page, _ = run(example("partial"))   # Vault connection uncheckable,
        # waiting and digest unreadable
        line = ("Couldn't check: Vault connection · Waiting: couldn't check · "
                "Digest: couldn't check")
        self.assertIn(line, page.text)

    def test_summary_without_a_readable_time_says_so(self):
        data = example("calm")
        data["made"] = "garbage"
        _, page, _ = run(data)
        self.assertIn("All 6 parts running", page.text)
        self.assertIn("Digest", page.text)     # the digest time is its own fact

    def test_summary_says_when_the_digest_posted_time_cannot_be_checked(self):
        for posted in ("garbage", None, 42):
            data = example("calm")
            data["digest"]["posted"] = posted
            _, page, _ = run(data)
            self.assertIn("Digest: couldn't check when it was posted",
                          page.text, repr(posted))


    def test_summary_says_how_long_the_oldest_note_has_waited(self):
        data = example("busy")                 # made Dec 24 18:42, oldest note
        _, page, _ = run(data)                  # added Dec 13 → 10 days
        self.assertIn("12 notes waiting, the oldest for 10 days", page.text)

    def test_summary_drops_the_age_under_a_minute_or_in_the_future(self):
        data = example("busy")                 # made 18:42:00
        data["waiting"] = [dict(data["waiting"][0], added="2026-12-24T18:41:30-08:00")]
        _, page, _ = run(data)                  # 30 seconds: under a minute
        self.assertIn("1 note waiting", page.text)
        self.assertNotIn("oldest for", page.text)
        data = example("busy")
        data["waiting"] = [dict(data["waiting"][0], added="2026-12-24T18:43:00-08:00")]
        _, page, _ = run(data)                  # dated after made: no age
        self.assertIn("1 note waiting", page.text)
        self.assertNotIn("oldest for", page.text)

    def test_a_single_part_is_singular(self):
        data = example("calm")
        data["parts"] = [{"name": "Gateway", "ok": True, "detail": ""}]
        _, page, _ = run(data)
        self.assertIn("All 1 part running", page.text)
        self.assertNotIn("1 parts", page.text)   # neither the summary line nor the fold

    def test_summary_drops_the_age_when_it_cannot_be_counted(self):
        data = example("busy")
        data["made"] = "garbage"                # no collection time
        _, page, _ = run(data)
        self.assertIn("12 notes waiting", page.text)
        self.assertNotIn("oldest for", page.text)
        data = example("busy")
        data["waiting"] = [dict(n, added=None) for n in data["waiting"]]
        _, page, _ = run(data)
        self.assertIn("12 notes waiting", page.text)
        self.assertNotIn("oldest for", page.text)


class TestStatusFolding(unittest.TestCase):
    def test_broken_and_unchecked_parts_are_listed_openly(self):
        _, page, _ = run(example("trouble"))   # Gateway and Backups broken,
        # Web search uncheckable
        section = page.html.split('id="status"')[1].split("</section>")[0]
        self.assertNotIn("Not fine:", section)   # no grey "Not fine:" line here
        self.assertIn("<li", section)
        # The fine parts still fold under their own count.
        self.assertIn("<details><summary>3 other parts running</summary>", section)
        _, page, _ = run(example("partial"))   # Vault connection uncheckable
        section = page.html.split('id="status"')[1].split("</section>")[0]
        self.assertIn("Vault connection", section.split("<details")[0])  # outside any fold
        self.assertIn("<details><summary>5 other parts running</summary>", section)


class TestWaitingLayout(unittest.TestCase):
    def test_notes_are_grouped_by_the_agent_that_wrote_them(self):
        data = example("busy")                 # Scout, Librarian and Conductor notes
        _, page, _ = run(data)
        for writer in ("Scout", "Librarian", "Conductor"):
            self.assertIn(writer, page.text)
        # Conductor's oldest note is the oldest of all, so its group comes first.
        self.assertLess(page.text.index("Conductor"), page.text.index("Librarian"))
        self.assertLess(page.text.index("Librarian"), page.text.index("Scout"))

    def test_waiting_notes_fold_under_the_count_line(self):
        data = example("busy")
        _, page, _ = run(data)
        section = page.html.split('id="waiting"')[1].split("</section>")[0]
        self.assertIn("12 notes waiting for your review.", section)
        self.assertIn("<details><summary", section)
        self.assertNotIn("<details open", section)
        self.assertIn("Desk lamps compared", section)   # folded text is still in the page

    def test_notes_older_than_a_week_get_a_quiet_mark(self):
        data = example("busy")                 # made Dec 24; notes back to Dec 13
        _, page, _ = run(data)
        old = [chunk for chunk in page.html.split("<li")
               if "Library opening hours" in chunk]      # added Dec 13, 11 days
        self.assertTrue(old)
        self.assertTrue(old[0].lstrip().startswith('class="old"'))
        fresh = [chunk for chunk in page.html.split("<li")
                 if "Desk lamps compared" in chunk]      # added the same morning
        self.assertTrue(fresh)
        self.assertNotIn('class="old"', fresh[0])

    def test_exactly_one_week_is_not_marked(self):
        data = example("calm")
        data["waiting"] = [
            {"title": "Edge", "from": "Scout",
             "added": "2026-12-17T09:10:00-08:00", "link": None},   # exactly 7 days
            {"title": "Over", "from": "Scout",
             "added": "2026-12-17T09:09:00-08:00", "link": None},   # 7 days, 1 minute
        ]
        _, page, _ = run(data)
        over = [c for c in page.html.split("<li") if "Over" in c]
        edge = [c for c in page.html.split("<li") if "Edge" in c]
        self.assertTrue(over[0].lstrip().startswith('class="old"'))
        self.assertNotIn('class="old"', edge[0])

    def test_no_mark_when_the_age_cannot_be_counted(self):
        data = example("calm")
        data["waiting"] = [{"title": "Old?", "from": "Scout", "added": None, "link": None}]
        _, page, _ = run(data)
        self.assertNotIn('class="old"', page.html)

    def test_the_same_writer_written_two_ways_is_one_group(self):
        # Stray space and NFC/NFD forms of the same name must not split a writer.
        data = example("calm")
        data["waiting"] = [
            {"title": "Padded", "from": " Scout ", "added": "2026-12-24T08:00:00-08:00", "link": None},
            {"title": "Plain", "from": "Scout", "added": "2026-12-24T08:05:00-08:00", "link": None},
            {"title": "Accented NFD", "from": "Jose\u0301", "added": "2026-12-24T08:10:00-08:00", "link": None},
            {"title": "Accented NFC", "from": "Jos\u00e9", "added": "2026-12-24T08:15:00-08:00", "link": None},
        ]
        _, page, _ = run(data)
        self.assertEqual(page.text.count("Scout"), 1)
        self.assertEqual(page.text.count("Jos\u00e9"), 1)
        for title in ("Padded", "Plain", "Accented NFD", "Accented NFC"):
            self.assertIn(title, page.text)

    def test_case_and_space_inside_the_name_are_one_writer(self):
        # "however it's written": case and stray space inside the name must
        # not split a writer; the heading shows the first spelling, with the
        # stray space made plain.
        data = example("calm")
        data["waiting"] = [
            {"title": "A", "from": "scout", "added": "2026-12-24T08:00:00-08:00", "link": None},
            {"title": "B", "from": "SCOUT", "added": "2026-12-24T08:01:00-08:00", "link": None},
            {"title": "C", "from": "Jane\u00a0Doe", "added": "2026-12-24T08:02:00-08:00", "link": None},
            {"title": "D", "from": "Jane  Doe", "added": "2026-12-24T08:03:00-08:00", "link": None},
            {"title": "E", "from": "Jane Doe", "added": "2026-12-24T08:04:00-08:00", "link": None},
        ]
        _, page, _ = run(data)
        section = page.html.split('id="waiting"')[1].split("</section>")[0]
        self.assertEqual(section.count("<h3>"), 2)
        self.assertIn("<h3>scout</h3>", section)
        self.assertIn("<h3>Jane Doe</h3>", section)   # NBSP shown as a plain space


class TestDigestFolding(unittest.TestCase):
    def test_needs_you_stays_open_while_done_and_running_fold(self):
        data = example("busy")
        _, page, _ = run(data)
        section = page.html.split('id="digest"')[1].split("</section>")[0]
        self.assertIn("<h3>Needs you</h3>", section)
        self.assertIn("Done (2)", section)
        self.assertIn("Running when posted (1)", section)
        self.assertNotIn("<details open", section)
        # The folded lists are still in the page, as plain text.
        self.assertIn("Find a quiet keyboard", section)
        self.assertIn("Summarize this week&#x27;s notes", section)

    def test_the_fold_counts_only_the_rows_actually_shown(self):
        data = example("busy")
        data["digest"]["done"] = [None, {"text": "Real done", "link": None}, "junk", 42]
        data["digest"]["running"] = [None, None]
        _, page, _ = run(data)
        section = page.html.split('id="digest"')[1].split("</section>")[0]
        self.assertIn("Done (1)", section)
        self.assertNotIn("Running when posted", section)   # nothing readable to show

    def test_needs_with_only_unreadable_items_shows_no_heading(self):
        data = example("calm")
        data["digest"]["needs"] = [None, "junk", 42]
        _, page, _ = run(data)
        section = page.html.split('id="digest"')[1].split("</section>")[0]
        self.assertNotIn("Needs you", section)   # no empty heading over nothing
        self.assertIn("Thu 8:45 AM", page.text)  # the digest itself still shows


if __name__ == "__main__":
    unittest.main()