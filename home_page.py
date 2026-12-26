#!/usr/bin/env python3
"""The Mini's home screen.

Reads a JSON file of facts on stdin and prints one complete HTML page on
stdout. It only shows things; it never changes, approves, sends or starts
anything. Standard library only, no network, writes no files.

    python3 home_page.py < data.json > page.html
"""

import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta
from html import escape
from urllib.parse import urlsplit

# Plain-words impact sentences, shown only for parts that are broken.
# If a part is renamed here, it quietly loses its impact line.
IMPACT = {
    "Local models": "The chat app and all agents can't answer.",
    "Gateway": "The chat app and all agents can't answer.",
    "Chat app": "You can't reach the agents, and digests can't be posted.",
    "Vault connection": "Agents can't read or save notes. Your notes still work in Obsidian.",
    "Web search": "Scout can't search the web.",
    "Backups": "Recent changes may not be backed up.",
}

# Lone surrogates can hide in any text field and crash the page; replace them.
LONE_SURROGATE = re.compile("[\ud800-\udfff]")

# The chat link needs these parts present and fine (ok exactly true).
CHAT_PARTS = ("Chat app", "Gateway", "Local models")

CSS = """
:root { --fg:#1b1b18; --bg:#fbfaf6; --muted:#6f6d64; --line:#e4e1d8;
        --good:#2e7d32; --bad:#b3261e; --warn:#8a6d1a; }
@media (prefers-color-scheme: dark) {
  :root { --fg:#e9e7e0; --bg:#161513; --muted:#9b988e; --line:#34322c;
          --good:#7fc47f; --bad:#e08484; --warn:#cbb26a; } }
* { box-sizing: border-box; }
html { overflow-x: hidden; }
body { margin:0 auto; max-width: 32rem; padding: 1rem 1.25rem 3rem;
       font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
       font-size: 1.0625rem; line-height: 1.55; color: var(--fg); background: var(--bg);
       overflow-wrap: anywhere; }
header { display:flex; justify-content:space-between; align-items:baseline;
         gap:1rem; color:var(--muted); font-size:.9rem; border-bottom:1px solid var(--line);
         padding-bottom:.5rem; margin-bottom:1rem; }
header a { color:var(--muted); }
a, summary { color:var(--fg); text-decoration-color:var(--muted); }
a { display:inline; padding-block:.6rem; }
/* Tappable rows: the title link fills its row up to the mark, 44px tall at
   least; the mark sits right after it, outside the link. Reload and the
   footer link get the same height. */
.row { display:flex; align-items:center; }
.row a { display:flex; align-items:center; flex-grow:1; min-height:44px; }  /* fill the row up to the mark */
header a, footer a { display:flex; align-items:center; min-height:44px; }
summary { display:flex; align-items:center; min-height:44px; }
h1 { font-size:1.2rem; margin:0; }
h2 { font-size:.85rem; text-transform:uppercase; letter-spacing:.06em;
     color:var(--muted); margin:1.6rem 0 .4rem; }
h3 { font-size:.95rem; margin:1rem 0 .2rem; }
section p { margin:.4rem 0; }
ul { list-style:none; margin:.4rem 0; padding:0; }
li { padding:.45rem 0; border-bottom:1px solid var(--line); }
li:last-child { border-bottom:none; }
.note { color:var(--warn); font-size:.9rem; }
.meta { color:var(--muted); font-size:.85rem; }
/* The one line at the top, and the quiet mark on a waiting note older than
   a week: a thin edge, nothing loud. */
.summary { font-weight:600; margin:0 0 .2rem; }
li.old { border-left:2px solid var(--warn); padding-left:.6rem; }
.appmark { color:var(--muted); font-size:.85rem; margin-left:.45rem; font-weight:400;
           flex-shrink:0; }   /* never squeezed in the tappable row */
.stale { color:var(--muted); }
/* The quiet line about sources that didn't answer: muted, nothing loud. */
.quiet { color:var(--muted); }
.dot { color:var(--good); }
.mark-bad { color:var(--bad); font-weight:600; }
.mark-unknown { color:var(--warn); font-weight:600; }
.bad { color:var(--bad); font-weight:700; }
.detail { display:block; }
details { margin:.4rem 0; }
summary { cursor:pointer; color:var(--muted); font-size:.95rem; list-style:none; }
summary::-webkit-details-marker { display:none; }
summary::before { content:"\\203A"; display:inline-block; margin-right:.45rem;
                  transform:rotate(0deg); transition:transform .15s ease; }
details[open] summary::before { transform:rotate(90deg); }
summary.calm { color:var(--fg); }
.tick { color:var(--good); font-weight:700; margin-right:.35rem; }
footer { margin-top:2rem; border-top:1px solid var(--line); padding-top:.5rem; }
"""


