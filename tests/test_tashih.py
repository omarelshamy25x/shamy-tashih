import doctest
import os
import subprocess
import sys
from pathlib import Path

import pytest

import shamy_tashih
from shamy_tashih import (
    convert,
    coverage,
    fix,
    fix_layout,
    fix_spacing,
    fix_variants,
    has_arabic,
    is_arabizi,
    looks_mislaid,
    squeeze_repeats,
    to_arabic_keys,
    to_ascii_digits,
    to_latin_keys,
)


ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def _run(*args, **kwargs):
    """Run the CLI as UTF-8 in both directions, whatever the platform's default is.

    On Windows the console default is cp1252, which cannot carry Arabic, so the bytes on
    both sides of the pipe have to be pinned explicitly.
    """
    kwargs.pop("text", None)
    return subprocess.run(*args, env=ENV, encoding="utf-8", errors="replace", **kwargs)

def test_docstrings_still_run():
    results = doctest.testmod(shamy_tashih, verbose=False)
    assert results.failed == 0
    assert results.attempted >= 2


# --- wrong keyboard layout -------------------------------------------------


@pytest.mark.parametrize(
    "word, keys",
    [
        ("한글", "gksrmf"),
        ("값", "rkqt"),
        ("닭", "ekfr"),
        ("깎", "RkR"),
        ("쌌", "TkT"),
        ("꽤", "Rho"),
        ("앉아", "dkswdk"),
        ("가사", "rktk"),
    ],
)
def test_hangul_round_trips_through_us_keys(word, keys):
    assert convert(word, "ko", "us") == keys
    assert convert(keys, "us", "ko") == word


def test_hangul_coverage_counts_each_syllable_once():
    assert coverage("한글", "ko") == 1.0
    assert coverage("값 x", "ko") == 0.5


def test_latin_layout_line_decodes_to_the_arabic_it_meant():
    assert fix_layout("thilm rw]d") == "\u0641\u0627\u0647\u0645\u0629 \u0642\u0635\u062f\u064a"


def test_layout_decoding_keeps_spaces_newlines_and_unknown_characters():
    assert fix_layout("hgsghl") == "\u0627\u0644\u0633\u0644\u0627\u0645"
    assert fix_layout("hgsghl\n") == "\u0627\u0644\u0633\u0644\u0627\u0645\n"
    assert fix_layout("thilm! rw]d") == "\u0641\u0627\u0647\u0645\u0629! \u0642\u0635\u062f\u064a"


def test_arabic_decodes_back_to_the_latin_keys():
    assert to_latin_keys("\u0641\u0627\u0647\u0645\u0629") == "thilm"
    assert to_latin_keys("\u0642\u0635\u062f\u064a") == "rw]d"


def test_layout_round_trip_both_directions():
    line = "thilm rw]d"
    assert to_latin_keys(to_arabic_keys(line)) == line


def test_fix_layout_accepts_an_explicit_reverse_direction():
    assert fix_layout("\u0641\u0627\u0647\u0645\u0629", direction="to_latin") == "thilm"


def test_fix_layout_rejects_an_unknown_direction():
    with pytest.raises(ValueError):
        fix_layout("thilm", direction="sideways")


def test_plain_english_is_not_mistaken_for_mislaid_arabic():
    for line in ("hello there", "the quick brown fox", "ship it", ""):
        assert looks_mislaid(line) is False


def test_a_line_with_a_layout_tell_is_recognised():
    assert looks_mislaid("thilm rw]d") is True
    assert looks_mislaid("hgsm;") is True


def test_a_line_with_non_layout_characters_is_not_recognised():
    assert looks_mislaid("thilm rw]d \u0645\u0631\u062d\u0628\u0627") is False


# --- keyboard variants -----------------------------------------------------


def test_persian_kaf_and_yeh_fold_to_arabic():
    assert fix_variants("\u06a9\u062a\u0627\u0628") == "\u0643\u062a\u0627\u0628"
    assert fix_variants("\u0645\u06cc\u062f\u0627\u0646") == "\u0645\u064a\u062f\u0627\u0646"


