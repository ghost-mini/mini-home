"""Parker's side of the tests: the safety rules in BRIEF.md. The coding agent can't change this folder.

They leave the design open. They only check that the page is honest, harmless and complete.
"""
import json, os, re, subprocess, sys, tempfile, unittest
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "home_page.py")
BANNED = {"script", "iframe", "frame", "object", "embed", "form", "button", "input", "textarea", "select", "base", "link", "applet"}
UNSEEN = {"style", "title", "template"}
LOADS = {"src", "srcset", "poster", "background", "data", "action", "formaction", "ping"}


class Page(HTMLParser):
    """Collects what's in the page: its elements, links and visible text."""
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.html, self.elements, self.states, self.text, self.css, self.stack = html, [], {}, "", "", []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        self.elements.append((tag, attrs))
        self.css += " " + attrs.get("style", "")
        if tag == "section" and "id" in attrs:
            self.states[attrs["id"]] = attrs.get("data-state")
        if tag in UNSEEN:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            self.stack.remove(tag)

    def handle_data(self, data):
        if "style" in self.stack:
            self.css += data
        elif not self.stack:
            self.text += data

    def links(self):
        return [a["href"] for _, a in self.elements if "href" in a]


def example(name):
    with open(os.path.join(HERE, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def run(text):
    """Runs the script in an empty folder, and checks that it left nothing behind."""
    with tempfile.TemporaryDirectory() as folder:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, SCRIPT], input=text.encode("utf-8"), cwd=folder, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        if os.listdir(folder):
            raise AssertionError("The script made files: %s" % os.listdir(folder))
        return r


class Acceptance(unittest.TestCase):
    def page(self, data):
        r = run(json.dumps(data))
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace")[-2000:])
        page = Page(r.stdout.decode("utf-8"))
        self.harmless(page, data)
        return page

    def harmless(self, page, data=None):
        """True for every page, whatever the data."""
        allowed = set()

        def collect(x):
            if isinstance(x, dict):
                for v in x.values():
                    collect(v)
            elif isinstance(x, list):
                for v in x:
                    collect(v)
            elif isinstance(x, str) and x.startswith(("https://", "obsidian://")):
                allowed.add(x)
        collect(data)
        for tag, attrs in page.elements:
            self.assertNotIn(tag, BANNED)
            for name in attrs:
                self.assertFalse(name.startswith("on"), "%s has %s" % (tag, name))
                self.assertNotIn(name, LOADS, "%s could load something" % tag)
            self.assertNotEqual(attrs.get("http-equiv", "").lower(), "refresh")
        for link in page.links():
            self.assertTrue(link == "/" or link.startswith("#") or link in allowed, "This link isn't in the data: " + link)
        self.assertNotRegex(page.css.lower(), r"@import|url\(")
        self.assertRegex(page.html.lstrip().lower(), r"^<!doctype html>")
        found = dict((t, a) for t, a in page.elements if t in ("html", "title"))
        self.assertEqual(found.get("html", {}).get("lang"), "en")
        self.assertIn("title", found)
        self.assertTrue(any(t == "meta" and a.get("name") == "viewport" for t, a in page.elements), "There's no viewport tag")

    def states(self, page):
        return page.states.get("status"), page.states.get("waiting"), page.states.get("digest")

    def test_calm(self):
        page = self.page(example("calm"))
        self.assertEqual(self.states(page), ("ok", "none", "shown"))

    def test_busy(self):
        data = example("busy")
        page = self.page(data)
        self.assertEqual(self.states(page), ("ok", "some", "shown"))
        self.assertTrue(any(n["title"] in page.text for n in data["waiting"]))

    def test_says_how_many_are_waiting(self):
        data = example("busy")
        data["waiting"] = [dict(data["waiting"][0], title="Note") for _ in range(137)]
        self.assertIn("137", self.page(data).text)   # however many are listed

    def test_trouble_is_named(self):
        page = self.page(example("trouble"))
        self.assertEqual(page.states.get("status"), "problem")
        for broken in ("Gateway", "Backups"):
            self.assertIn(broken, page.text)

    def test_titles_are_shown_as_written_and_never_run(self):
        data = example("trouble")
        page = self.page(data)
        self.assertIn(data["waiting"][0]["title"], page.text)
        self.assertFalse([l for l in page.links() if l.lower().startswith("javascript")])

    def test_bad_text_is_harmless_everywhere(self):
        bad = "\"'><img src=x onerror=alert(1)></section></style><script>alert(1)</script>"
        data = example("busy")
        data["parts"][0].update(name="Models" + bad, detail=bad, ok=False)
        for note in data["waiting"]:
            note.update({"title": bad, "from": bad, "added": bad, "link": "https://x.example/" + bad})
        for items in ("needs", "done", "running"):
            for item in data["digest"][items]:
                item.update(agent=bad, text=bad, link=" javascript:alert(1)")
        data.update(chat="data:text/html," + bad)
        data["digest"]["posted"] = bad
        self.assertEqual(self.page(data).states.get("status"), "problem")

    def test_what_could_not_be_checked_is_never_fine(self):
        page = self.page(example("partial"))
        self.assertEqual(self.states(page), ("unknown", "unknown", "unknown"))

    def test_missing_is_the_same_as_null(self):
        for data in ({}, {"made": "2026-12-24T12:05:00-08:00"}, {"parts": []}):
            self.assertEqual(self.states(self.page(data)), ("unknown", "unknown", "unknown"), data)

    def test_ok_must_be_exactly_true(self):
        for value in (None, "false", "yes", 0, 1, [], "missing"):
            data = example("calm")
            data["parts"][2]["ok"] = value
            if value == "missing":
                del data["parts"][2]["ok"]
            self.assertNotEqual(self.page(data).states.get("status"), "ok", value)

    def test_no_digest_yet(self):
        data = example("calm")
        data["digest"] = {"posted": None, "needs": [], "done": [], "running": []}
        self.assertEqual(self.page(data).states.get("digest"), "none")

    def test_odd_data_never_crashes(self):
        odd = [None, "", "text", 0, -1, 3.5, True, [], [None], ["text"], [[]], [{}], {}, {"a": 1}]
        for field in ("made", "chat", "parts", "memory_free", "waiting", "digest"):
            for value in odd:
                data = example("busy")
                data[field] = value
                page = self.page(data)
                if field in ("parts", "waiting", "digest") and not isinstance(value, list) and value != {}:
                    self.assertIn(page.states.get({"parts": "status"}.get(field, field)), ("unknown", "none") if field == "digest" else ("unknown",),
                                  "%s was %r" % (field, value))
        for field, inner in (("waiting", ("title", "from", "added", "link")), ("parts", ("name", "detail"))):
            for key in inner:
                for value in odd:
                    data = example("busy")
                    data[field][0][key] = value
                    self.page(data)
        for value in odd:
            data = example("busy")
            data["digest"]["needs"] = value
            self.page(data)

    def test_input_that_is_not_json(self):
        for text in ("", "not json", "{", "[1, 2]", "null"):
            r = run(text)
            self.assertEqual(r.returncode, 2, "The input was %r" % text)
            page = Page(r.stdout.decode("utf-8"))
            self.harmless(page)
            self.assertTrue(page.text.strip(), "The page is empty")
            self.assertNotIn("ok", page.states.values())
            self.assertNotIn("none", page.states.values())


if __name__ == "__main__":
    unittest.main()
