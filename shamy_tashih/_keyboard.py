"""Convert text between keyboard layouts, and guess which layout produced it.

Every layout in :mod:`shamy_tashih._layouts_data` maps the same physical key positions to
characters, so converting is two lookups: the character in the source layout tells you
which key was pressed, and the target layout tells you what that key would have produced.
The conversion is exact and does not guess. Guessing is a separate step, :func:`detect`,
which ranks the conversions and says how sure it is.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ._layouts_data import LAYOUTS

#: The script each layout types in. Used to score a conversion: output in the target
#: layout's own script is the signal that the conversion was the right one.
SCRIPT = {
    "us": "latin",
    "es": "latin",
    "fr": "latin",
    "de": "latin",
    "tr": "latin",
    "pl": "latin",
    "ar": "arabic",
    "fa": "arabic",
    "he": "hebrew",
    "ru": "cyrillic",
    "uk": "cyrillic",
    "el": "greek",
    "th": "thai",
    "hi": "devanagari",
    "ko": "hangul",
}

_SCRIPT_RANGES = {
    "arabic": ((0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)),
    "hebrew": ((0x0590, 0x05FF), (0xFB1D, 0xFB4F)),
    "cyrillic": ((0x0400, 0x04FF), (0x0500, 0x052F)),
    "greek": ((0x0370, 0x03FF), (0x1F00, 0x1FFF)),
    "thai": ((0x0E00, 0x0E7F),),
    "devanagari": ((0x0900, 0x097F), (0xA8E0, 0xA8FF)),
    "hangul": ((0xAC00, 0xD7A3), (0x1100, 0x11FF), (0x3130, 0x318F)),
}

#: Vowels used by the Latin-script plausibility check, including the accented ones the
#: European layouts type.
_LATIN_VOWELS = frozenset("aeiouyàáâãäåèéêëìíîïòóôõöùúûüýÿœæąęóśźżçğıöş")

_WORD = re.compile(r"[A-Za-z\u00c0-\u024f']+")

# Hangul, for composing the jamo a Korean layout produces into syllables.
_CHO = "\u3131\u3132\u3134\u3137\u3138\u3139\u3141\u3142\u3143\u3145\u3146\u3147\u3148\u3149\u314a\u314b\u314c\u314d\u314e"
_JUNG = "\u314f\u3150\u3151\u3152\u3153\u3154\u3155\u3156\u3157\u3158\u3159\u315a\u315b\u315c\u315d\u315e\u315f\u3160\u3161\u3162\u3163"
_JONG = "\u3131\u3132\u3133\u3134\u3135\u3136\u3137\u3139\u313a\u313b\u313c\u313d\u313e\u313f\u3140\u3141\u3142\u3144\u3145\u3146\u3147\u3148\u314a\u314b\u314c\u314d\u314e"


# Two-key vowels and finals on Dubeolsik. Doubled consonants use Shift.
_COMPOUNDS = {
    "ㅗㅏ": "ㅘ", "ㅗㅐ": "ㅙ", "ㅗㅣ": "ㅚ", "ㅜㅓ": "ㅝ", "ㅜㅔ": "ㅞ",
    "ㅜㅣ": "ㅟ", "ㅡㅣ": "ㅢ",
    "ㄱㅅ": "ㄳ", "ㄴㅈ": "ㄵ", "ㄴㅎ": "ㄶ", "ㄹㄱ": "ㄺ", "ㄹㅁ": "ㄻ",
    "ㄹㅂ": "ㄼ", "ㄹㅅ": "ㄽ", "ㄹㅌ": "ㄾ", "ㄹㅍ": "ㄿ", "ㄹㅎ": "ㅀ",
    "ㅂㅅ": "ㅄ",
}
_SPLIT = {jamo: keys for keys, jamo in _COMPOUNDS.items()}


def _is_syllable(char: str) -> bool:
    return "가" <= char <= "힣"


def _decompose_hangul(char: str) -> str:
    """Reverse _compose and expand compounds into individual keyboard jamo."""
    if not _is_syllable(char):
        return _SPLIT.get(char, char)
    initial_vowel, final = divmod(ord(char) - 0xAC00, 28)
    initial, vowel = divmod(initial_vowel, 21)
    jung = _JUNG[vowel]
    jong = _JONG[final - 1] if final else ""
    return _CHO[initial] + _SPLIT.get(jung, jung) + _SPLIT.get(jong, jong)


def layout_names() -> list:
    """Every layout this library knows, as short names such as ``"ar"`` or ``"ru"``."""
    return sorted(LAYOUTS)


def layout_label(name: str) -> str:
    """The human name of a layout, such as ``"Arabic (101)"``."""
    try:
        return LAYOUTS[name]["name"]
    except KeyError:
        raise KeyError("unknown layout %r; known layouts are %s" % (name, ", ".join(layout_names())))


def _inverse(keys: dict) -> dict:
    table = {}
    for iso, (plain, shifted) in keys.items():
        table.setdefault(plain, (iso, 0))
        table.setdefault(shifted, (iso, 1))
    return table


# The US table folds letter case. Preserve Shift for Dubeolsik only.
_US_FOR_KOREAN = {
    iso: (plain, shifted.upper())
    for iso, (plain, shifted) in LAYOUTS["us"]["keys"].items()
}
_US_FOR_KOREAN_INVERSE = _inverse(_US_FOR_KOREAN)
_INVERSE_CACHE = {}


def _inverse_cached(name: str) -> dict:
    table = _INVERSE_CACHE.get(name)
    if table is None:
        table = _INVERSE_CACHE[name] = _inverse(LAYOUTS[name]["keys"])
    return table


def coverage(text: str, layout: str) -> float:
    """The share of the characters in ``text`` that ``layout`` can produce at all."""
    chars = [char for char in text if not char.isspace()]
    if not chars:
        return 0.0
    table = _inverse_cached(layout)
    if layout == "ko":
        return sum(char in table or char in _SPLIT or _is_syllable(char) for char in chars) / len(chars)
    return sum(1 for char in chars if char in table) / len(chars)


def convert(text: str, from_layout: str, to_layout: str) -> str:
    """Re-type ``text`` as if the same keys had been pressed in ``to_layout``.

    ``text`` is what ``from_layout`` produced. Characters that ``from_layout`` cannot
    produce are copied unchanged, so a line that is only partly mislaid still converts.
    """
    source = _inverse_cached(from_layout)
    target = LAYOUTS[to_layout]["keys"]
    if from_layout == "ko" and to_layout != "ko":
        text = "".join(_decompose_hangul(char) for char in text)
    if from_layout == "us" and to_layout == "ko":
        source = _US_FOR_KOREAN_INVERSE
    elif from_layout == "ko" and to_layout == "us":
        target = _US_FOR_KOREAN
    out = []
    for char in text:
        hit = source.get(char)
        if hit is None:
            out.append(char)
            continue
        iso, shift = hit
        pair = target.get(iso)
        out.append(pair[shift] if pair else char)
    result = "".join(out)
    if SCRIPT.get(to_layout) == "hangul":
        result = compose_hangul(result)
    return result


def compose_hangul(text: str) -> str:
    """Join Hangul jamo into syllables, the way a Korean input method does.

    ``\u1100\u1161`` becomes ``\uac00``. A final consonant belongs to the syllable before
    it only when nothing that follows can start the next syllable, so ``\u1100\u1173\u1105``
    stays two syllables (\uadf8\u1105) and ``\u1112\u1161\u1102\u1100\u1173\u1105`` becomes
    \ud55c\uae00.
    """
    out = []
    cho = jung = jong = ""
    for index, char in enumerate(text):
        following = text[index + 1] if index + 1 < len(text) else ""
        can_end = not following or following not in _JUNG
        if jung and not jong and jung + char in _COMPOUNDS:
            jung = _COMPOUNDS[jung + char]
        elif jong and can_end and jong + char in _COMPOUNDS:
            jong = _COMPOUNDS[jong + char]
        elif char in _JONG and cho and jung and not jong and can_end:
            jong = char
        elif char in _CHO:
            if cho:
                out.append(_compose(cho, jung, jong) if jung else cho)
            cho, jung, jong = char, "", ""
        elif char in _JUNG and cho and not jung:
            jung = char
        else:
            if cho:
                out.append(_compose(cho, jung, jong) if jung else cho)
                cho = jung = jong = ""
            out.append(char)
    if cho:
        out.append(_compose(cho, jung, jong) if jung else cho)
    return "".join(out)


def _compose(cho: str, jung: str, jong: str) -> str:
    base = 0xAC00 + (_CHO.index(cho) * 21 + _JUNG.index(jung)) * 28
    if jong:
        base += _JONG.index(jong) + 1
    return chr(base)


def _in_script(char: str, script: str) -> bool:
    code = ord(char)
    for low, high in _SCRIPT_RANGES.get(script, ()):
        if low <= code <= high:
            return True
    return False


def _latin_word_score(text: str) -> float:
    words = _WORD.findall(text)
    if not words:
        return 0.0
    with_vowel = sum(1 for word in words if any(char.lower() in _LATIN_VOWELS for char in word))
    return with_vowel / len(words)


def score(text: str, layout: str) -> float:
    """How much ``text`` looks like natural text in ``layout``, from 0 to 1.

    For the non-Latin layouts this is the share of letters that belong to the layout's own
    script. For the Latin layouts the script test says nothing, so half the score comes
    from whether the words contain vowels: ``ghbdtn`` is Latin letters but not a word,
    ``hello`` is.
    """
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return 0.0
    script = SCRIPT.get(layout, "latin")
    if script == "latin":
        latin = sum(1 for char in letters if ord(char) < 0x0250)
        return 0.5 * (latin / len(letters)) + 0.5 * _latin_word_score(text)
    return sum(1 for char in letters if _in_script(char, script)) / len(letters)


@dataclass(frozen=True)
class Candidate:
    """One reading of a line: what it says if it was typed in ``from_layout``."""

    from_layout: str
    to_layout: str
    text: str
    score: float
    needs_ime: bool = False
    confidence: float = 0.0

    def __str__(self) -> str:
        return "%s -> %s (%.2f): %s" % (self.from_layout, self.to_layout, self.score, self.text)


def detect(text: str, limit: int = 5) -> list:
    """Rank the readings of ``text``, best first.

    A reading is a pair of layouts: the one that produced the text as it stands, and the one
    the typist meant. The reading where both are the same layout is always included, so
    "leave it alone" competes with the conversions instead of being assumed. Its score is
    the ordinary text plausibility score for the best-ranked source layout, with no bonus for
    being the identity. Conversions are tried only for source layouts meeting the coverage
    threshold; mixed-script lines are not split into spans and re-typed with different layouts.
    """
    if not text.strip():
        return []
    candidates = []
    for source in layout_names():
        candidates.append(Candidate(source, source, text, round(score(text, source), 3)))
        if coverage(text, source) < 0.99:
            continue
        for target in layout_names():
            if target == source:
                continue
            converted = convert(text, source, target)
            if converted == text:
                continue
            candidates.append(Candidate(source, target, converted, round(score(converted, target), 3)))

    best_by_text = {}
    for candidate in candidates:
        kept = best_by_text.get(candidate.text)
        rank = (candidate.score, candidate.from_layout != candidate.to_layout, candidate.from_layout == "us")
        kept_rank = (0.0, False, False) if kept is None else (
            kept.score,
            kept.from_layout != kept.to_layout,
            kept.from_layout == "us",
        )
        if kept is None or rank > kept_rank:
            best_by_text[candidate.text] = candidate
    ranked = sorted(
        best_by_text.values(),
        key=lambda candidate: (
            -candidate.score,
            candidate.from_layout != candidate.to_layout,
            candidate.from_layout != "us",
            candidate.from_layout,
            candidate.to_layout,
        ),
    )

    from ._pinyin import looks_like_pinyin

    if looks_like_pinyin(text):
        # Pinyin typed with no input method is a real reading of the line, not a fallback.
        ranked.append(Candidate("us", "zh", text, 1.0, needs_ime=True))
        ranked.sort(
            key=lambda candidate: (
                -candidate.score,
                not candidate.needs_ime,
                candidate.from_layout != candidate.to_layout,
                candidate.from_layout != "us",
            )
        )
    ranked = [
        Candidate(c.from_layout, c.to_layout, c.text, c.score, c.needs_ime,
                  round(max(0.0, c.score - _next_score(ranked, c)), 3))
        for c in ranked
    ]
    return ranked[:limit]


def _next_score(ranked: list, candidate) -> float:
    """The best score among the other readings, for the confidence margin."""
    return max(
        [c.score for c in ranked if c.to_layout != candidate.to_layout] or [0.0]
    )


def recover(text: str, target: str = "", source: str = "") -> str:
    """Return the reading of ``text`` that the typist most likely meant.

    Without a target this only fires when one reading clearly wins: text that already reads
    well is returned unchanged, and so is text that several layouts could equally explain,
    because a wrong guess is worse than no guess. Pass ``target`` (and ``source``, the
    layout that was actually active, which defaults to US) when you know what was meant;
    the keys are then re-typed exactly as asked and the result is returned only if it is in
    the target's own script.
    """
    if not text.strip():
        return text
    if target:
        origin = source or _guess_source(text)
        converted = convert(text, origin, target)
        return converted if score(converted, target) >= 0.8 else text
    from ._layout import fix_layout, looks_mislaid

    if looks_mislaid(text):
        # The Arabic table has tells ("]", ";" and friends) that no other layout explains,
        # so a line carrying them is not ambiguous.
        return fix_layout(text)
    ranked = detect(text, limit=12)
    if not ranked:
        return text
    best = ranked[0]
    if best.needs_ime or best.from_layout == best.to_layout:
        return text
    identity = next((c for c in ranked if c.from_layout == c.to_layout), None)
    if identity is not None:
        if identity.score >= 0.95 or best.score - identity.score < 0.15:
            return text
    if best.score < 0.8:
        return text
    rivals = [c for c in ranked[1:] if c.to_layout != best.to_layout and c.score >= best.score - 0.02]
    if rivals:
        return text
    return best.text


def _guess_source(text: str) -> str:
    """The layout that most likely produced ``text`` as it stands."""
    best = ""
    best_key = (-1.0, -1.0)
    for name in layout_names():
        key = (coverage(text, name), -len(name))
        if key > best_key:
            best, best_key = name, key
    return best
