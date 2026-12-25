"""Tests for tappable links: every title link in the waiting and digest lists
sits on a row at least 44px tall, with the whole row tappable up to its mark,
which stays right after the title, outside the link. Reload and the footer
link are at least 44px tall too."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run as run_page
from test_link_marks import CHAT, NOTES, Node, base, run as run_tree


def links_with_place(page):
    """(link node, parent node, node right after the link) for every link."""
    found = []

    def walk(node):
        for i, child in enumerate(node.children):
            if isinstance(child, Node):
                if child.tag == "a" and "href" in child.attrs:
                    after = node.children[i + 1] if i + 1 < len(node.children) else None
                    found.append((child, node, after))
                walk(child)
    walk(page.root)
    return found


class TestTapTargets(unittest.TestCase):
    def test_list_links_sit_on_a_row_with_the_mark_outside_the_link(self):
        _, _, page = run_tree(base())   # one waiting note and one digest item, both linked
        tapped = {href: (node, parent, after)
                  for node, parent, after in links_with_place(page)
                  for href in (node.attrs["href"],)
                  if href in (NOTES, CHAT + "/c/m1")}
        self.assertEqual(sorted(tapped), sorted([NOTES, CHAT + "/c/m1"]))
        for node, parent, after in tapped.values():
            self.assertEqual(parent.tag, "div", "the link is not on its own row")
            self.assertIn("row", parent.attrs.get("class", ""), "the row has no styling hook")
            self.assertIsInstance(after, Node, "no mark right after the link")
            self.assertEqual(after.tag, "span")
            self.assertIn("appmark", after.attrs.get("class", ""))
            self.assertNotIn("appmark", node.text(), "the mark leaked inside the link text")

    def test_row_link_fills_the_row_up_to_the_mark(self):
        _, page, _ = run_page(example("calm"))
        css = page.html.split("<style>")[1]
        rules = [m.group(1) for m in re.finditer(r"\.row a[^{]*\{([^}]*)\}", css)]
        self.assertTrue(rules, "no CSS rule for .row a")
        self.assertTrue(any(re.search(r"flex-grow:\s*1|flex:\s*1", rule) for rule in rules),
                        "the row link does not fill the row up to the mark")

    def test_rows_and_reload_and_footer_links_are_44px_tall_in_the_css(self):
        _, page, _ = run_page(example("calm"))
        css = page.html.split("<style>")[1]
        for selector in (".row a", "header a", "footer a"):
            rules = [m.group(1) for m in re.finditer(re.escape(selector) + r"[^{]*\{([^}]*)\}", css)]
            self.assertTrue(rules, "no CSS rule for %s" % selector)
            self.assertTrue(any(re.search(r"min-height:\s*44px", rule) for rule in rules),
                            "%s is not at least 44px tall" % selector)

    def test_plain_titles_without_a_link_keep_the_tighter_spacing(self):
        # Notes with no link stay as plain text: no empty row div anywhere.
        data = example("calm")
        data["waiting"] = [{"title": "Plain note", "from": "Scout",
                            "added": "2026-12-24T08:00:00-08:00", "link": None}]
        data["digest"] = {"posted": "2026-12-24T08:45:00-08:00",
                          "needs": [], "running": [],
                          "done": [{"agent": "Librarian", "text": "Tidy up", "link": None}]}
        _, page, _ = run_page(data)
        self.assertNotIn('<div class="row">', page.html)
        self.assertIn("Plain note", page.text)


if __name__ == "__main__":
    unittest.main()