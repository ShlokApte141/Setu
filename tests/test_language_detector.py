from language_detector import detect_code_mixing,detect_language

def test_english_sentence():
    assert detect_language("Hello, How are you?")["language"]=="en"

def test_gujarati_script():
    assert detect_language("આજે હવામાન ખૂબ સરસ છે")["language"]=="gu"

def test_hindi_devanagari():
    assert detect_language("आज मौसम बहुत अच्छा है")["language"]=="hi"

def test_marathi_devanagari():
    assert detect_language("आज हवामान खूप छान आहे")["language"]=="mr"

def test_devanagari_without_markers_is_low_confidence():
    result = detect_language("मौसम अच्छा")
    assert result["confidence"] == "low"


def test_romanized_hindi():
    result = detect_language("Bhai, kal milte hain. Aaj bahut din ho gaya tha")
    assert result["language"] == "hi"
    assert result["is_romanized"] is True


def test_no_letters_is_unknown():
    assert detect_language("12345 !!!")["language"] == "unknown"


def test_code_mixed_hinglish():
    result = detect_code_mixing("Bhai, kal milte hain. Aaj bahut hectic day tha!")
    assert result["is_code_mixed"] is True
    assert result["languages_found"] == ["en", "hi"]


def test_code_mixed_gujarati_english():
    result = detect_code_mixing("Hu kale office nahi avi saku because I am not feeling well.")
    assert result["is_code_mixed"] is True
    assert result["languages_found"] == ["en", "gu"]


def test_pure_english_is_not_code_mixed():
    assert detect_code_mixing("Where is the railway station?")["is_code_mixed"] is False

def test_code_mixed_with_missing_space_after_comma():
    from text_preprocessor import normalize_text
    text = normalize_text("My Name is shlok,aur main ek data scientist hoon.")
    result = detect_code_mixing(text)
    assert result["is_code_mixed"] is True
    assert result["languages_found"] == ["en", "hi"]