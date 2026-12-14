import pytest

import translator


def test_all_four_languages_have_codes():
    assert set(translator.LANGUAGE_CODES) == {"en", "hi", "gu", "mr"}


def test_same_language_is_rejected():
    with pytest.raises(translator.UnsupportedLanguageError):
        translator.translate_text("Hello", "en", "en")


def test_unsupported_language_is_rejected():
    with pytest.raises(translator.UnsupportedLanguageError):
        translator.translate_text("Hello", "en", "fr")


def test_empty_text_returns_empty_string():
    assert translator.translate_text("   ", "en", "hi") == ""


def test_text_is_translated_sentence_by_sentence(monkeypatch):
    calls = []

    def fake_translate_sentences(sentences, source_lang, target_lang):
        calls.append((list(sentences), source_lang, target_lang))
        return [sentence.upper() for sentence in sentences]

    monkeypatch.setattr(translator, "translate_sentences", fake_translate_sentences)
    result = translator.translate_text("Hello there. How are you?", "en", "hi")

    assert result == "HELLO THERE. HOW ARE YOU?"
    assert calls == [(["Hello there.", "How are you?"], "en", "hi")]