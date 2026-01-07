from __future__ import annotations

from pathlib import Path
from urllib.parse import quote


def build_obsidian_open_url(*, vault_name: str, vault_root: Path, note_path: Path) -> str:
    """Build an obsidian://open URL for a note.

    Obsidian expects `file` to be relative to the vault root and typically *without* the `.md` extension.
    Example:
      obsidian://open?vault=mohamed&file=programming%2Freact%2Fnote
    """

    note_path = note_path.resolve()
    vault_root = vault_root.resolve()

    try:
        rel = note_path.relative_to(vault_root)
    except Exception:
        rel = Path(note_path.name)

    rel_no_ext = rel.with_suffix("")

    vault_param = quote(vault_name, safe="")
    file_param = quote(rel_no_ext.as_posix(), safe="")
    return f"obsidian://open?vault={vault_param}&file={file_param}"
