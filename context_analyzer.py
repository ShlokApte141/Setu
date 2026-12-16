"""Tone detection and simple, rule-based style handling.

IMPORTANT: the translation model has no formality control. Everything here
is plain Python rules (no AI). Rules work on the text BEFORE translation
(source side), plus one tiny fix after it. They cover common cases only.
"""
import re

from text_preprocessor import clean_token

STYLES = ("natural", "formal", "literal")

INFORMAL_WORDS = {"bro", "dude", "yaar", "bhai", "hey", "yo", "lol", "gonna",
                  "wanna", "gotta", "thx", "pls", "plz", "btw", "yeah", "nope"}
FORMAL_WORDS = {"please", "kindly", "sir", "madam", "dear", "regards",
                "respected", "sincerely"}

# Chat shorthand -> normal words (used by natural and formal).
SHORTHAND = {"u": "you", "ur": "your", "pls": "please", "plz": "please",
             "thx": "thanks", "tmrw": "tomorrow", "gonna": "going to",
             "wanna": "want to", "gotta": "have to", "btw": "by the way"}

# Used by formal only.
CONTRACTIONS = {"don't": "do not", "can't": "cannot", "won't": "will not",
                "i'm": "I am", "i'll": "I will", "i've": "I have",
                "isn't": "is not", "aren't": "are not", "doesn't": "does not",
                "didn't": "did not", "wasn't": "was not", "couldn't": "could not",
                "wouldn't": "would not", "shouldn't": "should not", "let's": "let us"}
CASUAL_TO_FORMAL = {"thanks": "thank you", "yeah": "yes", "yep": "yes",
                    "nope": "no", "hey": "hello", "hi": "hello"}
ADDRESS_WORDS = ("bro", "dude", "yaar", "bhai")

# Model output fix (natural and formal): literal greeting -> everyday greeting.
GUJARATI_GREETING_FIXES = [("કેવી રીતે છો", "કેમ છો")]


def analyze_tone(text):
    """Guess the tone from marker words: informal, formal or neutral."""
    tokens = [clean_token(token) for token in text.split()]
    informal = [token for token in tokens if token in INFORMAL_WORDS]
    formal = [token for token in tokens if token in FORMAL_WORDS]
    if "thank you" in text.lower():
        formal.append("thank you")

    if len(informal) > len(formal):
        tone = "informal"
    elif len(formal) > len(informal):
        tone = "formal"
    else:
        tone = "neutral"
    return {"tone": tone, "signals": informal + formal}


def _replace_words(text, mapping):
    """Replace whole words from a dictionary, keeping a leading capital."""
    words = sorted(mapping, key=len, reverse=True)
    pattern = re.compile(
        r"(?<![\w'])(" + "|".join(re.escape(word) for word in words) + r")(?![\w'])",
        re.IGNORECASE,
    )

    def swap(match):
        original = match.group(0)
        replacement = mapping[original.lower()]
        if original[0].isupper():
            replacement = replacement[0].upper() + replacement[1:]
        return replacement

    return pattern.sub(swap, text)


def _drop_address_words(text):
    """Remove words like 'bhai' / 'yaar' / 'bro' (with a trailing comma)."""
    cleaned = re.sub(r"\b(?:" + "|".join(ADDRESS_WORDS) + r")\b\s*,?\s*", "",
                     text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+([?!.,;:])", r"\1", cleaned).strip()
    if cleaned and text[:1].isupper():
        cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned


def apply_style(text, style):
    """Apply source-side rules. Returns (new_text, list_of_notes)."""
    if style not in STYLES:
        raise ValueError(f"Unknown style: {style}")
    notes = []
    if style == "literal":
        return text, notes  # untouched on purpose

    updated = _replace_words(text, SHORTHAND)
    if updated != text:
        notes.append("expanded chat shorthand")
    text = updated

    if style == "formal":
        for mapping, note in ((CONTRACTIONS, "expanded contractions"),
                              (CASUAL_TO_FORMAL, "replaced casual words")):
            updated = _replace_words(text, mapping)
            if updated != text:
                notes.append(note)
            text = updated
        updated = _drop_address_words(text)
        if updated != text:
            notes.append("removed address words (bhai, yaar, bro, dude)")
        text = updated
    return text, notes


def polish_output(text, target_lang, style):
    """Tiny fixes on the model output. Returns (new_text, list_of_notes)."""
    notes = []
    if style == "literal" or target_lang != "gu":
        return text, notes
    for wrong, right in GUJARATI_GREETING_FIXES:
        if wrong in text:
            text = text.replace(wrong, right)
            notes.append("replaced literal Gujarati greeting with the everyday one")
    return text, notes


KNOWN_PHRASES = {
    ("gu", "en"): {"તમે કેમ છો": "How are you?", "કેમ છો": "How are you?"},
    ("gu", "hi"): {"તમે કેમ છો": "आप कैसे हैं?", "કેમ છો": "आप कैसे हैं?"},
    ("gu", "mr"): {"તમે કેમ છો": "तुम्ही कसे आहात?", "કેમ છો": "तुम्ही कसे आहात?"},
}


def lookup_phrase(text, source_lang, target_lang):
    """Return a hand-written translation if the whole text is a known phrase."""
    key = " ".join(clean_token(token) for token in text.split())
    return KNOWN_PHRASES.get((source_lang, target_lang), {}).get(key)