def esc(text):
    return escape(LONE_SURROGATE.sub("\ufffd", str(text)), quote=True)


def part_name(part):
    """The name as text, or None when missing or not text."""
    name = part.get("name")
    return name if isinstance(name, str) and name.strip() else None


def parse_time(value):
    """ISO 8601 with the Mini's own zone, parsed as wall time. None if unreadable."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    return moment  # keeps its zone when the facts give one


def span(from_time, to_time):
    """to - from, falling back to wall times when one side has no zone."""
    if (from_time.tzinfo is None) != (to_time.tzinfo is None):
        from_time, to_time = from_time.replace(tzinfo=None), to_time.replace(tzinfo=None)
    return to_time - from_time


def fmt_when(moment):
    """'Thu 9:10 AM', the day and time as the facts give them."""
    hour = moment.hour % 12 or 12
    return "%s %d:%02d %s" % (moment.strftime("%a"), hour, moment.minute,
                              "AM" if moment.hour < 12 else "PM")


def fmt_date(moment):
    return "%s %d" % (moment.strftime("%b"), moment.day)


def age_word(delta):
    seconds = delta.total_seconds()
    if seconds < 0:
        seconds = 0
    if seconds < 60:
        return "just now"
    minutes = int(seconds // 60)
    if minutes < 60:
        return "%d minute%s ago" % (minutes, "" if minutes == 1 else "s")
    hours = int(seconds // 3600)
    if hours < 24:
        return "%d hour%s ago" % (hours, "" if hours == 1 else "s")
    days = int(seconds // 86400)
    return "%d day%s ago" % (days, "" if days == 1 else "s")


def safe_link(value):
    """Only links that are in the data and start with https:// or obsidian://
    are links. Schemes are written in capitals as often as not, so the
    prefix is matched case-insensitively, the way the app marks are."""
    if not isinstance(value, str):
        return False
    low = value.lower()
    return low.startswith("https://") or low.startswith("obsidian://")


def same_place(link, chat):
    """True when scheme, host and port of two addresses all match."""
    try:
        one, two = urlsplit(link), urlsplit(chat)
        def port(part):
            number = part.port   # a malformed port raises ValueError, caught below
            if number is None:
                number = 443 if part.scheme.lower() == "https" else (80 if part.scheme.lower() == "http" else None)
            return number
        return (one.scheme.lower() == two.scheme.lower()
                and one.hostname == two.hostname
                and port(one) == port(two))
    except (ValueError, TypeError):
        return False


def approval_link(link, data):
    """True when the address matches the approval field (recognition only)."""
    approval = data.get("approval")
    return bool(isinstance(approval, str) and approval) and same_place(link, approval)


def link_mark(link, data):
    """The quiet word naming the app a link opens, from scheme, host and port only.

    Path and query are ignored. The approval address is recognition only: it never
    builds or changes a link, and when it matches the same address as chat, the
    approval word wins.
    """
    if link.lower().startswith("obsidian://"):
        return "Obsidian"
    if approval_link(link, data):
        return "approval"
    chat = data.get("chat")
    if isinstance(chat, str) and chat and same_place(link, chat):
        return "chat"
    return "web"


def marked_link(link, shown_text, data):
    """A tappable link with its quiet mark after it, outside the link text."""
    return '<a href="%s">%s</a><span class="appmark">%s</span>' % (
        esc(link), shown_text, link_mark(link, data))


def tappable_row(markup):
    """A link on its own row, so the whole row up to the mark is tappable."""
    return '<div class="row">%s</div>' % markup


def item_link_body(shown_text, link, data, show_chat_link):
    """The shown markup for a list item: a tappable marked link when the
    data link is safe, and not hidden as a chat-app link while the chat
    link is hidden (approval links stay tappable then). Otherwise the text
    is plain. Returns (markup, tappable)."""
    chat = data.get("chat") if safe_link(data.get("chat")) else None
    hidden = bool(chat and safe_link(link) and same_place(link, chat)
                  and not show_chat_link and not approval_link(link, data))
    if safe_link(link) and not hidden:
        return marked_link(link, shown_text, data), True
    return shown_text, False


def chat_allowed(data):
    """The chat link needs Chat app, Gateway and Local models all present and fine."""
    parts = data.get("parts")
    if not isinstance(parts, list):
        return False
    for name in CHAT_PARTS:
        found = False
        for part in parts:
            if isinstance(part, dict) and part.get("name") == name and part.get("ok") is True:
                found = True
                break
        if not found:
            return False
    return True


def status_frag(parts):
    """How the parts that aren't fine and those that couldn't be checked are
    named, in the summary line's words; empty when every part is fine."""
    broken, unknown = [], []
    for part in parts:
        if not isinstance(part, dict):
            unknown.append("(unreadable part)")
            continue
        name = part_name(part) or "(unnamed part)"
        ok = part.get("ok")
        if ok is False:
            broken.append(name)
        elif ok is not True:
            unknown.append(name)
    if not broken:
        return ("Couldn't check: " + ", ".join(unknown)) if unknown else ""
    frag = "Not fine: " + ", ".join(broken)
    if unknown:
        frag += "; couldn't check: " + ", ".join(unknown)
    return frag


