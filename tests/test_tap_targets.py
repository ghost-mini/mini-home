"""Tests for the tappable list rows on the home screen.

Every waiting and digest item with a link must be easy to tap again:
the whole title row taps up to its label, the row is at least 44px
tall, and the app label sits right after the title, outside the link.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_home_page import example, run

TAPROW = re.compile(r'<li class="taprow"><a href="[^"]+">[^<]+</a><span class="appmark">')


class TestTapTargets(unittest.TestCase):
    def test_every_linked_row_is_a_taprow(self):
        # In the busy data every waiting item and every linked digest
        # item renders as a tap row.
        _, page, _ = run(example("busy"))
        self.assertGreaterEqual(len(TAPROW.findall(page.html)), 8)

    def test_row_with_a_link_has_no_taprow_and_row_without_does(self):
        # A waiting item with no link stays a plain row.
        data = example("busy")
        del data["waiting"][0]["link"]
        _, page, _ = run(data)
        section = page.html[page.html.index("<section id=\"waiting\""):]
        # The list renders oldest first, so find the row by its title.
        at = section.index("Desk lamps compared")
        row = section[section.rindex("<li", 0, at):]
        row = row[:row.index("</li>")]
        self.assertNotIn('class="taprow"', row)
        self.assertIn("Desk lamps compared", row)

    def test_label_sits_outside_the_link(self):
        # The label must come after </a>, never inside it: a label
        # inside the link would be part of what taps open the note.
        _, page, _ = run(example("busy"))
        for match in re.finditer(r'<li class="taprow">.*?</li>', page.html):
            row = match.group(0)
            label = row.index('class="appmark"')
            self.assertLess(row.index("</a>"), label,
                            "a label was found inside its link")

    def test_rows_are_at_least_44px_tall(self):
        _, page, _ = run(example("busy"))
        self.assertIn("min-height:44px", page.html)
        # The tap row itself must not rely on the link alone: the row
        # is flex with its own padding, and the link fills it.
        self.assertRegex(page.html, r'li\.taprow \{[^}]*padding')
        self.assertRegex(page.html, r'li\.taprow > a \{[^}]*min-width:0')

    def test_reload_and_footer_links_are_at_least_44px_too(self):
        _, page, _ = run(example("busy"))
        # The one shared rule gives every link, Reload and footer
        # included, the 44px minimum.
        self.assertRegex(page.html, r'\n\s*a \{[^}]*min-height:44px')


if __name__ == "__main__":
    unittest.main()