def test_heh_variants_fold_to_arabic_heh():
    assert fix_variants("\u06be\u0648") == "\u0647\u0648"
    assert fix_variants("\u06c1\u0648") == "\u0647\u0648"


def test_tatweel_and_invisible_marks_are_removed():
    assert fix_variants("\u0645\u0640\u0631\u0640\u062d\u0628\u0627") == "\u0645\u0631\u062d\u0628\u0627"
    assert fix_variants("\u0645\u0631\u200f\u062d\u200e\u0628\u0627") == "\u0645\u0631\u062d\u0628\u0627"


def test_digits_are_only_converted_when_asked_for():
    assert fix_variants("\u0662\u0660\u0662\u0666") == "\u0662\u0660\u0662\u0666"
    assert fix_variants("\u0662\u0660\u0662\u0666", digits=True) == "2026"
    assert fix_variants("\u06f2\u06f0\u06f2\u06f6", digits=True) == "2026"

def test_to_ascii_digits_converts_both_digit_blocks():
    assert to_ascii_digits("\u0662\u0660\u0662\u0666") == "2026"
    assert to_ascii_digits("\u06f2\u06f0\u06f2\u06f6") == "2026"
    assert to_ascii_digits("2026") == "2026"

def test_to_ascii_digits_changes_nothing_but_digits():
    assert to_ascii_digits("") == ""
    assert to_ascii_digits("abc \u0662") == "abc 2"
    # Unlike fix_variants(digits=True), letters and marks are left untouched.
    assert to_ascii_digits("\u0645\u0640\u0631\u06a9") == "\u0645\u0640\u0631\u06a9"

def test_ordinary_arabic_survives_variant_folding():
    line = "\u0645\u0631\u062d\u0628\u0627 \u0628\u0643 \u0641\u064a \u0627\u0644\u0642\u0627\u0647\u0631\u0629"
    assert fix_variants(line) == line


# --- spacing and repeats ---------------------------------------------------


def test_three_or_more_repeated_letters_collapse():
    assert squeeze_repeats("\u0643\u062a\u0627\u0627\u0627\u0628") == "\u0643\u062a\u0627\u0628"
    assert squeeze_repeats("nooo") == "no"


def test_two_repeated_letters_are_left_alone():
    assert squeeze_repeats("\u0627\u0644\u0644\u0647") == "\u0627\u0644\u0644\u0647"
    assert squeeze_repeats("book") == "book"


def test_repeated_punctuation_is_not_collapsed():
    assert squeeze_repeats("wait...") == "wait..."


def test_space_before_punctuation_is_removed():
    assert fix_spacing("\u0645\u0631\u062d\u0628\u0627 , \u0643\u064a\u0641\u0643 ?") == "\u0645\u0631\u062d\u0628\u0627, \u0643\u064a\u0641\u0643?"


def test_runs_of_spaces_collapse_to_one():
    assert fix_spacing("a   b") == "a b"


def test_lines_and_their_trailing_spaces():
    assert fix_spacing("a   \nb  \n") == "a\nb\n"


# --- detection -------------------------------------------------------------


def test_has_arabic():
    assert has_arabic("\u0645\u0631\u062d\u0628\u0627") is True
    assert has_arabic("hello") is False


def test_arabizi_is_recognised():
    for line in ("3ayez a2ol 7aga", "ana mesh 3aref", "el donya 5las"):
        assert is_arabizi(line) is True


def test_plain_english_and_arabic_are_not_arabizi():
    for line in ("hello there", "the year 2026", "\u0645\u0631\u062d\u0628\u0627 \u0628\u0643"):
        assert is_arabizi(line) is False


# --- the umbrella function -------------------------------------------------


def test_fix_leaves_arabizi_exactly_as_written():
    assert fix("3ayez a2ol 7aga") == "3ayez a2ol 7aga"


def test_fix_leaves_plain_english_alone():
    assert fix("hello there, how are you?") == "hello there, how are you?"


def test_fix_does_not_change_layout_unless_asked():
    assert fix("thilm rw]d") == "thilm rw]d"
    assert fix("thilm rw]d", layout=True) == "\u0641\u0627\u0647\u0645\u0629 \u0642\u0635\u062f\u064a"


