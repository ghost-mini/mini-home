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

## recognition only

The `approval` field is used only to recognize links, never to build or change one.
