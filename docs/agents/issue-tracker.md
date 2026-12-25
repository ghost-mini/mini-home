# Issue tracker: GitHub, through a script

Specs and tickets live as issues in this GitHub repo. Agents have no GitHub access and no `gh`. A script reads the issues for them and makes the changes they ask for. The job's instructions say where its two files are:

- `open-issues.md` has every open issue.
- `issues.json` is the list of changes an agent wants.

## How the work is laid out

- **Spec:** one issue. Its title starts with `Spec:`.
- **Ticket:** a sub-issue of its spec (`parent` in `issues.json`), labelled `ready-for-agent`.
- **Blocking:** GitHub's own "blocked by" links (`blocked_by` in `issues.json`). If GitHub refuses a link, the script writes `Blocked by: #3` at the top of the issue instead.
- **What's next:** the open `ready-for-agent` ticket with the lowest number that no open issue blocks. A spec is never built whole once it has tickets.
- **Closing:** a ticket closes when Parker merges the pull request that names it. Agents don't close tickets they built.

Only issues and comments by Parker-Reed and ghost-mini count. The script leaves out everyone else's.

**PRs as a request surface: no.**

## When a skill says "publish to the issue tracker"

Add it to `issues.json`.

## When a skill says "fetch the relevant ticket"

It's already in the job's instructions. Other open issues are in `open-issues.md`.
