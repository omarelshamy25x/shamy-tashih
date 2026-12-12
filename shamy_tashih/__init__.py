"""shamy-tashih: recover text typed on the wrong keyboard layout, and clean Arabic typos.

The library does one job: work out what a line of text was meant to say when the keyboard
layout was wrong, for any pair of layouts, in either direction. Every layout is a table
from physical key position to character, so a conversion is exact, and a small scorer
ranks the possible readings when the source layout is unknown.

Arabic gets one extra module for the mistakes that are not about the layout at all:
keyboard-variant letters, invisible marks, tatweel, repeated letters and stray spaces.

    >>> from shamy_tashih import convert, fix_layout, recover
    >>> convert("ghbdtn", "us", "ru")
    '\u043f\u0440\u0438\u0432\u0435\u0442'
    >>> convert("thilm rw]d", "us", "ar")
    '\u0641\u0627\u0647\u0645\u0629 \u0642\u0635\u062f\u064a'
    >>> recover("ghbdtn", target="ru")
    '\u043f\u0440\u0438\u0432\u0435\u0442'
    >>> fix_layout("thilm rw]d")
    '\u0641\u0627\u0647\u0645\u0629 \u0642\u0635\u062f\u064a'
"""

from __future__ import annotations

from ._detect import has_arabic, is_arabizi
from ._keyboard import (
    Candidate,
    compose_hangul,
    convert,
    coverage,
    detect,
    layout_label,
    layout_names,
    recover,
    score,
)
from ._layout import fix_layout, looks_mislaid, to_arabic_keys, to_latin_keys
from ._pinyin import looks_like_pinyin
from ._spacing import _tidy_spacing, fix_spacing, squeeze_repeats
from ._variants import fix_variants, to_ascii_digits

__version__ = "0.2.0"

__all__ = [
    "convert",
    "detect",
    "recover",
    "score",
    "coverage",
    "compose_hangul",
    "layout_names",
    "layout_label",
    "looks_like_pinyin",
    "Candidate",
    "fix",
    "fix_layout",
    "fix_spacing",
    "fix_variants",
    "has_arabic",
    "is_arabizi",
    "looks_mislaid",
    "report",
    "squeeze_repeats",
    "to_arabic_keys",
    "to_ascii_digits",
    "to_latin_keys",
]


def _repair_stages(text: str, layout: bool, digits: bool) -> tuple[str, str, str, str]:
    """Return the text after each stage of Arabic repair."""
    if is_arabizi(text):
        return text, text, text, text
    after_layout = fix_layout(text) if layout and looks_mislaid(text) else text
    after_variants = fix_variants(after_layout, digits=digits)
    after_repeats = squeeze_repeats(after_variants)
    after_spacing = _tidy_spacing(after_repeats)
    return after_layout, after_variants, after_repeats, after_spacing


def fix(text: str, layout: bool = False, digits: bool = False) -> str:
    """Repair the common Arabic typing mistakes in ``text``.

    By default this folds keyboard-variant letters, removes invisible marks and tatweel,
    squeezes repeated letters and tidies spacing. It never changes the layout unless
    ``layout=True``, because decoding the wrong-layout direction on a line that was not
    mislaid turns real English into Arabic noise. With ``layout=True`` the line is decoded
    only when :func:`looks_mislaid` recognises it.

    Franco-Arabic is returned unchanged, and so is any text with no Arabic in it and
    nothing to repair. For other languages use :func:`convert`, :func:`detect` and
    :func:`recover`.
    """
    if not isinstance(text, str):
        raise TypeError("fix() expects a str, got %s" % type(text).__name__)
    return _repair_stages(text, layout, digits)[-1]


def report(text: str, layout: bool = False, digits: bool = False) -> dict:
    """Show which stages of :func:`fix` changed the text.

    The result maps ``layout``, ``variants``, ``repeats`` and ``spacing`` to booleans.
    Each stage compares its input with its output, so repeated letters count under
    ``repeats`` and whitespace changes count under ``spacing``.
    """
    if not isinstance(text, str):
        raise TypeError("report() expects a str, got %s" % type(text).__name__)
    after_layout, after_variants, after_repeats, after_spacing = _repair_stages(text, layout, digits)
    return {
        "layout": after_layout != text,
        "variants": after_variants != after_layout,
        "repeats": after_repeats != after_variants,
        "spacing": after_spacing != after_repeats,
    }
