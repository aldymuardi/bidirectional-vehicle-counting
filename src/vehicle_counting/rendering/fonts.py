"""Configurable user/system fonts, without redistributing Windows font files."""
from __future__ import annotations

import os
from pathlib import Path

_REGULAR = None
_BOLD = None
_CACHE = {}


def configure_fonts(regular=None, bold=None):
    global _REGULAR, _BOLD
    _REGULAR = regular or os.environ.get("VEHICLE_COUNTING_FONT")
    _BOLD = bold or os.environ.get("VEHICLE_COUNTING_FONT_BOLD")
    for candidate in [_REGULAR, _BOLD]:
        if candidate and not Path(candidate).expanduser().is_file():
            raise FileNotFoundError("A configured font file does not exist.")
    _CACHE.clear()


def get_font(size, bold=False):
    from PIL import ImageFont
    selected = (_BOLD or _REGULAR) if bold else _REGULAR
    key = (size, bold, selected)
    if key not in _CACHE:
        if selected:
            result = ImageFont.truetype(str(Path(selected).expanduser()), size)
        else:
            try:
                result = ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
            except OSError:
                result = ImageFont.load_default(size=size)
        _CACHE[key] = result
    return _CACHE[key]
