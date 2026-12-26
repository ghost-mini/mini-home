"""Tests for issue 22: week item links behave like links everywhere else.

A week item's link is tappable only when it starts with https:// or
obsidian://, gets the same app mark and the same full-row tap area as the
waiting and digest rows, and goes plain when the chat link is hidden and
the item points at the chat app. They run home_page.py on made-up data
and check the page it prints, never its inner functions.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run as run_page
from test_link_marks import APPROVE, CHAT, NOTES, Node, base, run as run_tree
from test_tap_targets import links_with_place


def with_week(done, **more):
    """The calm example with a made-up week field."""
    data = example("calm")
    data["week"] = dict(done=done, unchecked=[], **more)
    return data


class TestWeekLinks(unittest.TestCase):
    def test_safe_link_is_a_tappable_row_with_its_mark(self):
        data = with_week([{"agent": "Scout", "text": "Fix the backup",
                           "at": "2026-12-24T07:00:00-08:00",
                           "link": CHAT + "/c/w1"}])
        _, _, page = run_tree(data)
        tapped = {href: (node, parent, after)
                  for node, parent, after in links_with_place(page)
                  for href in (node.attrs["href"],)
                  if href == CHAT + "/c/w1"}
        self.assertEqual(len(tapped), 1, "the week item's link is not on the page")
        node, parent, after = tapped[CHAT + "/c/w1"]
        self.assertEqual(node.text(), "Fix the backup")
        self.assertEqual(parent.tag, "div", "the link is not on its own row")
        self.assertIn("row", parent.attrs.get("class", ""), "the row has no styling hook")
        self.assertIsInstance(after, Node, "no mark right after the link")
        self.assertEqual(after.tag, "span")
        self.assertIn("appmark", after.attrs.get("class", ""), "the mark is not outside the link")
        self.assertEqual(after.text(), "chat")

    def test_disallowed_scheme_is_plain_text_with_no_link(self):
        data = with_week([{"agent": "Scout", "text": "Bad scheme",
                           "at": "2026-12-24T07:00:00-08:00",
                           "link": "javascript:alert(1)"},
                          {"agent": "Scout", "text": "Uppercase scheme",
                           "at": "2026-12-24T07:05:00-08:00",
                           "link": "HTTP://chat.example.com/w"}])
        code, page, _ = run_page(data)
        self.assertEqual(code, 0)
        self.assertIn("Bad scheme", page.text)
        self.assertIn("Uppercase scheme", page.text)
        self.assertNotIn("javascript:alert(1)", page.links)
        self.assertNotIn("HTTP://chat.example.com/w", page.links)
        # No empty row div: the plain items are not tappable rows.
        self.assertNotIn('<div class="row">Bad scheme', page.html)

    def test_week_chat_item_goes_plain_when_chat_link_hidden(self):
        data = with_week([{"agent": "Scout", "text": "In the chat app",
                           "at": "2026-12-24T07:00:00-08:00",
                           "link": CHAT + "/c/w1"}])
        for part in data["parts"]:
            if part["name"] == "Gateway":
                part["ok"] = False           # chat link hidden, like a digest item
        code, page, _ = run_page(data)
        self.assertEqual(code, 0)
        self.assertNotIn(CHAT + "/c/w1", page.links)   # not just the bare host
        self.assertIn("In the chat app", page.text)    # the item still shows
        self.assertIn("1 thing finished", page.text)

    def test_week_approval_item_stays_tappable_when_chat_link_hidden(self):
        # An approval link matches the chat address but is approval, not chat:
        # it stays tappable and marked approval when the chat link is hidden.
        data = with_week([{"agent": "Scout", "text": "Sign off",
                           "at": "2026-12-24T07:00:00-08:00",
                           "link": CHAT + "/c/w1"}])
        data["approval"] = CHAT
        for part in data["parts"]:
            if part["name"] == "Gateway":
                part["ok"] = False
        _, _, page = run_tree(data)
        marked = {href: after for href, _, after in page.links()}
        self.assertEqual(marked.get(CHAT + "/c/w1"), "approval")

    def test_week_obsidian_item_is_tappable_with_its_mark(self):
        data = with_week([{"agent": "Scout", "text": "A note",
                           "at": "2026-12-24T07:00:00-08:00",
                           "link": NOTES}])
        _, _, page = run_tree(data)
        marked = {href: after for href, _, after in page.links()}
        self.assertEqual(marked.get(NOTES), "Obsidian")


if __name__ == "__main__":
    unittest.main()