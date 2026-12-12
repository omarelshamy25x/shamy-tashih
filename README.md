# shamy-tashih

[![PyPI version](https://img.shields.io/pypi/v/shamy-tashih.svg)](https://pypi.org/project/shamy-tashih/)
[![Python versions](https://img.shields.io/pypi/pyversions/shamy-tashih.svg)](https://pypi.org/project/shamy-tashih/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![tests](https://github.com/omarelshamy25x/shamy-tashih/actions/workflows/tests.yml/badge.svg)](https://github.com/omarelshamy25x/shamy-tashih/actions/workflows/tests.yml)
[![docs](https://img.shields.io/badge/docs-shamy%20hub-d7613c)](https://omarelshamy25x.github.io/shamy/)

Recover text that was typed on the wrong keyboard layout, and clean up Arabic typos.

إصلاح النص المكتوب على تخطيط لوحة مفاتيح خاطئ، وتنظيف الأخطاء الشائعة.

A user forgets to switch the keyboard, types a sentence, and gets `thilm rw]d` or `ghbdtn`
instead of what they meant. This library turns it back: it knows where every key sits on
each layout, so it can re-type the same keys in the layout that was meant, in either
direction, between any two layouts it knows.

```python
>>> from shamy_tashih import convert, detect, recover
>>> convert("ghbdtn", "us", "ru")          # typed on a US layout, meant Russian
'привет'
>>> convert("привет", "ru", "us")          # and the other way round
'ghbdtn'
>>> convert("thilm rw]d", "us", "ar")
'فاهمة قصدي'
>>> recover("thilm rw]d")                  # no layout named: decide from the text
'فاهمة قصدي'
>>> detect("ghbdtn")[0]
us -> ar (1.00): لالايفى
```

Pure Python, no dependencies, no network. Python 3.8 and up.

## Install

```
pip install shamy-tashih
```

The other libraries in this family: shamy-arabic-nlp (normalization and Arabizi), shamy-huruf (spelling folding), shamy-tashkeel (vowel marks), shamy-tashih (typo repair), shamy-tarqim (punctuation), shamy-taqsim (clitics), shamy-arqam (digits and numbers), shamy-hijri (Umm al-Qura dates), shamy-waqt (relative time), shamy-jadwal (tables).

## What it does

Three functions, in the order you would reach for them.

`convert(text, from_layout, to_layout)` re-types `text` exactly: every character is looked
up in the source layout to find the key that produced it, and that key is read in the
target layout. Nothing is guessed, so it is safe on mixed text; characters the source
layout cannot type are copied through.

`detect(text, limit=5)` ranks the readings of a line when you do not know the source
layout. Each candidate carries the pair of layouts, the converted text, a `score` for how
much the result looks like text in the target layout, a `confidence` (how far ahead of the
next distinct reading it is) and `needs_ime` for the pinyin case below. The reading where
the text is already correct is one of the candidates, so "leave it alone" competes with the
conversions instead of being assumed. This identity reading is included even when no single
layout meets the 0.99 coverage threshold. Its score remains the ordinary text-plausibility
score for the best-ranked source layout, without an identity bonus (for example, `مرحبا hello`
gets `0.75`). Conversions are only tried for layouts meeting that threshold; a mixed-script
line is not split and converted span by span.

`recover(text, target="", source="")` picks one reading. With `target` it is an
instruction: the keys are re-typed in that layout. Without it, it only fires when one
reading clearly wins and returns the text unchanged otherwise, because a wrong guess is
worse than no guess. Text that already reads well is never changed.

Arabic also gets `fix()`, the cleanup that has nothing to do with the layout: keyboard
variant letters (ي/ی, ك/ک), invisible marks, tatweel, repeated letters and stray spaces.
`fix_layout()` is the Arabic-only shortcut, kept for compatibility with 0.1.0.

`report(text, layout=False, digits=False)` uses the same options as `fix()` and shows
which steps changed the text. For example, `report("كتاااب")` returns
`{"layout": False, "variants": False, "repeats": True, "spacing": False}`.

## Layouts

`us`, `es`, `fr` (AZERTY), `de` (QWERTZ), `tr`, `pl`, `ar`, `fa`, `he`, `ru`, `uk`, `el`,
`th`, `hi` (Devanagari), `ko` (Dubeolsik). The tables come from the CLDR keyboard data for
Windows, so they are the layouts a real Windows keyboard installs, not a hand-typed guess.
Korean is the exception: the CLDR file keeps no jamo, so the Dubeolsik table is written by
hand and the jamo are joined into syllables the way an input method does (`gksrmf` becomes
`한글`).

## What it does not do

- **It does not translate.** It gives back the same keys in another layout. If the result
  is not a sentence, the input was not mislaid text.
- **Chinese is only half-solved, and that is honest.** A Chinese user who types with no
  input method gets plain pinyin letters (`nihao`), and letters cannot be turned into
  characters without a dictionary and a language model. `detect` recognises the case and
  returns the pinyin flagged with `needs_ime=True`; `recover` leaves it alone. Everything
  else here works on scripts, not on meaning.
- **Ambiguity is reported, not hidden.** `ghbdtn` is valid input for several layouts and
  each conversion produces well-formed text in its own script, so `recover` refuses to pick
  one. Pass `target=` when you know what was meant, or read `detect` yourself.
- **The score is a shape test, not a language model.** For the non-Latin layouts it is the
  share of letters in the target's script; for Latin it adds a vowel check, because
  `ghbdtn` is Latin letters but not a word. It cannot tell Arabic words from Arabic-shaped
  noise.

## Command line

```
shamy-tashih "thilm rw]d"                 # Arabic cleanup
shamy-tashih --to ar "thilm rw]d"         # re-type the keys in Arabic
shamy-tashih --to-latin "فاهمة قصدي"       # show the US keys: thilm rw]d
shamy-tashih --to ru --from us "ghbdtn"   # ... and in Russian
shamy-tashih --detect "ghbdtn"            # rank the readings
shamy-tashih --layouts                    # list the layouts
echo "thilm rw]d" | shamy-tashih --to ar
```

Use `--to-latin` on its own with text or standard input. It cannot be combined
with `--layout`, `--to`, `--from`, `--detect`, `--recover`, `--layouts`, or `--digits`.

## Contributing

Good first issues are labelled in the tracker. Tests are plain pytest, no network:

```
pip install -e .[test]
pytest
```

## License

MIT.
