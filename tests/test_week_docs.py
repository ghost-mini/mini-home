"""Tests that the week section's docs say what the page and the spec say.

The ADR must credit Parker's addition to the issue it was actually made
on (issue #16's comment, per spec.md), and the glossary's week-state
table must match what home_page.py renders.
"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8-sig") as fh:
        return fh.read()


class TestWeekDocs(unittest.TestCase):
    def test_adr_credits_parkers_addition_to_issue_16(self):
        adr = read("docs", "adr", "0002-week-section-states.md")
        self.assertIn("Parker's addition in issue #16", adr)
        self.assertNotIn("issue #17", adr)   # issue 17 is the ticket, not the comment

    def test_glossary_week_table_matches_the_rendered_states(self):
        glossary = read("GLOSSARY.md")
        rows = {line.split("|")[1].strip(): line
                for line in glossary.splitlines()
                if line.startswith("| **")}
        # shown needs every source answered, not just a showable item
        self.assertIn("every source answered", rows["**shown**"])
        # unknown covers a source that didn't answer or can't be named
        self.assertIn("didn't answer", rows["**unknown**"])


    def test_glossary_no_agent_covers_every_unnamable_agent(self):
        # The code groups a week item under "(no agent)" when its agent is
        # missing, null, empty, whitespace-only or not a string; the glossary
        # must say the same.
        glossary = read("GLOSSARY.md")
        section = glossary.split("## (no agent)")[1].split("\n## ")[0]
        self.assertIn("empty", section)
        self.assertIn("whitespace", section)
        self.assertIn("not text", section)

    def test_adr_said_shown_needs_every_source_answered(self):
        # Decision 1 in the ADR must match the code and the glossary:
        # shown needs every source answered, not just a showable item.
        adr = read("docs", "adr", "0002-week-section-states.md")
        decision = " ".join(adr.split("1. **`shown`**")[1].split("2. **`none`**")[0].split())
        self.assertIn("every source answered", decision)


if __name__ == "__main__":
    unittest.main()