def oldest_wait_phrase(data):
    """", the oldest for 10 days", counted from the notes' own times and the
    collection time; empty when the age can't be worked out or is under a
    minute, so the line never claims an age that isn't known."""
    made = parse_time(data.get("made"))
    waiting = data.get("waiting")
    if not made or not isinstance(waiting, list):
        return ""
    oldest = None
    for note in waiting:
        added = parse_time(note.get("added")) if isinstance(note, dict) else None
        if not added:
            continue
        delta = span(added, made)
        if oldest is None or delta > oldest:
            oldest = delta
    if oldest is None:
        return ""
    phrase = age_word(oldest)
    if phrase == "just now":
        return ""
    return ", the oldest for " + phrase[:-len(" ago")]


def summary_text(data, states):
    """The one line at the very top, answering the three questions from the
    same facts the sections use — nothing new is fetched or invented."""
    status, wstate, dstate = states
    parts = data.get("parts") if isinstance(data.get("parts"), list) else []
    if not parts:
        frag = "Couldn't check the parts."
    elif status == "ok":
        frag = "All %d part%s running" % (len(parts), "" if len(parts) == 1 else "s")
    else:
        frag = status_frag(parts)

    if wstate == "unknown":
        frag += " · Waiting: couldn't check"
    elif wstate == "none":
        frag += " · Nothing waiting"
    else:
        waiting = data.get("waiting")
        frag += " · %d note%s waiting" % (len(waiting), "" if len(waiting) == 1 else "s")
        frag += oldest_wait_phrase(data)

    digest = data.get("digest")
    if dstate == "unknown" or not isinstance(digest, dict):
        frag += " · Digest: couldn't check"
    elif dstate == "none":
        frag += " · No digest yet"
    else:
        frag += " · Digest"
        posted_at = parse_time(digest.get("posted"))
        if posted_at:
            frag += " " + fmt_when(posted_at)
        else:
            frag += ": couldn't check when it was posted"
    return frag


def section_state(data):
    """(status, waiting, digest) states."""
    parts = data.get("parts")
    if isinstance(parts, list) and parts:
        oks = [p.get("ok") if isinstance(p, dict) else None for p in parts]
        if any(ok is False for ok in oks):
            status = "problem"
        elif any(ok is not True for ok in oks):
            status = "unknown"
        else:
            status = "ok"
    else:
        status = "unknown"

    waiting = data.get("waiting")
    if not isinstance(waiting, list):
        wstate = "unknown"
    elif waiting:
        wstate = "some"
    else:
        wstate = "none"

    digest = data.get("digest")
    if not isinstance(digest, dict):
        dstate = "unknown"
    else:
        lists = [digest.get(key) for key in ("needs", "done", "running")]
        if any(not isinstance(item, list) for item in lists):
            dstate = "unknown"
        elif any(lists) or (isinstance(digest.get("posted"), str) and digest.get("posted").strip()):
            dstate = "shown"
        else:
            dstate = "none"
    return status, wstate, dstate


