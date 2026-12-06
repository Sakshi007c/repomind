"""Walk a cloned repo, yielding parseable source files."""

from __future__ import annotations

import os
from collections.abc import Iterator

from app.constants import IGNORED_DIRS, SUPPORTED_LANGUAGES

_EXT_TO_LANG = {ext: lang for lang, exts in SUPPORTED_LANGUAGES.items() for ext in exts}
_MAX_FILE_BYTES = 1_500_000


def language_for(path: str) -> str | None:
    _, ext = os.path.splitext(path)
    return _EXT_TO_LANG.get(ext.lower())


def iter_source_files(workdir: str) -> Iterator[tuple[str, str, bytes]]:
    """Yield (relative_path, language, source_bytes) for supported files."""
    for root, dirs, files in os.walk(workdir):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and not d.startswith(".")]
        for fname in files:
            lang = language_for(fname)
            if not lang:
                continue
            abspath = os.path.join(root, fname)
            try:
                if os.path.getsize(abspath) > _MAX_FILE_BYTES:
                    continue
                with open(abspath, "rb") as fh:
                    data = fh.read()
            except OSError:
                continue
            if b"\x00" in data[:4096]:  # skip binary-looking files
                continue
            relpath = os.path.relpath(abspath, workdir)
            yield relpath, lang, data
