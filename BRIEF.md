# The Mini's home screen

One page that Parker opens on a phone to see how the Mini, a home server with a few AI agents, is doing. It answers three questions in a few seconds:

1. Is everything running?
2. Is anything waiting for me?
3. What did the last digest say?

**It only shows things.** It never changes, approves, sends or starts anything.

This brief has two parts. **Fixed** is settled. **Open** is for Parker to decide in the plan issue. If a later decision by Parker in an issue differs from this brief, the decision wins, except for the safety rules.

# Fixed

## What to build
One file, `home_page.py`, in the top folder. Python 3.9 or later, standard library only.

```
python3 home_page.py < data.json > page.html
```

It reads facts as JSON from stdin and prints one complete HTML page to stdout. That's all it does. Another program on the Mini, which isn't part of this repo, collects the facts each time the page is opened, runs this script with no network and no way to write files, and sends the page to the phone over a private connection.

## The data
`acceptance/data/` has made-up examples: `calm.json`, `busy.json`, `trouble.json` and `partial.json`.

| Field | What it is |
| --- | --- |
| `made` | When these facts were collected. Count "today" and "2 hours ago" from this, never from the computer's clock |
| `chat` | The link to the chat app |
| `parts` | The parts of the Mini: `name`, `ok` (`true`, `false`, or `null` if it couldn't be checked) and `detail`, a short sentence or `""` |
| `memory_free` | Percent of memory that's free. 10 to 20 is normal on this machine |
| `waiting` | Every note waiting for Parker's review: `title`, `from` (which agent wrote it), `added`, and `link`, which opens it in the notes app |
| `digest` | The latest digest: `posted`, and the lists `needs`, `done` and `running`. Each item has `agent`, `text` and `link`; `agent` and `link` can be `null`. Digests come four times a day, but one is skipped when there's nothing new, so an old one can be normal |

- All times are ISO 8601 with the Mini's own time zone, such as `2026-12-24T12:05:00-08:00`. Show them as they are, without converting.
- **Any field can be `null` or missing.** It means the Mini couldn't find out. That's different from an empty list, which means there's nothing.
- If a decision needs a fact that isn't here, list it in the spec under "Needed from the Mini". Don't invent it.

## Safety rules
1. **Never look healthier than the facts.** If something couldn't be checked, say so. Never show it as fine, and never show missing data as "nothing waiting".
2. **All text in the data is untrusted.** Note titles can come from web pages. Show them as plain text, exactly as written.
3. **No scripts, forms, buttons or frames, and nothing loaded from anywhere:** no outside fonts, images or styles. Put the CSS in the page. Use system fonts.
4. **Links** go only to addresses that are in the data and start with `https://` or `obsidian://`, to `/` (which reloads the page), or to a place in the same page. If a link in the data starts with anything else, show the text without a link.
5. **Never crash on odd data.** Skip or mark the part that's wrong, and still show the rest. If the input isn't JSON at all, print a page that says the home screen couldn't read its data, and exit with code 2. Otherwise exit with code 0.
6. **No sign of features that don't exist.** Approving things will come later, somewhere else, and won't be built in this repo.

## So the tests can check it
The page has these three elements, in any order and with any design. Each says its state in `data-state`:

| Element | `data-state` |
| --- | --- |
| `<section id="status">` | `ok` if every part is fine, `problem` if any part isn't, `unknown` if none is known to be broken but something couldn't be checked |
| `<section id="waiting">` | `some`, `none` or `unknown` |
| `<section id="digest">` | `shown`, `none` (there hasn't been one, so all three lists are empty) or `unknown` |

The page names every part that isn't fine, and says how many notes are waiting in all, however few it lists.

It's a complete page, with `<!doctype html>`, `<html lang="en">`, a `<title>` and a viewport tag so it fits a phone.

# Open

Parker decides these. Ask about them in plain words, recommend an answer to each, and say what it would look like on the phone. Ask the ones that shape the rest first, about six in a round. This list isn't complete, so look for what it misses.

- **Order.** What comes first on a normal day? Does that change when something is broken?
- **When all is well.** One calm line, or every part by name?
- **When something is broken.** What helps at that moment besides its name and detail?
- **Waiting notes.** How many show before "and 9 more"? Oldest or newest first? Is the writer or the age worth showing?
- **Repeats.** A digest's `needs` list often says "3 notes in your Inbox to review", and the page already lists those notes. Show both?
- **An old digest.** After how long should it look old? Are the `done` and `running` lists worth the space?
- **Memory.** Always show it, only when it's low, or never? What counts as low, given what's normal here?
- **A page left open.** It has no scripts, so it can't update itself. How should Parker notice it's out of date and refresh it?
- **The look.** Parker is a designer. Ask about mood, density, color, type, light and dark, and pages or apps to take after, before proposing anything.
- **The laptop.** The same narrow column, or a wider layout?

# Done when
- `python3 -m unittest discover -s acceptance` passes. Those tests and the data in `acceptance/data` come from Parker's side. Don't change them.
- `tests/` has your own tests for what Parker decided, and they pass too.
- It's easy to read on a phone 375 points wide, with nothing cut off and no sideways scrolling, in light and dark.
- `README.md` says what the script does and how to try it with the made-up data, in plain words.