def render_status(data, state):
    parts = data.get("parts") if isinstance(data.get("parts"), list) else []
    bits = []
    if state == "ok":
        dots = "".join('<li><span class="dot">&#9679;</span>&nbsp;%s</li>' % esc(part_name(part) or "(unnamed part)")
                       for part in parts if isinstance(part, dict))
        bits.append('<details><summary class="calm"><span class="tick">&#10003;</span>'
                    'All %d part%s running</summary><ul>%s</ul></details>'
                    % (len(parts), "" if len(parts) == 1 else "s", dots))
    else:
        if not parts:
            bits.append('<p>Couldn\'t check the parts.</p>')
        broken, unknown, fine = [], [], 0
        shown_impacts = set()
        for part in parts:
            if not isinstance(part, dict):
                unknown.append('<li class="unknown"><span class="mark-unknown">?</span> '
                               '(unreadable part) &mdash; couldn\'t check</li>')
                continue
            name = part_name(part)
            shown = esc(name) if name else esc("(unnamed part)")
            if part.get("ok") is False:
                line = '<li><span class="mark-bad">&#10005;</span> <strong class="bad">%s</strong>' % shown
                detail = part.get("detail")
                if isinstance(detail, str) and detail.strip():
                    line += '<span class="detail">%s</span>' % esc(detail)
                # The impact sentence sits under its part; shared ones show once.
                if name and name in IMPACT and IMPACT[name] not in shown_impacts:
                    shown_impacts.add(IMPACT[name])
                    line += '<span class="detail note">%s</span>' % esc(IMPACT[name])
                broken.append(line + "</li>")
            elif part.get("ok") is True:
                fine += 1
            else:
                unknown.append('<li class="unknown"><span class="mark-unknown">?</span> %s '
                               '&mdash; couldn\'t check</li>' % shown)
        if broken or unknown:
            # Listed openly under Status, not folded: a part that's broken or
            # couldn't be checked is the first thing to see.
            bits.append("<ul>%s</ul>" % "".join(broken + unknown))
        if fine:
            bits.append('<details><summary>%d other part%s running</summary><ul>%s</ul></details>'
                        % (fine, "" if fine == 1 else "s",
                           "".join('<li><span class="dot">&#9679;</span>&nbsp;%s</li>'
                                   % esc(part_name(p) or "(unnamed part)")
                                   for p in parts if isinstance(p, dict) and p.get("ok") is True)))
    memory = data.get("memory_free")
    if (isinstance(memory, (int, float)) and not isinstance(memory, bool)
            and -float("inf") < memory < float("inf")):   # NaN and infinities are not a number
        if memory < 10:
            bits.append('<p class="note">Only %s%% of memory is free.</p>' % esc(memory))
    elif memory is not None:
        bits.append('<p class="note">Couldn\'t check memory.</p>')
    return bits


