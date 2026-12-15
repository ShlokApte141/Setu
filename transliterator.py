"""Romanized text -> native script (Devanagari or Gujarati).

This is a simple, rule-based baseline. It is NOT a trained model, and it is
less accurate than AI4Bharat IndicXlit (which could not be installed, see
NOTES.md). Common words come from a small hand-written dictionary; every
other word goes through the `indic-transliteration` library (ITRANS scheme).
"""
from language_detector import label_token
from text_preprocessor import clean_token

# Target script for each supported language.
SUPPORTED_LANGUAGES = ("hi", "gu", "mr")

# Very common romanized words, spelled out correctly (hand-written).
COMMON_WORDS = {
    "hi": {
        "hai": "है", "hain": "हैं", "nahi": "नहीं", "nahin": "नहीं", "kal": "कल",
        "aaj": "आज", "bahut": "बहुत", "kya": "क्या", "mera": "मेरा", "meri": "मेरी",
        "mujhe": "मुझे", "tum": "तुम", "aap": "आप", "hum": "हम", "tha": "था",
        "thi": "थी", "kaise": "कैसे", "kyun": "क्यों", "acha": "अच्छा",
        "accha": "अच्छा", "theek": "ठीक", "yaar": "यार", "bhai": "भाई",
        "milte": "मिलते", "aur": "और", "lekin": "लेकिन", "abhi": "अभी",
        "chalo": "चलो", "hoon": "हूँ", "ek": "एक",
    },
    "gu": {
        "hu": "હું", "tame": "તમે", "tamne": "તમને", "mane": "મને", "mara": "મારા",
        "maro": "મારો", "mari": "મારી", "kale": "કાલે", "aaje": "આજે",
        "nathi": "નથી", "nahi": "નહીં", "che": "છે", "chhe": "છે", "chu": "છું",
        "chhu": "છું", "cho": "છો", "kem": "કેમ", "shu": "શું", "saru": "સારું",
        "saras": "સરસ", "avi": "આવી", "saku": "શકું", "javu": "જવું",
        "jaish": "જઈશ", "ame": "અમે", "ane": "અને", "bahu": "બહુ", "ek": "એક",
    },
    "mr": {
        "mi": "मी", "tumhi": "तुम्ही", "aahe": "आहे", "ahe": "आहे",
        "aahet": "आहेत", "ahet": "आहेत", "nahi": "नाही", "kay": "काय",
        "kaay": "काय", "kuthe": "कुठे", "kasa": "कसा", "kashi": "कशी",
        "udya": "उद्या", "majha": "माझा", "majhi": "माझी", "mala": "मला",
        "tula": "तुला", "ani": "आणि", "kiti": "किती", "khup": "खूप",
        "zala": "झाला", "aaj": "आज", "ek": "एक",
    },
}


# Hindi words that are ALSO English words ("main" = I). They are converted only
# when the sentence already has enough clear Hindi words, so a plain English
# sentence like "the main road" is left alone.
CONTEXT_WORDS = {"hi": {"main": "मैं"}}
MIN_CLEAR_WORDS_FOR_CONTEXT = 2


class TransliterationUnavailable(RuntimeError):
    """The indic-transliteration package is not installed."""


def transliterate_word(word, language):
    """Convert one romanized word, e.g. ('kem', 'gu') -> 'કેમ'."""
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")
    word = word.lower()
    if word in COMMON_WORDS[language]:
        return COMMON_WORDS[language][word]

    try:
        from indic_transliteration import sanscript
    except ImportError as error:
        raise TransliterationUnavailable(
            "Install the 'indic-transliteration' package."
        ) from error

    # The ITRANS scheme adds a halant to a final consonant ('kem' -> 'કેમ્').
    # Spoken Hindi/Gujarati/Marathi words usually end in a plain consonant,
    # so we add a final 'a' to get the normal spelling.
    if word[-1] not in "aeiou":
        word = word + "a"
    target_script = sanscript.GUJARATI if language == "gu" else sanscript.DEVANAGARI
    return sanscript.transliterate(word, sanscript.ITRANS, target_script)


def transliterate_text(text, language, only_known_indic=False):
    """Convert romanized words in a sentence; English words stay as they are.

    only_known_indic=True converts ONLY words found in our word lists. Use it
    for code-mixed text, so unknown words (names, English) are left alone.
    """
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language: {language}")

    # How many words in this sentence clearly belong to the target language?
    context_words = CONTEXT_WORDS.get(language, {})
    clear_words = sum(
        1 for token in text.split() if label_token(clean_token(token)) == language
    )

    converted = []
    for raw_token in text.split():
        core = clean_token(raw_token)
        if not core or not (core.isascii() and core.isalpha()):
            converted.append(raw_token)  # numbers, symbols, native script
            continue

        if core in context_words and clear_words >= MIN_CLEAR_WORDS_FOR_CONTEXT:
            start = raw_token.lower().find(core)
            converted.append(raw_token[:start] + context_words[core]
                             + raw_token[start + len(core):])
            continue

        label = label_token(core)
        if label == "en" or (only_known_indic and label == "unknown"):
            converted.append(raw_token)
            continue

        start = raw_token.lower().find(core)  # keep punctuation around the word
        prefix, suffix = raw_token[:start], raw_token[start + len(core):]
        converted.append(prefix + transliterate_word(core, language) + suffix)
    return " ".join(converted)