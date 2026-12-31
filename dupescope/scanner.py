"""Duplicate detection: group by size first (cheap), hash only same-size files.

Stdlib only. Symlinks are never followed, hidden entries are skipped
unless requested, and unreadable files are reported as errors instead
of crashing the scan.
"""

from __future__ import annotations

import hashlib
import os
import shutil
from dataclasses import dataclass, field


def hash_file(path: str, chunk: int = 1024 * 1024) -> str:
    """SHA-256 of a file, read in chunks so large files stay cheap."""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


@dataclass
class DuplicateGroup:
    size: int
    sha256: str
    paths: list[str] = field(default_factory=list)

    @property
    def wasted_bytes(self) -> int:
        """Space reclaimable by keeping one copy."""
        return self.size * (len(self.paths) - 1) if len(self.paths) > 1 else 0


@dataclass
class ScanResult:
    roots: list[str]
    files_scanned: int = 0
    total_bytes: int = 0
    groups: list[DuplicateGroup] = field(default_factory=list)
    empty_files: list[str] = field(default_factory=list)
    empty_dirs: list[str] = field(default_factory=list)
    largest: list[tuple[int, str]] = field(default_factory=list)  # (size, path)
    errors: list[str] = field(default_factory=list)

    @property
    def duplicate_files(self) -> int:
        return sum(len(g.paths) - 1 for g in self.groups)

    @property
    def wasted_bytes(self) -> int:
        return sum(g.wasted_bytes for g in self.groups)

    def to_dict(self) -> dict:
        return {
            "roots": self.roots,
            "files_scanned": self.files_scanned,
            "total_bytes": self.total_bytes,
            "duplicate_groups": len(self.groups),
            "duplicate_files": self.duplicate_files,
            "wasted_bytes": self.wasted_bytes,
            "groups": [
                {
                    "size": g.size,
                    "sha256": g.sha256,
                    "wasted_bytes": g.wasted_bytes,
                    "paths": g.paths,
                }
                for g in self.groups
            ],
            "empty_files": self.empty_files,
            "empty_dirs": self.empty_dirs,
            "largest": [{"size": s, "path": p} for s, p in self.largest],
            "errors": self.errors,
        }


def _is_hidden(name: str) -> bool:
    return name.startswith(".")


def scan(
    roots: list[str],
    min_size: int = 1,
    include_hidden: bool = False,
    extensions: set[str] | None = None,
    top_n: int = 20,
) -> ScanResult:
    """Scan roots for exact duplicates (same content, any name/location)."""
    result = ScanResult(roots=list(roots))
    # size -> paths, only for files that could be duplicates
    by_size: dict[int, list[str]] = {}
    all_files: list[tuple[int, str]] = []

    def consider(path: str, size: int) -> None:
        result.files_scanned += 1
        result.total_bytes += size
        all_files.append((size, path))
        if size == 0:
            result.empty_files.append(path)
        elif size >= min_size:
            if extensions is None or os.path.splitext(path)[1].lower() in extensions:
                by_size.setdefault(size, []).append(path)

    for root in roots:
        if os.path.isfile(root) and not os.path.islink(root):
            try:
                consider(root, os.path.getsize(root))
            except OSError as exc:
                result.errors.append(f"{root}: {exc.strerror or exc}")
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            # Prune hidden and symlinked dirs in-place so walk skips them.
            dirnames[:] = [
                d
                for d in dirnames
                if not os.path.islink(os.path.join(dirpath, d))
                and (include_hidden or not _is_hidden(d))
            ]
            if not dirnames and not filenames:
                result.empty_dirs.append(dirpath)
            for name in filenames:
                if not include_hidden and _is_hidden(name):
                    continue
                path = os.path.join(dirpath, name)
                if os.path.islink(path):
                    continue
                try:
                    consider(path, os.path.getsize(path))
                except OSError as exc:
                    result.errors.append(f"{path}: {exc.strerror or exc}")

    # Hash only size-collisions — the common case never touches file content.
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        by_hash: dict[str, list[str]] = {}
        for path in paths:
            try:
                by_hash.setdefault(hash_file(path), []).append(path)
            except OSError as exc:
                result.errors.append(f"{path}: {exc.strerror or exc}")
        for digest, group_paths in by_hash.items():
            if len(group_paths) > 1:
                group_paths.sort()
                result.groups.append(DuplicateGroup(size, digest, group_paths))

    result.groups.sort(key=lambda g: g.wasted_bytes, reverse=True)
    result.largest = sorted(all_files, reverse=True)[:top_n]
    result.empty_files.sort()
    result.empty_dirs.sort()
    return result


def quarantine(groups: list[DuplicateGroup], dest: str) -> list[tuple[str, str]]:
    """Move every copy except the first in each group into dest.

    Nothing is deleted and the kept original is never moved, so a bad
    run is undone with a plain `mv` back. Name collisions in dest get
    a `__2`, `__3`, ... suffix instead of overwriting.
    Returns (source, destination) pairs actually moved.
    """
    os.makedirs(dest, exist_ok=True)
    moved: list[tuple[str, str]] = []
    for group in groups:
        for path in group.paths[1:]:
            target = os.path.join(dest, os.path.basename(path))
            stem, ext = os.path.splitext(target)
            n = 2
            while os.path.exists(target):
                target = f"{stem}__{n}{ext}"
                n += 1
            shutil.move(path, target)
            moved.append((path, target))
    return moved