def render_waiting(data, state):
    waiting = data.get("waiting")
    if state == "unknown" or not isinstance(waiting, list):
        return ["<p>Couldn't check what's waiting.</p>"]
    if not waiting:
        return ["<p>Nothing is waiting for your review.</p>"]

    made = parse_time(data.get("made"))

    def age_of(note):
        added = parse_time(note.get("added")) if isinstance(note, dict) else None
        if not (made and added):
            return None
        return age_word(span(added, made))

    def is_old(note):
        """Older than a week, counted from the collection time like every
        other age; without both times the age can't be counted, so no mark."""
        added = parse_time(note.get("added")) if isinstance(note, dict) else None
        return bool(made and added and span(added, made) > timedelta(days=7))

    def note_line(note):
        if not isinstance(note, dict):
            return '<li><span class="meta">(couldn\'t read)</span></li>'
        title = note.get("title")
        row = False
        if isinstance(title, str) and title.strip():
            shown = esc(title)
            if safe_link(note.get("link")):
                shown = marked_link(note["link"], shown, data)
                row = True
        else:
            shown = '<span class="meta">(no title)</span>'
            if safe_link(note.get("link")):
                shown = marked_link(note["link"], shown, data)
                row = True
        meta = []
        age = age_of(note)
        if age:
            meta.append(esc(age))
        line = '<li%s>%s' % (' class="old"' if is_old(note) else "",
                             tappable_row(shown) if row else shown)
        if meta:
            line += '<div class="meta">%s</div>' % " &middot; ".join(meta)
        return line + "</li>"

    # Oldest waiting first; notes without a readable time sort last.
    def order(note):
        added = parse_time(note.get("added")) if isinstance(note, dict) else None
        if not added:
            return (1, 0.0)
        if made:
            return (0, span(made, added).total_seconds())   # added - made, oldest first
        return (0, added.replace(tzinfo=None).timestamp())

    # Notes grouped by the agent that wrote them; the group whose oldest note
    # is oldest comes first, and notes with no readable writer group last.
    groups = {}
    for note in waiting:
        writer = note.get("from") if isinstance(note, dict) else None
        if not (isinstance(writer, str) and writer.strip()):
            key = None
        else:
            # The same agent written with another Unicode form, stray space
            # inside the name or another case is one writer: names are
            # compared after stripping, one space between words, NFC and
            # casefold; the heading shows the first spelling as written.
            text = unicodedata.normalize("NFC", writer.strip())
            shown_name = " ".join(text.split())
            key = shown_name.casefold()
        entry = groups.setdefault(key, [shown_name if key else None, []])
        entry[1].append(note)

    def group_order(item):
        key, entry = item
        return (min(order(n) for n in entry[1]), 0 if key else 1)

    bits = ['<details><summary class="calm">%d note%s waiting for your review.</summary>'
            % (len(waiting), "" if len(waiting) == 1 else "s")]
    for key, entry in sorted(groups.items(), key=group_order):
        writer = entry[0]
        heading = esc(writer) if writer else "(no writer)"
        bits.append("<h3>%s</h3><ul>%s</ul>"
                    % (heading, "".join(note_line(n) for n in sorted(entry[1], key=order))))
    bits.append("</details>")
    return bits


def render_digest(data, state):
    digest = data.get("digest")
    if state == "unknown" or not isinstance(digest, dict):
        return ["<p>Couldn't check the digest.</p>"]
    if state == "none":
        return ["<p>There hasn't been a digest yet.</p>"]

    made = parse_time(data.get("made"))
    posted = digest.get("posted")
    posted_at = parse_time(posted)
    bits = []
    if posted_at:
        line, quiet = fmt_when(posted_at), False
        if made:
            age = span(posted_at, made)
            if age > timedelta(days=1):
                quiet = True  # digests are skipped when nothing is new, so no warning
            if age > timedelta(days=6):
                line += ", " + fmt_date(posted_at)
        bits.append('<p%s>%s</p>' % (' class="stale"' if quiet else "", esc(line)))
    elif isinstance(posted, str) and posted.strip():
        bits.append('<p>Couldn\'t check when the digest was posted.</p>')

    show_chat_link = chat_allowed(data) and safe_link(data.get("chat"))
    for key, label in (("needs", "Needs you"), ("done", "Done"), ("running", "Running when posted")):
        items = digest.get(key)
        if not isinstance(items, list) or not items:
            continue
        rows = []
        for item in items:
            if not isinstance(item, dict):
                continue
            text = item.get("text")
            if not (isinstance(text, str) and text.strip()):
                text = "(no text)"
            shown, row = item_link_body(esc(text), item.get("link"), data, show_chat_link)
            line = "<li>%s" % (tappable_row(shown) if row else shown)
            agent = item.get("agent")
            if isinstance(agent, str) and agent.strip():
                line += '<div class="meta">%s</div>' % esc(agent)
            rows.append(line + "</li>")
        if key == "needs":
            if rows:   # every item unreadable is no list to show, not an empty heading
                bits.append("<h3>%s</h3><ul>%s</ul>" % (label, "".join(rows)))
        elif rows:   # Done and Running fold to their count; Needs you stays open.
            # The count is the rows actually shown, never the raw list length.
            bits.append('<details><summary>%s (%d)</summary><ul>%s</ul></details>'
                        % (label, len(rows), "".join(rows)))
    return bits


