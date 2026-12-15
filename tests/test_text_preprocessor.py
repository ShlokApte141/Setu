from text_preprocessor import (
    clean_token,
    count_scripts,
    get_script,
    normalize_text,
    split_sentences,
)


def test_get_script_detects_each_script():
    assert get_script("a") == "latin"
    assert get_script("न") == "devanagari"
    assert get_script("ગ") == "gujarati"
    assert get_script("7") == "other"


def test_count_scripts_counts_latin_letters():
    counts = count_scripts("Hello world")
    assert counts["latin"] == 10
    assert counts["devanagari"] == 0


def test_count_scripts_mixed_text():
    counts = count_scripts("Hello नमस्ते")
    assert counts["latin"] == 5
    assert counts["devanagari"] > 0


def test_normalize_collapses_spaces_and_punctuation():
    assert normalize_text("Hello    world!!!!!") == "Hello world!!"


def test_normalize_shortens_repeated_letters():
    assert normalize_text("soooooo good") == "soo good"


def test_normalize_keeps_numbers_intact():
    assert normalize_text("Call 10000 now") == "Call 10000 now"


def test_split_sentences_english():
    assert split_sentences("Hello. How are you? Fine!") == ["Hello.", "How are you?", "Fine!"]


def test_split_sentences_hindi_danda():
    assert len(split_sentences("मैं ठीक हूँ। आप कैसे हैं?")) == 2


def test_clean_token_strips_punctuation_and_lowercases():
    assert clean_token("Hain,") == "hain"
    assert clean_token("है।") == "है"

def test_normalize_removes_space_before_punctuation():
    assert normalize_text("How are you ? Fine .") == "How are you? Fine."
    assert normalize_text("मैं ठीक हूँ ।") == "मैं ठीक हूँ।"

def test_normalize_adds_space_after_comma_before_a_letter():
    assert normalize_text("shlok,aur main") == "shlok, aur main"
    assert normalize_text("Hello,World!Yes") == "Hello, World! Yes"
    assert normalize_text("It costs 3,500 rupees") == "It costs 3,500 rupees"