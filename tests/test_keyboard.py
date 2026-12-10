"""Tests for the cross-layout conversion, detection and recovery."""

import pytest

from shamy_tashih import (
    compose_hangul,
    convert,
    coverage,
    detect,
    layout_label,
    layout_names,
    looks_like_pinyin,
    recover,
    score,
)


def test_the_common_layouts_are_all_present():
    names = layout_names()
    for name in ["ar", "de", "el", "es", "fa", "fr", "he", "hi", "ko", "pl", "ru", "th", "tr", "uk", "us"]:
        assert name in names


def test_every_layout_has_a_label():
    for name in layout_names():
        assert layout_label(name)


def test_an_unknown_layout_is_a_clear_error():
    with pytest.raises(KeyError) as caught:
        layout_label("xx")
    assert "unknown layout" in str(caught.value)


@pytest.mark.parametrize(
    "text, source, target, expected",
    [
        ("ghbdtn", "us", "ru", "привет"),
        ("привет", "ru", "us", "ghbdtn"),
        ("thilm rw]d", "us", "ar", "فاهمة قصدي"),
        ("فاهمة قصدي", "ar", "us", "thilm rw]d"),
        ("hola", "us", "es", "hola"),
        ("hello", "us", "de", "hello"),
        ("gksrmf", "us", "ko", "한글"),
    ],
)
def test_conversion_goes_both_ways(text, source, target, expected):
    assert convert(text, source, target) == expected


def test_conversion_is_reversible_for_letters():
    for layout in ["ar", "ru", "el", "he", "th", "fa"]:
        latin = "hello world"
        there = convert(latin, "us", layout)
        assert convert(there, layout, "us") == latin


def test_characters_the_source_cannot_type_are_kept():
    assert convert("abc 123", "us", "ar").endswith("123")


def test_coverage_counts_what_a_layout_can_type():
    assert coverage("hello", "us") == 1.0
    assert coverage("hello", "ru") == 0.0


def test_hangul_composes_the_way_an_input_method_does():
    # The layouts produce compatibility jamo, which is what this joins.
    assert compose_hangul("\u314e\u314f\u3134") == "한"
    assert compose_hangul("\u3131\u3161") == "그"
    assert compose_hangul("한") == "한"


def test_hangul_keeps_a_trailing_consonant_with_its_syllable():
    assert compose_hangul(convert("dkssud", "us", "ko")) == "안녕"


def test_score_prefers_text_in_the_right_script():
    assert score("привет", "ru") == 1.0
    assert score("ghbdtn", "ru") == 0.0
    assert score("hello", "us") == 1.0
    assert score("ghbdtn", "us") < 0.7


def test_detect_ranks_the_arabic_reading_first_for_a_tell():
    best = detect("thilm rw]d", limit=1)[0]
    assert best.text == "فاهمة قصدي"
    assert best.to_layout == "ar"


def test_detect_keeps_the_identity_reading_in_the_list():
    readings = detect("hello there", limit=20)
    identity = [c for c in readings if c.from_layout == c.to_layout]
    assert identity
    assert identity[0].text == "hello there"


def test_detect_flags_pinyin_that_needs_an_input_method():
    readings = detect("nihao", limit=20)
    flagged = [c for c in readings if c.needs_ime]
    assert flagged
    assert flagged[0].text == "nihao"


def test_pinyin_detection_is_a_hint_not_a_verdict():
    assert looks_like_pinyin("wo xi huan ni")
    assert not looks_like_pinyin("ghbdtn")
    assert not looks_like_pinyin("hello there")


def test_recover_leaves_good_text_alone():
    assert recover("hello there") == "hello there"
    assert recover("مرحبا بكم") == "مرحبا بكم"


def test_recover_decodes_arabic_tells_without_a_target():
    assert recover("thilm rw]d") == "فاهمة قصدي"


@pytest.mark.parametrize(
    "text",
    [
        "[kt,",   # хлеб
        ";er",    # жук
        "c]tpl",  # съезд
        "'[j",    # эхо
    ],
)
def test_recover_does_not_guess_arabic_for_ambiguous_russian_tells(text):
    # detect() can see equally plausible Russian and Arabic readings. Leave the
    # original text alone rather than silently choosing the wrong language.
    assert recover(text) == text


def test_recover_refuses_to_guess_between_rival_layouts():
    assert recover("ghbdtn") == "ghbdtn"


def test_recover_with_a_target_is_exact():
    assert recover("ghbdtn", target="ru") == "привет"
    assert recover("thilm rw]d", target="ar") == "فاهمة قصدي"


def test_recover_with_a_target_always_converts():
    # An explicit target is an instruction, not a guess: the keys are re-typed as asked.
    assert recover("hello there", target="ru") == convert("hello there", "us", "ru")


def test_empty_text_is_returned_unchanged():
    for function in (recover,):
        assert function("") == ""
        assert function("   ") == "   "


def test_detect_returns_nothing_for_blank_text():
    assert detect("") == []
    assert detect("  \n ") == []


def test_detect_keeps_identity_for_lines_with_untypable_characters():
    for text in ("مرحبا hello", "hello 😀", "prix 5€"):
        best = detect(text)[0]
        assert best.from_layout == best.to_layout
        assert best.text == text
        if text == "مرحبا hello":
            assert best.score == 0.75
        assert recover(text) == text


def test_detect_can_be_indexed_for_a_line_with_an_emoji():
    assert detect("hello 😀")[0].text == "hello 😀"