def week_state(data):
    """The week section's state: shown, none or unknown.

    Missing is never "nothing": unknown unless the week came in whole —
    every source answered (`unchecked` a real empty list) and `done` a real
    empty list is the only path to none; any finished item that can be shown
    is shown, but the page errs toward "couldn't check everything", so any
    source unchecked or unknown makes the state unknown too.
    """
    week = data.get("week")
    if not isinstance(week, dict):
        return "unknown"
    done = week.get("done")
    if not isinstance(done, list):
        return "unknown"        # a missing or null done never means "nothing finished"
    unchecked = week.get("unchecked")
    answered = isinstance(unchecked, list) and not unchecked
    if not done:
        # A real empty list says "nothing finished" only when every source answered.
        return "none" if answered else "unknown"
    if any(isinstance(item, dict) for item in done):
        return "shown" if answered else "unknown"
    return "unknown"            # items came in but none of them can be shown


def week_unchecked(week):
    """The sources listed as not answered, as written; [] when the list is
    empty, None when the page can't tell which sources answered."""
    unchecked = week.get("unchecked")
    if not isinstance(unchecked, list):
        return None
    # Names are stripped and de-duplicated (case-insensitively), keeping the
    # first spelling: " Squad " and "Squad" are one source, not two.
    names, seen = [], set()
    for s in unchecked:
        if isinstance(s, str) and s.strip():
            name = s.strip()
            if name.casefold() not in seen:
                seen.add(name.casefold())
                names.append(name)
    if unchecked and not names:
        # A list with nothing nameable in it: we can't name a source.
        return None
    return names


def quiet_line(names, partial=False):
    """The quiet, always-visible line about sources that didn't answer.
    None when every source answered; "Couldn't check this week" when the
    page can't name a source. When finished things are listed (partial),
    the line says they may be missing instead of "Couldn't check this
    week", joining the names with "and"."""
    if names is not None and not names:
        return None                       # every source answered
    if names:
        if partial:
            joined = (names[0] if len(names) == 1 else
                      ", ".join(names[:-1]) + " and " + names[-1])
            return ('<p class="quiet">%s didn\'t answer, so some things '
                    "may be missing</p>" % esc(joined))
        return ('<p class="quiet">Couldn\'t check this week &mdash; %s '
                "didn't answer</p>" % esc(", ".join(names)))
    return '<p class="quiet">Couldn\'t check this week</p>'


