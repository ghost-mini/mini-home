# 1. Every tappable link gets a quiet mark naming the app it opens

Date: 2026-12-24
Status: accepted (questions settled in issue #7, drawn from the two rounds in issue #6)

## Context

On the home screen it wasn't clear where a link goes. Parker tapped a digest item
expecting Obsidian and the chat app opened instead (issue #7). We need one word
after each link saying which app a tap opens, without breaking the quiet
e-reader look or the safety rules.

## Decisions

Each decision below is traced to the question in issue #7 that settled it.

1. **A mark after every tappable link (Option A), not one note per section.**
   Settled by issue #7, Round 1 decision 2 ("Option A: a mark after every link,
   not one note per section"); user story 1.

2. **Marks are derived only from the link's address — scheme, host and port —
   never from the section a link sits in.** Settled by issue #7, Round 1 decision
   6 (Parker's correction: some digest items open the approval page, not the
   chat app) and Round 2 decision 1 (path and query are ignored for the mark;
   the path only decides where the tap lands); user stories 6.

3. **Any other `https://` link gets "web"; links that aren't tappable, the
   reload link (to `/`) and the footer link get no mark.** Settled by issue #7,
   Round 1 decisions 3–4 and Round 2 decision 3 (including an approval-page link
   when `approval` is missing) and Round 2 decision 6; user stories 5, 11, 12.

4. **If `chat` and `approval` match the same address, "approval" wins**, as the
   newer, more specific field. Settled by issue #7, Round 2 decision 4;
   user stories 4, 9.

5. **The mark is a separate quiet word right after each link, outside the link
   text.** Data text is shown exactly as written; the mark is never part of the
   tappable text. Settled by issue #7, Round 2 decision 5; user story 10.

6. **The safety rule is unchanged:** only links starting with lowercase
   `https://` or `obsidian://` are tappable. Case-insensitivity (scheme, host,
   default port) is only for working out the mark, never to make more links
   tappable. Settled by issue #7 as a restatement of BRIEF.md's Fixed safety
   rules; user stories 7, 8, 13.

## Consequences

- The `approval` field is **recognition only**: used to recognize links, never
  to build or change one. Missing or `null`, the page behaves as today, with no
  "approval" marks possible until the Mini starts sending it.
- The page's vocabulary is fixed in `GLOSSARY.md`: mark, app, recognition only.