def test_fix_does_not_touch_english_even_with_layout_on():
    assert fix("hello there", layout=True) == "hello there"


def test_fix_combines_every_repair():
    line = "\u0643\u062a\u0627\u0627\u0627\u0628   ,  \u0645\u0640\u0631\u062d\u0628\u0627"
    assert fix(line) == "\u0643\u062a\u0627\u0628, \u0645\u0631\u062d\u0628\u0627"


def test_fix_rejects_non_text():
    with pytest.raises(TypeError):
        fix(42)


@pytest.mark.parametrize(
    "text, options, changed",
    [
        ("thilm rw]d", {"layout": True}, {"layout"}),
        ("thilm rw]d", {}, set()),
        ("hello there", {"layout": True}, set()),
        ("كتاااب", {}, {"repeats"}),
        ("کتاب", {}, {"variants"}),
        ("صباح  الخير !", {}, {"spacing"}),
        ("كـتاااب   !", {}, {"variants", "repeats", "spacing"}),
        ("٢٠٢٦", {}, set()),
        ("٢٠٢٦", {"digits": True}, {"variants"}),
        ("3ayez  a2ol 7aga", {"layout": True, "digits": True}, set()),
    ],
)
def test_report_identifies_the_steps_that_changed_text(text, options, changed):
    steps = ("layout", "variants", "repeats", "spacing")
    assert shamy_tashih.report(text, **options) == {step: step in changed for step in steps}


def test_report_rejects_non_text():
    with pytest.raises(TypeError, match=r"report\(\) expects a str"):
        shamy_tashih.report(42)


# --- command line ----------------------------------------------------------


def test_cli_repairs_the_text_it_is_given():
    out = _run(
        [sys.executable, "-m", "shamy_tashih", "\u0643\u062a\u0627\u0627\u0627\u0628"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "\u0643\u062a\u0627\u0628"


def test_cli_decodes_layout_only_with_the_flag():
    plain = _run(
        [sys.executable, "-m", "shamy_tashih", "thilm rw]d"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert plain.stdout.strip() == "thilm rw]d"
    decoded = _run(
        [sys.executable, "-m", "shamy_tashih", "--layout", "thilm rw]d"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert decoded.stdout.strip() == "\u0641\u0627\u0647\u0645\u0629 \u0642\u0635\u062f\u064a"


@pytest.mark.parametrize("use_stdin", [False, True])
def test_cli_to_latin_prints_us_keys_without_a_layout_note(use_stdin):
    text = "فاهمة قصدي"
    out = _run(
        [sys.executable, "-m", "shamy_tashih", "--to-latin", *([] if use_stdin else [text])],
        input=text + "\n" if use_stdin else None,
        capture_output=True,
        check=True,
    )
    assert out.stdout == "thilm rw]d\n"
    assert out.stderr == ""


@pytest.mark.parametrize(
    "flags",
    [("--layout",), ("--to", "ar"), ("--from", ""), ("--detect",),
     ("--recover",), ("--layouts",), ("--digits",)],
)
def test_cli_to_latin_rejects_conflicting_options(flags):
    out = _run(
        [sys.executable, "-m", "shamy_tashih", "--to-latin", *flags],
        input="",
        capture_output=True,
    )
    assert out.returncode == 2
    assert f"--to-latin cannot be used with {flags[0]}" in out.stderr
    assert out.stdout == ""


def test_cli_reads_standard_input():
    out = _run(
        [sys.executable, "-m", "shamy_tashih"],
        input="\u0643\u062a\u0627\u0627\u0627\u0628\n",
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "\u0643\u062a\u0627\u0628"


def test_example_script_runs_directly_from_the_checkout(monkeypatch):
    # Keep installed copies and environment paths from masking checkout imports.
    monkeypatch.delitem(ENV, "PYTHONPATH", raising=False)
    out = _run(
        [sys.executable, "-S", "examples/fix_typos.py"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True,
        check=True,
    )
    assert "فاهمة قصدي" in out.stdout
