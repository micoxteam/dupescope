"""Text and JSON rendering for a ScanResult."""

from __future__ import annotations

from dupescope.scanner import ScanResult


def human_size(n: int) -> str:
    size = float(n)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TiB"


def format_text(result: ScanResult) -> str:
    lines = [
        "dupescope report",
        "================",
        f"Roots scanned    : {', '.join(result.roots)}",
        f"Files scanned    : {result.files_scanned:,}",
        f"Space scanned    : {human_size(result.total_bytes)}",
        f"Duplicate groups : {len(result.groups)} "
        f"({result.duplicate_files} extra copies)",
        f"Wasted space     : {human_size(result.wasted_bytes)}",
        "",
    ]
    if result.groups:
        lines.append("Duplicate groups (largest waste first):")
        for i, group in enumerate(result.groups, 1):
            lines.append(
                f"  {i}. {human_size(group.size)} x{len(group.paths)} "
                f"— wastes {human_size(group.wasted_bytes)}"
            )
            for path in group.paths:
                lines.append(f"       {path}")
        lines.append("")
    lines.append(f"Largest files (top {len(result.largest)}):")
    for size, path in result.largest:
        lines.append(f"  {human_size(size):>10}  {path}")
    if result.empty_files:
        lines += ["", f"Empty files ({len(result.empty_files)}):"]
        lines += [f"  {p}" for p in result.empty_files]
    if result.empty_dirs:
        lines += ["", f"Empty directories ({len(result.empty_dirs)}):"]
        lines += [f"  {p}" for p in result.empty_dirs]
    if result.errors:
        lines += ["", f"Errors ({len(result.errors)}):"]
        lines += [f"  {p}" for p in result.errors]
    lines.append("")
    if result.groups:
        lines.append(
            "Nothing was deleted. Re-run with --quarantine DIR to move "
            "extra copies aside."
        )
    else:
        lines.append("No exact duplicates found.")
    return "\n".join(lines)
