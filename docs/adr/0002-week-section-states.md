# 2. The week section states by what can be shown, never by what's missing

Date: 2026-12-25
Status: accepted (decisions from issue #16, with Parker's addition in the issue #16 comment)

## Context

The Mini sends a `week` field with the rest of the facts. The page needs a
plain way to say what finished in the last 7 days without ever looking
healthier than the facts: a missing `week`, a missing `done` and a week
where nothing can be shown must not read as a quiet week.

## Decisions

`<section id="week">` carries one of three `data-state` values
(issue #16, decision 1):

1. **`shown`** — at least one finished item can be shown and every source
   answered. The section folds
   to one count line, "1 thing finished" or "N things finished", where the
   count is the number of items that can be shown, never the raw list
   length (decision 8).
2. **`none`** — every source answered (`unchecked` a real empty list) and
   `done` is a real empty list. Only then the page says "Nothing finished
   in the last 7 days".
3. **`unknown`** — `week` is missing, null or can't be read; `done` is
   missing or null; items came in but none can be shown; or the sources
   aren't settled. The page says "Couldn't check this week".

Parker's addition in issue #16: if `done` is missing or null, or it has
items but none of them can be shown, the section is `unknown` and says
"Couldn't check this week".

`week.since` is context only and is never displayed (decision 6). The
summary line at the top of the page doesn't mention this section
(decision 11).

## Consequences

- A genuinely quiet week is the only path to `none`; everything the page
  can't verify falls to `unknown`, so a partial picture never reads as a
  clean one.
- The vocabulary is fixed in `GLOSSARY.md`: week section, count line,
  (no agent).