def render_week(data, state):
    if state == "none":
        return ["<p>Nothing finished in the last 7 days</p>"]
    # Anything that can be shown is shown, even when a source didn't answer;
    # only when nothing can be shown does one line say it.
    week = data.get("week")
    done = week.get("done") if isinstance(week, dict) else None
    if not (isinstance(done, list) and any(isinstance(item, dict) for item in done)):
        names = week_unchecked(week) if isinstance(week, dict) else None
        quiet = quiet_line(names)
        # Same muted styling as the other "Couldn't check this week" lines.
        return [quiet or '<p class="quiet">Couldn\'t check this week</p>']

    made = parse_time(data.get("made"))

    def item_age(item):
        """The item's age from its own time against the collection time,
        parsed and worded like every other age on the page. None when either
        time is missing or unreadable, so the item shows no time."""
        at = parse_time(item.get("at"))
        if not (made and at):
            return None
        return age_word(span(at, made))

    show_chat_link = chat_allowed(data) and safe_link(data.get("chat"))

    def item_line(item):
        text = item.get("text")
        if isinstance(text, str) and text.strip():
            body = esc(text)
        else:
            body = '<span class="meta">(no text)</span>'
        # Links work like the rest of the page: same marks, same tap area,
        # same safety rules, and plain text when the chat link is hidden
        # and the item points at the chat app.
        body, row = item_link_body(body, item.get("link"), data, show_chat_link)
        line = "<li>%s" % (tappable_row(body) if row else body)
        age = item_age(item)
        if age:
            line += '<div class="meta">%s</div>' % esc(age)
        return line + "</li>"

    def item_order(item):
        """Items keep the order they arrive in (the data arrives newest
        first); ones with a missing or unreadable time sit last in the
        group. The sort is stable, so it never reorders the readable ones."""
        return 0 if parse_time(item.get("at")) else 1

    # Items grouped by the agent that finished them, matched the way the
    # waiting notes match their writers: strip, one space between words,
    # NFC and casefold. The heading shows the first spelling as written.
    # Groups keep the order their agents first appear in the data (the
    # data arrives newest first, so that is newest group first), and the
    # unnamed group goes last.
    groups = {}          # key -> [first spelling or None, items]
    for item in data.get("week", {}).get("done") or []:
        if not isinstance(item, dict):
            continue
        agent = item.get("agent")
        if isinstance(agent, str) and agent.strip():
            shown_name = " ".join(unicodedata.normalize("NFC", agent.strip()).split())
            key = shown_name.casefold()
        else:
            key, shown_name = None, None
        groups.setdefault(key, [shown_name, []])[1].append(item)

    n = sum(len(entry[1]) for entry in groups.values())
    # the count is the items that can be shown, never the raw list length
    bits = []
    # Sources that didn't answer: when finished things are listed, the line
    # says they may be missing rather than "Couldn't check this week".
    quiet = quiet_line(week_unchecked(data.get("week")), partial=True)
    if quiet:
        bits.append(quiet)
    bits.append('<details><summary>%d thing%s finished</summary>'
                % (n, "" if n == 1 else "s"))
    for key, entry in sorted(groups.items(), key=lambda kv: (1 if kv[0] is None else 0,)):
        heading = esc(entry[0]) if entry[0] else "(no agent)"
        items = sorted(entry[1], key=item_order)
        shown, rest = items[:5], items[5:]
        bits.append("<h3>%s</h3><ul>%s</ul>"
                    % (heading, "".join(item_line(i) for i in shown)))
        if rest:   # a busy agent doesn't take over the page
            bits.append("<details><summary>and %d more</summary><ul>%s</ul></details>"
                        % (len(rest), "".join(item_line(i) for i in rest)))
    bits.append("</details>")
    return bits


def fmt_today(moment):
    """'Thursday, December 24, 2026', from the facts' own moment, never
    from the computer's clock."""
    return "%s, %s %d, %d" % (moment.strftime("%A"), moment.strftime("%B"),
                              moment.day, moment.year)


def page_html(data, states):
    status, wstate, dstate = states
    made = parse_time(data.get("made"))
    header = "<span>%s</span>" % esc(fmt_when(made)) if made else "<span>Couldn't check the time</span>"
    header += ' <a href="/">Reload</a>'
    body = ['<p class="summary">%s</p>' % esc(summary_text(data, states)),
            "<header>%s</header>" % header]
    if made:   # the date comes from the facts; no date at all when made is unreadable
        body.append('<p class="meta">%s</p>' % esc(fmt_today(made)))
    body += [
        '<section id="status" data-state="%s"><h2>Status</h2>%s</section>'
        % (status, "".join(render_status(data, status))),
        '<section id="waiting" data-state="%s"><h2>Waiting for you</h2>%s</section>'
        % (wstate, "".join(render_waiting(data, wstate))),
        '<section id="digest" data-state="%s"><h2>Latest digest</h2>%s</section>'
        % (dstate, "".join(render_digest(data, dstate))),
        '<section id="week" data-state="%s"><h2>This week</h2>%s</section>'
        % (week_state(data), "".join(render_week(data, week_state(data)))),
    ]
    chat = data.get("chat")
    if chat_allowed(data) and safe_link(chat):
        body.append('<footer><a href="%s">Open the chat app</a></footer>' % esc(chat))
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<title>Mini home</title>\n<style>%s</style>\n</head>\n<body>\n%s\n</body>\n</html>\n"
            % (CSS, "\n".join(body)))


def error_page():
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<title>Mini home</title>\n<style>%s</style>\n</head>\n<body>\n"
            "<h1>The home screen couldn't read its data.</h1>\n"
            "<p><a href=\"/\">Reload</a></p>\n</body>\n</html>\n" % CSS)


def main():
    try:
        raw = sys.stdin.buffer.read().decode("utf-8-sig")
        data = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        data = None
    if not isinstance(data, dict):
        sys.stdout.buffer.write(error_page().encode("utf-8"))
        return 2
    states = section_state(data)
    sys.stdout.buffer.write(page_html(data, states).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())