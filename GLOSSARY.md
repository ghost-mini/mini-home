# Glossary

The words this project uses. Later work should use the same vocabulary.

## mark

The small, quiet word after a link naming the app it opens. The words are exactly:

| Word | When it's the mark |
| --- | --- |
| **chat** | The link matches the `chat` address. |
| **Obsidian** | The link is an `obsidian://` link (the notes app). |
| **approval** | The link matches the `approval` address. |
| **web** | Any other `https://` link. |

Links that aren't tappable, the reload link and the footer link get no mark.

## app

Identified by a tappable link's scheme, host and port only, compared case-insensitively, with a missing port counting as the scheme's default. Path and query never change the mark.

## week section

`<section id="week">` at the bottom of the page, under the latest digest and above the chat link. It folds with native details/summary, like the morning glance and the digest. Its state is in `data-state`:

| State | When | What it says |
| --- | --- | --- |
| **shown** | at least one finished item can be shown and every source answered | folded to the count line |
| **none** | every source answered and nothing was finished | "Nothing finished in the last 7 days" |
| **unknown** | `week` is missing or can't be read; a source didn't answer or can't be named; or the page can't say what finished | "Couldn't check this week" |

A missing `done` never reads as "nothing finished"; only a real empty list with every source answered says `none`. Sources that didn't answer are named stripped and de-duplicated case-insensitively, with the first spelling as written.

## count line

The week section's folded line: "1 thing finished" for a single item, "N things finished" for several. The count is the number of items that can be shown, never the raw length of the list.

## (no agent)

The group for week items whose `agent` is missing, null, empty, whitespace-only or not text, always placed last, like "(no writer)" in the waiting notes.

## recognition only

The `approval` field is used only to recognize links, never to build or change one.
