# Contributing

Issues and pull requests are welcome.

Ground rules that keep this tool trustworthy:

- **Stdlib only** for runtime code. No new dependencies without discussion.
- **Never delete user files.** Features that move/remove files must offer a
  reviewable report first and keep an undo path (see `--quarantine`).
- Add a test for every behavior change; run `python -m unittest discover -s tests -v`.
- Keep the CLI output stable where scripts may parse it; JSON is the stable API.
