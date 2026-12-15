import re
import string

# Punctuation to strip from the edges of a word (includes the Hindi danda).
EDGE_PUNCTUATION = string.punctuation + "।॥“”‘’…"


def get_script(character):
    """Return 'devanagari', 'gujarati', 'latin' or 'other' for one character."""
    code = ord(character)  # every character has a Unicode number
    if 0x0900 <= code <= 0x097F:   # Devanagari block (Hindi, Marathi)
        return "devanagari"
    if 0x0A80 <= code <= 0x0AFF:   # Gujarati block
        return "gujarati"
    if character.isascii() and character.isalpha():  # a-z, A-Z
        return "latin"
    return "other"


def count_scripts(text):
    """Count characters per script, e.g. {'devanagari': 0, 'gujarati': 0, 'latin': 5}."""
    counts = {"devanagari": 0, "gujarati": 0, "latin": 0}
    for character in text:
        script = get_script(character)
        if script in counts:
            counts[script] += 1
    return counts


def normalize_text(text):
    """Clean chat-style noise: '!!!!!' -> '!!', 'soooo' -> 'soo', extra spaces."""
    text = re.sub(r"([!?.])\1{2,}", r"\1\1", text)    # repeated punctuation
    text = re.sub(r"([^\W\d_])\1{3,}", r"\1\1", text)  # repeated LETTERS only
    text = re.sub(r"\s+", " ", text)                   # collapse whitespace
    text = re.sub(r"\s+([?!.,;:।])", r"\1", text)      # "you ?" -> "you?"
    text = re.sub(r"([,;!?])(?=[^\W\d_])", r"\1 ", text)  # "shlok,aur" -> "shlok, aur"
    return text.strip()


def split_sentences(text):
    """Split after . ? ! or the Hindi danda (।)."""
    pieces = re.split(r"(?<=[.!?।])\s+", text.strip())
    return [piece for piece in pieces if piece]


def clean_token(token):
    """Strip edge punctuation and lowercase: 'Hain,' -> 'hain'."""
    return token.strip(EDGE_PUNCTUATION).lower()