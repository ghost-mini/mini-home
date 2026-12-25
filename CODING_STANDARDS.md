# Coding standards

The reviewer checks each change against these. A mistake that a test can catch belongs in a test instead.

- **Bad input is never ignored quietly.** The person sees what was wrong, unless `BRIEF.md` says otherwise.
- **Nothing is invented.** Facts, names and numbers that people see come from the input or from Parker.
- **Tests check what a person would notice,** through the command or the page. They don't check private functions.
- **Expected results in tests are written out,** not worked out the same way the code does it.
