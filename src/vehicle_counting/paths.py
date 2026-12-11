"""Portable path and executable resolution, with no author-machine defaults."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def contained_file(root, relative):
    root = Path(root).resolve()
    value = Path(relative)
    if value.is_absolute() or ".." in value.parts:
        raise ValueError("Bundle members must be relative paths without parent traversal.")
    target = (root / value).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise FileNotFoundError(f"Required bundle file is unavailable: {relative}")
    return target


def resolve_ffmpeg(explicit=None):
    candidate = explicit or os.environ.get("VEHICLE_COUNTING_FFMPEG") or shutil.which("ffmpeg")
    if not candidate:
        raise FileNotFoundError("FFmpeg is unavailable. Set --ffmpeg, VEHICLE_COUNTING_FFMPEG, or add ffmpeg to PATH.")
    resolved = shutil.which(str(candidate)) or str(candidate)
    result = Path(resolved).expanduser().resolve()
    if not result.is_file():
        raise FileNotFoundError("The configured FFmpeg executable does not exist.")
    return result


def new_output(path):
    output = Path(path).expanduser().resolve()
    if output.exists():
        raise FileExistsError(f"Output already exists; choose a new path: {output.name}")
    output.parent.mkdir(parents=True, exist_ok=True)
    return output
