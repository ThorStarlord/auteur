"""Verified, reproducible ZIP construction from explicitly supplied named bytes.

The caller owns source selection, trust, layout, and destination authorization.
No filesystem discovery, extraction, installation, or semantic validation.
"""
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Astrofinancial Sensemaking contributors
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


def write_verified_zip(
    output: Path, members: Iterable[tuple[str, bytes]], *, compression: int = ZIP_STORED,
    modes: Mapping[str, int] | None = None,
) -> tuple[int, str]:
    """Publish only after exact ordered member and byte verification.

    Stored entries are deterministic for identical named bytes; deflated bytes
    additionally depend on the runtime compressor. The same-directory replace
    preserves an existing output if preparation/verification fails. This is
    not a crash-durability guarantee or a defense against concurrent writers.
    """
    if compression not in (ZIP_STORED, ZIP_DEFLATED):
        raise ValueError("unsupported archive compression")
    files: dict[str, bytes] = {}
    keys: set[str] = set()
    directories: set[str] = set()
    for name, data in members:
        parts = name.split("/")
        if (not name or "\\" in name or ":" in name
                or any(part in ("", ".", "..") for part in parts)
                or any(ord(ch) < 32 or ord(ch) == 127 for ch in name)):
            raise ValueError(f"unsafe archive member: {name!r}")
        key = name.casefold()
        parents = {"/".join(parts[:i]).casefold() for i in range(1, len(parts))}
        if key in keys or key in directories or keys.intersection(parents):
            raise ValueError(f"duplicate or conflicting archive member: {name!r}")
        if not isinstance(data, bytes):
            raise TypeError("archive member content must be bytes")
        keys.add(key)
        directories.update(parents)
        files[name] = data
    if not files:
        raise ValueError("archive requires at least one member")

    modes = dict(modes or {})
    if any(name not in files or type(mode) is not int or not 0 <= mode <= 0o777
           for name, mode in modes.items()):
        raise ValueError("invalid archive member permissions")

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".skill-archive-", suffix=".tmp", dir=output.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        names = sorted(files)
        with ZipFile(temporary, "w") as archive:
            for member in names:
                info = ZipInfo(member, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (0o100000 | modes.get(member, 0o644)) << 16
                info.compress_type = compression
                archive.writestr(info, files[member])
        with ZipFile(temporary) as archive:
            if archive.namelist() != names or archive.testzip() is not None:
                raise ValueError("archive integrity check failed")
            for member in names:
                if archive.read(member) != files[member]:
                    raise ValueError(f"archive byte mismatch: {member}")
        with temporary.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        os.replace(temporary, output)
        return len(names), digest
    finally:
        temporary.unlink(missing_ok=True)
