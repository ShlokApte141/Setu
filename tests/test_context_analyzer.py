import pytest

from context_analyzer import analyze_tone, apply_style, polish_output


def test_tone_informal():
    assert analyze_tone("Hey bro, wanna come?")["tone"] == "informal"


def test_tone_formal():
    assert analyze_tone("Dear sir, please send the report.")["tone"] == "formal"


def test_tone_neutral():
    assert analyze_tone("The weather is nice.")["tone"] == "neutral"


def test_literal_style_changes_nothing():
    text = "u gonna come? pls"
    assert apply_style(text, "literal") == (text, [])


def test_natural_expands_shorthand_only():
    text, notes = apply_style("Pls tell ur friend, I can't come", "natural")
    assert text == "Please tell your friend, I can't come"
    assert notes == ["expanded chat shorthand"]


def test_formal_expands_contractions_and_casual_words():
    text, _ = apply_style("Hey, I can't come, thanks!", "formal")
    assert text == "Hello, I cannot come, thank you!"


def test_formal_drops_address_words():
    text, notes = apply_style("Bhai, kal milte hain.", "formal")
    assert text == "Kal milte hain."
    assert "removed address words (bhai, yaar, bro, dude)" in notes


def test_unknown_style_is_rejected():
    with pytest.raises(ValueError):
        apply_style("hello", "poetic")


def test_gujarati_greeting_is_polished_in_natural_style():
    text, notes = polish_output("તમે કેવી રીતે છો?", "gu", "natural")
    assert text == "તમે કેમ છો?"
    assert len(notes) == 1


def test_gujarati_greeting_untouched_in_literal_style():
    text, notes = polish_output("તમે કેવી રીતે છો?", "gu", "literal")
    assert text == "તમે કેવી રીતે છો?"
    assert notes == []


def test_polish_does_nothing_for_other_languages():
    assert polish_output("तुम कैसे हो?", "hi", "natural") == ("तुम कैसे हो?", [])

def test_lookup_phrase_finds_gujarati_greeting():
    from context_analyzer import lookup_phrase
    assert lookup_phrase("તમે કેમ છો?", "gu", "en") == "How are you?"
    assert lookup_phrase("  કેમ છો ", "gu", "hi") == "आप कैसे हैं?"


def test_lookup_phrase_returns_none_for_other_text():
    from context_analyzer import lookup_phrase
    assert lookup_phrase("તમે કેમ છો, મજામાં?", "gu", "en") is None
    assert lookup_phrase("How are you?", "en", "gu") is None