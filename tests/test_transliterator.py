import pytest
from transliterator import transliterate_text,transliterate_word


def test_namaste_to_hindi():
    assert transliterate_word("namaste", "hi") == "नमस्ते"


def test_common_gujarati_words_use_dictionary():
    assert transliterate_text("tame kem cho", "gu") == "તમે કેમ છો"

def test_same_word_differs_by_language():
    assert transliterate_word("nahi", "hi") == "नहीं"
    assert transliterate_word("nahi", "mr") == "नाही"


def test_english_words_are_left_alone():
    assert transliterate_text("Hello namaste", "hi") == "Hello नमस्ते"


def test_punctuation_is_kept():
    assert transliterate_text("Namaste!", "hi") == "नमस्ते!"


def test_unknown_words_stay_in_code_mixed_mode():
    assert transliterate_text("Shlok kal", "hi", only_known_indic=True) == "Shlok कल"


def test_code_mixed_hinglish_sentence():
    result = transliterate_text(
        "Bhai, kal milte hain. Aaj bahut hectic day tha!", "hi", only_known_indic=True
    )
    assert result == "भाई, कल मिलते हैं. आज बहुत hectic day था!"


def test_unsupported_language_raises():
    with pytest.raises(ValueError):
        transliterate_text("namaste", "ta")

def test_main_means_i_when_the_sentence_is_clearly_hindi():
    result = transliterate_text("aur main ek hoon", "hi", only_known_indic=True)
    assert result == "और मैं एक हूँ"


def test_main_stays_english_in_an_english_sentence():
    assert transliterate_text("the main road", "hi", only_known_indic=True) == "the main road"