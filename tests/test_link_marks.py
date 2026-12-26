"""Tests for issue 9: a quiet mark naming the app after every tappable link.

They run home_page.py on made-up data and check the finished page, never
its inner functions. All data here is invented for the tests.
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

CHAT = "https://chat.example.com"
APPROVE = "https://approve.example.com:8443"
NOTES = "obsidian://open?vault=Example"


def base(**changes):
    """Made-up facts with one chat link, one note link and one digest link."""
    data = {
        "made": "2026-12-24T09:10:00-08:00",
        "chat": CHAT,
        "parts": [
            {"name": "Local models", "ok": True, "detail": ""},
            {"name": "Gateway", "ok": True, "detail": ""},
            {"name": "Chat app", "ok": True, "detail": ""},
        ],
        "memory_free": 17,
        "waiting": [{"title": "A waiting note", "from": "Scout",
                     "added": "2026-12-24T08:00:00-08:00", "link": NOTES}],
        "digest": {"posted": "2026-12-24T08:45:00-08:00",
                   "needs": [{"agent": "Scout", "text": "Review the plan",
                              "link": CHAT + "/c/m1"}],
                   "done": [], "running": []},
    }
    data.update(changes)
    return data


class Node(object):
    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []   # Node or str

    def text(self):
        out = []
        for child in self.children:
            out.append(child if isinstance(child, str) else child.text())
        return "".join(out)


class Page(HTMLParser):
    """A tiny tree of the page, so tests can ask what sits after each link."""
    VOID = {"meta", "br", "hr", "img", "input", "link"}

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", [])
        self.stack = [self.root]
        self.skip = 0
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "title"):
            self.skip += 1
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        if tag in ("style", "title"):
            self.skip -= 1
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if not self.skip:
            self.stack[-1].children.append(data)

    def links(self):
        """(href, link text, text of the element right after the link)."""
        found = []

        def walk(node):
            for i, child in enumerate(node.children):
                if isinstance(child, Node):
                    if child.tag == "a" and "href" in child.attrs:
                        after = node.children[i + 1] if i + 1 < len(node.children) else None
                        after_text = None
                        if isinstance(after, Node):
                            after_text = after.text()
                        found.append((child.attrs["href"], child.text(), after_text))
                    walk(child)
        walk(self.root)
        return found


def run(data):
    """Runs the script on data (a dict or string) and returns (code, page text, Page)."""
    if not isinstance(data, str):
        data = json.dumps(data)
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, SCRIPT], input=data.encode("utf-8"),
                           cwd=folder, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=30)
    page = Page(r.stdout.decode("utf-8"))
    return r.returncode, page.root.text(), page


MARKS = {"chat", "Obsidian", "approval", "web"}


class LinkMarks(unittest.TestCase):
    def mark_after(self, page, href):
        """The quiet word after the first link with this href, or None."""
        for link_href, _, after in page.links():
            if link_href == href:
                return after
        self.fail("no link to %s on the page" % href)

    def test_chat_link_is_marked_chat(self):
        code, _, page = run(base())
        self.assertEqual(code, 0)
        self.assertEqual(self.mark_after(page, CHAT + "/c/m1"), "chat")

    def test_obsidian_note_is_marked_obsidian(self):
        _, _, page = run(base())
        self.assertEqual(self.mark_after(page, NOTES), "Obsidian")

    def test_approval_link_is_marked_approval(self):
        _, _, page = run(base(approval=APPROVE,
                              waiting=[{"title": "Sign off", "from": "Scout",
                                        "added": "2026-12-24T08:00:00-08:00",
                                        "link": APPROVE}]))
        self.assertEqual(self.mark_after(page, APPROVE), "approval")

    def test_other_https_link_is_marked_web(self):
        data = base()
        data["waiting"][0]["link"] = "https://elsewhere.example.com/page"
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, "https://elsewhere.example.com/page"), "web")

    def test_approval_link_in_digest_is_marked_approval(self):
        data = base(approval=APPROVE)
        data["digest"]["needs"][0]["link"] = APPROVE + "/queue?tab=1"
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, APPROVE + "/queue?tab=1"), "approval")

    def test_path_and_query_do_not_change_the_mark(self):
        data = base()
        data["digest"]["needs"][0]["link"] = CHAT + "/c/m9?x=1&y=2#z"
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, CHAT + "/c/m9?x=1&y=2#z"), "chat")

    def test_case_and_default_port_do_not_change_the_mark(self):
        # Uppercase host and an explicit default port are still the chat app.
        data = base()
        data["digest"]["needs"][0]["link"] = "https://Chat.Example.COM:443/anywhere"
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, "https://Chat.Example.COM:443/anywhere"), "chat")

    def test_approval_wins_when_it_matches_the_chat_address(self):
        _, _, page = run(base(approval=CHAT))
        self.assertEqual(self.mark_after(page, CHAT + "/c/m1"), "approval")

    def test_same_host_different_port_told_apart(self):
        data = base(approval="https://chat.example.com:8443")
        data["digest"]["needs"] = [
            {"agent": None, "text": "One", "link": "https://chat.example.com:8443/x"},
            {"agent": None, "text": "Two", "link": CHAT + "/y"},
        ]
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, "https://chat.example.com:8443/x"), "approval")
        self.assertEqual(self.mark_after(page, CHAT + "/y"), "chat")

    def test_reload_and_footer_links_have_no_mark(self):
        _, _, page = run(base())
        after = {href: mark for href, _, mark in page.links()}
        self.assertIsNone(after.get("/"))                       # the Reload link
        self.assertIsNone(after.get(CHAT))                      # the footer link

    def test_link_text_never_contains_the_mark(self):
        _, _, page = run(base())
        for href, text, _ in page.links():
            self.assertNotIn(text.strip(), MARKS)
        self.assertIn("Review the plan", [text for _, text, _ in page.links()])

    def test_unsafe_link_gets_no_mark(self):
        data = base()
        data["waiting"][0]["link"] = "javascript:alert(1)"
        data["digest"]["needs"][0]["link"] = "HTTP://chat.example.com/x"  # uppercase: not tappable
        _, _, page = run(data)
        hrefs = [href for href, _, _ in page.links()]
        self.assertNotIn("javascript:alert(1)", hrefs)
        self.assertNotIn("HTTP://chat.example.com/x", hrefs)
        # Neither unsafe address shows up with a quiet word anywhere on the page.
        _, text, _ = run(data)
        self.assertNotIn("javascript", text)
        self.assertNotIn("HTTP://", text)

    def test_missing_and_null_approval_are_the_same_page(self):
        _, text1, p1 = run(base())
        _, text2, p2 = run(base(approval=None))
        self.assertEqual(text1, text2)
        self.assertEqual([h for h, _, _ in p1.links()], [h for h, _, _ in p2.links()])

    def test_recognition_only_never_changes_links(self):
        _, _, without = run(base())
        _, _, with_field = run(base(approval=APPROVE))
        self.assertEqual([h for h, _, _ in without.links()],
                         [h for h, _, _ in with_field.links()])

    def test_every_tappable_link_carries_a_mark(self):
        _, _, page = run(base(approval=APPROVE))
        data_hrefs = {CHAT + "/c/m1", NOTES, APPROVE}
        for href, _, after in page.links():
            if href in data_hrefs:
                self.assertIn(after, MARKS, href)

    def test_approval_link_survives_when_chat_is_down(self):
        # Approval matches chat's address and the chat app is not allowed,
        # so the digest link is an approval link: it stays tappable, marked approval.
        data = base(approval=CHAT)
        for part in data["parts"]:
            if part["name"] == "Local models":
                part["ok"] = False
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, CHAT + "/c/m1"), "approval")

    def test_uppercase_scheme_chat_link_is_recognised(self):
        # A scheme written in capitals is still the chat app (the glossary
        # compares schemes case-insensitively), so the link stays tappable
        # and marked chat.
        data = base()
        data["digest"]["needs"][0]["link"] = "HTTPS://chat.example.com/c/m5"
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, "HTTPS://chat.example.com/c/m5"), "chat")

    def test_uppercase_scheme_approval_link_is_recognised(self):
        data = base(approval="HTTPS://chat.example.com")
        data["digest"]["needs"][0]["link"] = "HTTPS://chat.example.com/x"
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, "HTTPS://chat.example.com/x"), "approval")

    def test_uppercase_scheme_chat_field_hides_chat_links_consistently(self):
        # With an uppercase-scheme chat address and the chat app not allowed,
        # a week item at the chat address is plain text, like the footer.
        data = base(chat="HTTPS://chat.example.com")
        for part in data["parts"]:
            if part["name"] == "Local models":
                part["ok"] = False
        data["week"] = {"done": [{"agent": "Scout", "text": "Fix it",
                                  "link": "https://chat.example.com/c/1"}],
                        "unchecked": []}
        _, _, page = run(data)
        hrefs = [href for href, _, _ in page.links()]
        self.assertNotIn("https://chat.example.com/c/1", hrefs)

    def test_uppercase_scheme_chat_field_shows_footer_when_all_fine(self):
        # An uppercase-scheme chat address is a safe link: the footer shows.
        data = base(chat="HTTPS://chat.example.com")
        _, _, page = run(data)
        hrefs = [href for href, _, _ in page.links()]
        self.assertIn("HTTPS://chat.example.com", hrefs)

    def test_broken_port_is_not_the_default_port(self):
        # A typo'd port is not the same place as the chat app, so no chat mark.
        data = base()
        data["digest"]["needs"][0]["link"] = "https://chat.example.com:abc/x"
        _, _, page = run(data)
        self.assertEqual(self.mark_after(page, "https://chat.example.com:abc/x"), "web")


if __name__ == "__main__":
    unittest.main()
