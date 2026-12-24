"""Tests for the decisions in the home-screen spec (issue 2).

They run home_page.py on data and check the page it prints, never its
inner functions.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "home_page.py")
DATA = os.path.join(os.path.dirname(HERE), "acceptance", "data")


class Text(HTMLParser):
    """Collects the visible text, plus where each section and href sits."""
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.html = html
        self.text = ""
        self.positions = {}
        self.links = []
        self.skip = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("style", "title"):
            self.skip += 1
        if tag == "section":
            self.positions[attrs.get("id")] = self.html.lower().find('id="%s"' % attrs.get("id"))
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag in ("style", "title"):
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.text += data


def example(name):
    with open(os.path.join(DATA, name + ".json"), encoding="utf-8-sig") as f:
        return json.load(f)


def run(data):
    """Runs the script on data (a dict) and returns (code, page text, hrefs)."""
    if not isinstance(data, str):
        data = json.dumps(data)
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, SCRIPT], input=data.encode("utf-8"), cwd=folder, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    page = Text(r.stdout.decode("utf-8"))
    return r.returncode, page, r.stderr.decode("utf-8", "replace")


class TestPage(unittest.TestCase):
    def calm(self, **changes):
        data = example("calm")
        data.update(changes)
        return data

    def test_order_is_always_status_waiting_digest(self):
        for name in ("calm", "busy", "trouble", "partial"):
            _, page, _ = run(example(name))
            order = [page.positions[s] for s in ("status", "waiting", "digest")]
            self.assertEqual(order, sorted(order), name)

    def test_header_shows_day_and_time_with_reload(self):
        _, page, _ = run(example("calm"))   # made 2026-12-24T09:10, a Thursday
        self.assertIn("Thu 9:10 AM", page.text)
        self.assertIn("/", page.links)      # the Reload link

    def test_time_is_not_repeated_in_the_status_line(self):
        _, page, _ = run(example("calm"))
        self.assertNotIn("9:10", page.text.split("Waiting for you")[0].split("Status")[1])

    def test_calm_is_one_line_with_six_parts_in_details(self):
        _, page, _ = run(example("calm"))
        self.assertIn("All 6 parts running", page.text)
        # No part is listed outside the details: each name appears once.
        self.assertEqual(page.text.count("Local models"), 1)

    def test_trouble_names_broken_parts_with_detail(self):
        _, page, _ = run(example("trouble"))
        self.assertIn("Gateway", page.text)
        self.assertIn("The gateway isn't answering.", page.text)
        self.assertIn("couldn't check", page.text)
        self.assertIn("3 other parts running", page.text)

    def test_impact_sentences_only_for_broken_parts(self):
        data = self.calm()
        data["parts"][1]["ok"] = False          # Gateway broken
        data["parts"][4]["ok"] = None            # Web search uncheckable
        _, page, _ = run(data)
        self.assertIn("The chat app and all agents can't answer.", page.text)
        self.assertNotIn("Scout can't search the web.", page.text)

    def test_shared_impact_sentence_shows_once(self):
        data = self.calm()
        data["parts"][0]["ok"] = False           # Local models
        data["parts"][1]["ok"] = False           # Gateway, same sentence
        _, page, _ = run(data)
        self.assertEqual(page.text.count("The chat app and all agents can't answer."), 1)

    def test_chat_link_hidden_for_each_case(self):
        for change in (
            lambda d: d["parts"][2].update(ok=False),               # Chat app broken
            lambda d: d["parts"][1].update(ok=None),                # Gateway uncheckable
            lambda d: d["parts"].pop(0),                            # Local models missing
            lambda d: d.update(chat="not-a-link"),                  # chat not a safe link
        ):
            data = example("calm")
            change(data)
            _, page, _ = run(data)
            self.assertNotIn("https://chat.example.com", page.links, change)

    def test_chat_link_shown_when_all_three_fine(self):
        _, page, _ = run(example("calm"))
        self.assertIn("https://chat.example.com", page.links)

    def test_digest_chat_links_go_plain_when_chat_link_hidden(self):
        data = example("busy")
        data["parts"][1]["ok"] = False           # Gateway broken: chat link hidden
        _, page, _ = run(data)
        self.assertNotIn("https://chat.example.com", page.links)
        self.assertNotIn("https://chat.example.com/c/b1", page.links)   # not just the bare host
        self.assertNotIn("https://chat.example.com/c/b4", page.links)
        self.assertIn("Compare three standing desks may be stuck", page.text)

    def test_digest_links_stay_when_chat_link_shown(self):
        _, page, _ = run(example("busy"))
        self.assertIn("https://chat.example.com/c/b1", page.links)

    def test_five_waiting_notes_have_no_more_link(self):
        data = self.calm(waiting=[{"title": "N%d" % i, "from": "Scout",
                                   "added": "2026-12-2%dT09:00:00-08:00" % (i % 9 + 1),
                                   "link": None} for i in range(5)])
        _, page, _ = run(data)
        self.assertIn("5 notes waiting", page.text)
        self.assertNotIn("and ", page.text)

    def test_six_waiting_notes_show_five_then_and_one_more(self):
        notes = [{"title": "N%d" % i, "from": None, "added": None, "link": None} for i in range(6)]
        _, page, _ = run(self.calm(waiting=notes))
        self.assertIn("6 notes waiting", page.text)
        self.assertIn("and 1 more", page.text)

    def test_oldest_waiting_shows_first_with_true_total(self):
        data = example("busy")                    # made 18:42 on the 24th, 12 notes
        data["waiting"] = [dict(n, title=n["title"] + " MARK") for n in data["waiting"]]
        _, page, _ = run(data)
        self.assertIn("12 notes waiting", page.text)
        shown = page.text.split("and 7 more")[0]
        self.assertIn("Library opening hours MARK", shown)        # oldest, 11 days
        self.assertIn("A very long title", shown)
        self.assertNotIn("Trip ideas", shown)                      # 4 days, in "more"

    def test_writer_and_age_from_made(self):
        data = self.calm(waiting=[{"title": "T", "from": "Scout",
                                   "added": "2026-12-22T09:00:00-08:00", "link": None}])
        _, page, _ = run(data)                    # made 2026-12-24T09:10 → 2 days
        self.assertIn("Scout", page.text)
        self.assertIn("2 days ago", page.text)

    def test_unreadable_time_sorts_last_and_loses_age(self):
        data = self.calm(waiting=[
            {"title": "NoTime", "from": "Scout", "added": "garbage", "link": None},
            {"title": "Old", "from": None, "added": "2026-12-20T09:00:00-08:00", "link": None},
        ])
        _, page, _ = run(data)
        self.assertIn("4 days ago", page.text)
        self.assertLess(page.text.index("Old"), page.text.index("NoTime"))

    def test_waiting_none_and_unknown(self):
        _, page, _ = run(example("calm"))
        self.assertIn("Nothing is waiting", page.text)
        _, page, _ = run(example("partial"))
        self.assertIn("Couldn't check", page.text)
        self.assertNotIn("Nothing is waiting", page.text)

    def test_digest_shows_only_non_empty_lists(self):
        _, page, _ = run(example("calm"))         # calm has only "done"
        self.assertIn("Done", page.text)
        self.assertNotIn("Needs", page.text)
        self.assertIn("Running when posted", run(example("busy"))[1].text)

    def test_digest_quiet_over_24h_but_not_warning(self):
        fresh = self.calm()
        fresh["digest"]["posted"] = "2026-12-23T10:00:00-08:00"   # 23h before made
        _, page, _ = run(fresh)
        self.assertNotIn("class=\"stale\"", page.html)
        old = self.calm()
        old["digest"]["posted"] = "2026-12-23T08:00:00-08:00"     # over 24h before made
        _, page, _ = run(old)
        self.assertIn("class=\"stale\"", page.html)
        self.assertNotIn("warning", page.text.lower())

    def test_digest_over_six_days_shows_date(self):
        data = self.calm()
        data["digest"]["posted"] = "2026-12-17T08:00:00-08:00"
        _, page, _ = run(data)
        self.assertIn("Dec 17", page.text)

    def test_no_digest_yet(self):
        data = self.calm(digest={"posted": None, "needs": [], "done": [], "running": []})
        _, page, _ = run(data)
        self.assertIn("hasn't been a digest yet", page.text)

    def test_memory_note_below_ten_only(self):
        low = self.calm(memory_free=9)
        _, page, _ = run(low)
        self.assertIn("memory is free", page.text)
        _, page, _ = run(self.calm(memory_free=10))
        self.assertNotIn("memory is free", page.text)

    def test_low_memory_does_not_change_status(self):
        data = self.calm(memory_free=4)
        code, page, err = run(data)
        self.assertEqual(code, 0, err)
        self.assertIn('id="status" data-state="ok"', page.html)

    def test_status_says_it_could_not_check_when_parts_are_odd(self):
        for parts in (None, [], "Gateway is fine", True):
            data = example("calm")
            data["parts"] = parts
            _, page, _ = run(data)
            self.assertIn("Couldn't check", page.text, repr(parts))

    def test_mistyped_memory_is_marked_not_skipped(self):
        data = self.calm(memory_free="4")
        _, page, _ = run(data)
        self.assertIn("Couldn't check memory", page.text)

    def test_note_with_unreadable_title_keeps_its_link(self):
        data = self.calm(waiting=[{"title": None, "from": None, "added": None,
                                   "link": "obsidian://open?vault=Example"}])
        _, page, _ = run(data)
        self.assertIn("obsidian://open?vault=Example", page.links)

    def test_bad_json_says_so_and_exits_2(self):
        code, page, _ = run("not json")
        self.assertEqual(code, 2)
        self.assertIn("couldn't read its data", page.text)

    def test_dark_and_light_colors(self):
        _, page, _ = run(example("calm"))
        self.assertIn("prefers-color-scheme: dark", page.html)


if __name__ == "__main__":
    unittest.main()