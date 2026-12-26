# Mini home

Turns a small file of facts about a home server into one page for a phone. It only shows things, and never changes any.

The starting plan is in [BRIEF.md](BRIEF.md). All the data in this repo is made up.

## The page

`home_page.py` reads the facts as JSON on stdin and prints one complete HTML page on stdout:

```
python3 home_page.py < data.json > page.html
```

Standard library only. No network, no files written. If the input isn't readable JSON, it prints a page that says the home screen couldn't read its data and exits with code 2.

The page opens with one summary line at the very top that answers all three questions — what's running, how much is waiting, when the last digest landed — from the same facts the sections use. Below it the page always shows four sections in the same order — **Status**, then **Waiting for you**, then **Latest digest**, then **This week** — in one narrow, centered column that follows the phone's light or dark setting. It shows the collection time with the day at the top, next to a Reload link.

- **Status** turns red and lists every part that isn't fine, open under the heading — not folded — with a plain-words sentence about what won't work because of it (each sentence sits under its own broken part, and shows only once even if two parts share it). Parts that couldn't be checked say "couldn't check" and look different from broken ones. When all is well it's one calm line, "All 6 parts running", and tapping it opens the full list. A small note about memory appears only when free memory is below 10%.
- **Waiting** groups the notes by the agent that wrote them — one writer per name, however it's written — the group with the oldest note first, and counts each note's age from the collection time, never the clock. A note older than a week gets a quiet mark: a thin edge on its line. The whole list folds under its count line, and the true total is always shown.
- **Digest** shows the latest digest's day and time, and only its non-empty lists. "Needs you" stays open; "Done" and "Running when posted" fold to their counts. A digest over 24 hours old is shown quieter, with no warning, because digests are skipped when nothing is new.
- **This week** lists what finished in the last 7 days, grouped by the agent that finished it, folded under a count line — "1 thing finished" or "N things finished". When every source answered and nothing finished it says "Nothing finished in the last 7 days"; when a source didn't answer or the week can't be read it says "Couldn't check this week", and when finished things are listed anyway a quiet line names the sources that didn't answer. Missing is never shown as nothing.

The link to the chat app appears at the bottom only when the Chat app, Gateway and Local models parts are all present and fine. Digest items that point to the chat app show as plain text whenever that link is hidden.

All text from the data is shown as plain text exactly as written; links only become links when they start with `https://` or `obsidian://`. Anything else is shown as text.

## The impact map

The plain-words sentences about what a broken part means live in `IMPACT` in `home_page.py`, keyed by part name:

| Part | Sentence |
| --- | --- |
| Local models | The chat app and all agents can't answer. |
| Gateway | The chat app and all agents can't answer. |
| Chat app | You can't reach the agents, and digests can't be posted. |
| Vault connection | Agents can't read or save notes. Your notes still work in Obsidian. |
| Web search | Scout can't search the web. |
| Backups | Recent changes may not be backed up. |

If a part is renamed, it quietly loses its impact line — it still gets named with its detail, just without the sentence.

## Try it

The made-up examples are in `acceptance/data/`. Try a calm day:

```
python3 home_page.py < acceptance/data/calm.json > page.html
```

Then try `busy.json` (lots waiting), `trouble.json` (broken parts and a low-memory note) and `partial.json` (things that couldn't be checked). Open `page.html` in a browser — on a phone-width window you'll see the same narrow column.

## Tests

```
python3 -m unittest discover -s acceptance   # Parker's side: honest, harmless, complete
python3 -m unittest discover -s tests        # the decisions above, checked on the pages
```