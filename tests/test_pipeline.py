import pytest

import pipeline
import transliterator


def make_fake_translator(calls):
    """A stand-in for the real model: records its inputs, returns fixed text."""
    def fake(text, source_lang, target_lang):
        calls.append((text, source_lang, target_lang))
        return "TRANSLATED"
    return fake


def test_plain_english_goes_straight_to_the_model():
    calls = []
    result = pipeline.run_pipeline("Hello, how are you?", "auto", "hi", "natural",
                                   translate_fn=make_fake_translator(calls))
    assert calls == [("Hello, how are you?", "en", "hi")]
    assert result["source_lang_used"] == "en"
    assert result["translated_text"] == "TRANSLATED"


def test_hinglish_is_transliterated_before_translation():
    calls = []
    result = pipeline.run_pipeline(
        "Bhai, kal milte hain. Aaj bahut hectic day tha!", "auto", "en", "natural",
        translate_fn=make_fake_translator(calls))
    assert result["source_lang_used"] == "hi"
    assert result["code_mixed"]["is_code_mixed"] is True
    assert calls[0][0] == "भाई, कल मिलते हैं. आज बहुत hectic day था!"
    assert "transliterated romanized words to native script" in result["notes"]


def test_gujarati_english_mix_uses_gujarati_as_source():
    calls = []
    pipeline.run_pipeline(
        "Hu kale office nahi avi saku because I am not feeling well.", "auto", "en",
        "natural", translate_fn=make_fake_translator(calls))
    assert calls[0][1] == "gu"
    assert calls[0][0] == "હું કાલે office નહીં આવી શકું because I am not feeling well."


def test_explicit_source_language_wins():
    calls = []
    pipeline.run_pipeline("Hello there", "en", "gu", "natural",
                          translate_fn=make_fake_translator(calls))
    assert calls[0][1] == "en"


def test_same_language_is_not_translated():
    calls = []
    result = pipeline.run_pipeline("Hello there", "en", "en", "natural",
                                   translate_fn=make_fake_translator(calls))
    assert calls == []
    assert result["translated_text"] == "Hello there"
    assert result["warnings"]


def test_empty_text_is_rejected():
    with pytest.raises(ValueError):
        pipeline.run_pipeline("   ", "auto", "hi", "natural",
                              translate_fn=make_fake_translator([]))


def test_undetectable_text_is_rejected():
    with pytest.raises(ValueError):
        pipeline.run_pipeline("12345 !!!", "auto", "hi", "natural",
                              translate_fn=make_fake_translator([]))


def test_formal_style_changes_the_text_sent_to_the_model():
    calls = []
    pipeline.run_pipeline("Hey, I can't come, thanks!", "auto", "hi", "formal",
                          translate_fn=make_fake_translator(calls))
    assert calls[0][0] == "Hello, I cannot come, thank you!"


def test_literal_style_sends_text_unchanged():
    calls = []
    pipeline.run_pipeline("Hey, I can't come, thanks!", "auto", "hi", "literal",
                          translate_fn=make_fake_translator(calls))
    assert calls[0][0] == "Hey, I can't come, thanks!"


def test_gujarati_greeting_polished_after_translation():
    result = pipeline.run_pipeline(
        "How are you?", "auto", "gu", "natural",
        translate_fn=lambda text, src, tgt: "તમે કેવી રીતે છો?")
    assert result["translated_text"] == "તમે કેમ છો?"


def test_missing_transliteration_package_gives_a_warning(monkeypatch):
    def broken(*args, **kwargs):
        raise transliterator.TransliterationUnavailable("missing")
    monkeypatch.setattr(pipeline, "transliterate_text", broken)

    calls = []
    result = pipeline.run_pipeline("tame kem cho", "auto", "en", "natural",
                                   translate_fn=make_fake_translator(calls))
    assert calls[0][0] == "tame kem cho"
    assert any("Transliteration package missing" in w for w in result["warnings"])


def test_model_failure_is_not_hidden():
    def broken_model(text, source_lang, target_lang):
        raise RuntimeError("model down")
    with pytest.raises(RuntimeError):
        pipeline.run_pipeline("Hello", "auto", "hi", "natural", translate_fn=broken_model)


def test_hinglish_with_missing_space_after_comma():
    calls = []
    result = pipeline.run_pipeline(
        "My Name is shlok,aur main ek data scientist hoon.", "auto", "en", "natural",
        translate_fn=make_fake_translator(calls))
    assert result["source_lang_used"] == "hi"
    assert calls[0][0] == "My Name is shlok, और मैं एक data scientist हूँ."


def test_gujarati_greeting_uses_the_table_and_skips_the_model():
    calls = []
    result = pipeline.run_pipeline("tame kem cho", "auto", "en", "natural",
                                   translate_fn=make_fake_translator(calls))
    assert result["translated_text"] == "How are you?"
    assert calls == []
    assert any("greeting table" in note for note in result["notes"])


def test_literal_style_bypasses_the_greeting_table():
    calls = []
    pipeline.run_pipeline("tame kem cho", "auto", "en", "literal",
                          translate_fn=make_fake_translator(calls))
    assert calls == [("તમે કેમ છો", "gu", "en")]