# Changelog

## 0.2.0

- Widened the library from Arabic only to any pair of layouts: `convert`, `detect` and
  `recover` work between every layout in the tables, in either direction.
- Added layout tables for US, Spanish, French AZERTY, German QWERTZ, Turkish, Polish,
  Arabic, Persian, Hebrew, Russian, Ukrainian, Greek, Thai, Devanagari and Korean
  Dubeolsik, generated from the CLDR keyboard data.
- Added Hangul jamo composition, so Korean comes out as syllables.
- Added pinyin detection for Chinese typed with no input method, reported as a candidate
  that needs an input method rather than guessed at.
- Kept the Arabic cleanup as the Arabic module: `fix`, `fix_layout`, variants, spacing.

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[semantic versioning](https://semver.org/).

## [Unreleased]

### Added

- `--to-latin` prints the US keys that produce Arabic-layout text (#3).
- `report()` identifies which repair steps changed a line of text (#2).

## [0.1.0] - 2026-12-06

### Added

- `fix_layout()` decodes text typed with the wrong keyboard layout, in both directions,
  and `looks_mislaid()` says whether a Latin line is Arabic typed with the Latin layout
  active.
- `fix_variants()` folds Persian and Urdu lookalike letters to their Arabic forms and
  removes tatweel, zero-width and bidi marks, with Arabic-Indic digit conversion behind a
  flag.
- `fix_spacing()` collapses runs of three or more identical letters, removes spaces before
  punctuation and squeezes runs of spaces, without touching line structure.
- `fix()` applies the safe repairs in one call, leaves Franco-Arabic (arabizi) and plain
  English untouched, and only decodes the layout when asked to.
- `python -m shamy_tashih "text"` and the `shamy-tashih` command, with `--layout`,
  `--digits` and standard-input support.
