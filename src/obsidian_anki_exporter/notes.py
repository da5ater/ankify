from __future__ import annotations

from pathlib import Path


def collect_markdown_files(paths: list[Path]) -> list[Path]:
    md_files: list[Path] = []

    for path in paths:
        p = path.expanduser()
        if not p.exists():
            continue

        if p.is_file():
            if p.suffix.lower() == ".md":
                md_files.append(p.resolve())
            continue

        if p.is_dir():
            for md in p.rglob("*.md"):
                if md.is_file():
                    md_files.append(md.resolve())

    # Stable order + de-dupe
    return sorted(set(md_files), key=lambda x: str(x))


def read_note_text(note_path: Path) -> str:
    return note_path.read_text(encoding="utf-8", errors="replace")
