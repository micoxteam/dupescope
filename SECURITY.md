# Security

`dupescope` reads files locally and makes no network calls. The risky
operation is `--quarantine`, which only *moves* extra copies; it never
deletes and never overwrites an existing file in the destination.

Found a way for the tool to delete, overwrite, or follow a symlink into
data it should not touch? Open a private security advisory on GitHub, or
email sahilxteam@gmail.com. Please do not file a public issue with a
working data-loss reproduction until it is fixed.
