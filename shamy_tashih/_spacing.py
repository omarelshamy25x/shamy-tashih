"""Whitespace and repeated-letter cleanup."""

from __future__ import annotations

import re

#: Two or more extra copies of the same letter. ``[^\W\d_]`` is a letter in any script,
#: so digits and punctuation such as ``...`` are left alone.
_REPEATED_LETTER = re.compile(r"([^\W\d_])\1{2,}")

#: Spaces in front of punctuation that never takes a space before it in Arabic or English.
_SPACE_BEFORE_PUNCTUATION = re.compile(r"[ \t]+([\u060c\u061b\u061f,.!?:])")

#: Runs of spaces or tabs, which are almost always typing debris inside a line.
_RUN_OF_SPACES = re.compile(r"[ \t]{2,}")


def squeeze_repeats(text: str, keep: int = 1) -> str:
    """Collapse runs of three or more identical letters down to ``keep`` copies.

    ``كتااااب`` becomes ``كتاب`` and ``nooo`` becomes ``no``. Two copies are left alone
    because doubled letters are often deliberate in Arabic and English.
    """
    if keep < 1:
        raise ValueError("keep must be at least 1, got %r" % (keep,))
    replacement = "\\1" * keep
    return _REPEATED_LETTER.sub(replacement, text)


def fix_spacing(text: str) -> str:
    """Squeeze repeated letters, drop spaces before punctuation, and collapse space runs.

    Line structure is kept: only spaces and tabs inside a line are touched, and trailing
    spaces at the end of a line are removed.
    """
    return _tidy_spacing(squeeze_repeats(text))


def _tidy_spacing(text: str) -> str:
    out = _SPACE_BEFORE_PUNCTUATION.sub(r"\1", text)
    out = _RUN_OF_SPACES.sub(" ", out)
    return "\n".join(line.rstrip() for line in out.split("\n"))
