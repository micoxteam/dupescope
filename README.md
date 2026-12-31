# dupescope

Find exact duplicate files and see where your storage actually went.

Phones and laptops fill up quietly: the same photo arrives three times on
WhatsApp, a video gets downloaded "again", backups copy everything twice.
`dupescope` scans folders, groups files with identical content (SHA-256,
any name, any folder), reports the space wasted on extra copies, and lists
your largest files and empty folders. It is a read-only report by default —
it never deletes anything. When you are ready, `--quarantine` moves extra
copies aside (originals stay put) so a mistake is one `mv` away from undone.

Zero dependencies: pure Python 3.10+ standard library. Runs on Termux,
Linux, macOS and Windows.

[![CI](https://github.com/CoworkLab/dupescope/actions/workflows/ci.yml/badge.svg)](https://github.com/CoworkLab/dupescope/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Install

```bash
pip install git+https://github.com/CoworkLab/dupescope.git
# or, from a clone:
git clone https://github.com/CoworkLab/dupescope.git
cd dupescope
pip install .
```

No install needed either — `python -m dupescope …` works from the clone.

## Usage

```bash
# Audit your Downloads (or phone storage on Termux: /sdcard)
dupescope ~/Downloads

# Machine-readable report for other tools
dupescope ~/Pictures --json-out report.json

# Only photos, and only files bigger than 1 MiB
dupescope ~/Pictures --ext .jpg,.jpeg,.png --min-size 1048576

# Move extra copies into ~/quarantine-dupes/ (originals untouched)
dupescope ~/Downloads --quarantine ~/quarantine-dupes
```

Example output:

```
dupescope report
================
Roots scanned    : /home/user/Downloads
Files scanned    : 1,204
Space scanned    : 3.8 GiB
Duplicate groups : 17 (23 extra copies)
Wasted space     : 412.6 MiB

Duplicate groups (largest waste first):
  1. 84.2 MiB x3 — wastes 168.4 MiB
       /home/user/Downloads/movie.mp4
       /home/user/Downloads/movie (1).mp4
       /home/user/Downloads/backup/movie.mp4
  ...

Largest files (top 20):
       1.1 GiB  /home/user/Downloads/screen-recording.mp4
  ...
```

### Options

| Flag | Meaning |
|---|---|
| `--min-size BYTES` | Ignore files smaller than this (default `1`) |
| `--ext .jpg,.png` | Only consider these extensions |
| `--include-hidden` | Scan dotfiles and hidden directories too |
| `--top N` | Largest-files list length (default `20`) |
| `--json-out FILE` | Write the full report as JSON |
| `--quarantine DIR` | Move extra copies into `DIR` (never deletes) |

## How it decides "duplicate"

Files are grouped by size first; only same-size files are hashed with
SHA-256. Two files are duplicates only when their bytes are identical —
similar photos with different bytes are never flagged. Symlinks are not
followed, and unreadable files appear under `Errors:` instead of crashing
the scan.

## Limitations

- Exact duplicates only. Visually similar photos, recompressed videos or
  renamed-but-edited files are different files by design.
- The kept original (`--quarantine`) is the first path in sorted order;
  check the report before quarantining across drives you care about.

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE). Contributions welcome: see
[CONTRIBUTING.md](CONTRIBUTING.md). Security reports:
[SECURITY.md](SECURITY.md).
