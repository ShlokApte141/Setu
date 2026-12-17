"""The Setu pipeline: connects every step, in order.

validate -> normalize -> detect -> style -> transliterate -> translate -> polish

Each step lives in its own module. This file only calls them in order and
collects what happened (warnings, notes) so the UI can show it.
"""
import translator
from context_analyzer import analyze_tone, apply_style, lookup_phrase, polish_output
from language_detector import detect_code_mixing, detect_language
from text_preprocessor import count_scripts, normalize_text
from transliterator import TransliterationUnavailable, transliterate_text

INDIAN_LANGUAGES = ("hi", "gu", "mr")


class InputError(ValueError):
    """The user's text cannot be processed. The message is safe to show."""


def pick_source_language(source_lang, detection, mixing):
    """Return (language_code, warnings). An explicit choice always wins."""
    if source_lang != "auto":
        return source_lang, []

    if mixing["is_code_mixed"]:
        votes = {lang: 0 for lang in INDIAN_LANGUAGES}
        for _, label in mixing["token_labels"]:
            if label in votes:
                votes[label] += 1
        best = max(votes, key=votes.get)
        if votes[best] > 0:
            return best, []
        return "hi", ["Mixed text: the Indian language is unclear, assuming Hindi."]

    if detection["language"] == "unknown":
        raise InputError("Could not detect the language of this text.")
    return detection["language"], []


def run_pipeline(text, source_lang="auto", target_lang="hi", style="natural",
                 translate_fn=None):
    """Translate text and report every decision made on the way."""
    translate_fn = translate_fn or translator.translate_text
    warnings, notes = [], []

    # 1. Validate (basic for now; security.py replaces this in Stage 6)
    if not isinstance(text, str) or not text.strip():
        raise InputError("Text must not be empty.")

    # 2. Normalize
    text = normalize_text(text)

    # 3. Detect language, code-mixing and tone
    detection = detect_language(text)
    mixing = detect_code_mixing(text)
    tone = analyze_tone(text)
    source, source_warnings = pick_source_language(source_lang, detection, mixing)
    warnings += source_warnings

    # 4. Style rules on the source text
    text, style_notes = apply_style(text, style)
    notes += style_notes

    # 5. Transliterate romanized Indian words into native script
    has_latin = count_scripts(text)["latin"] > 0
    if source in INDIAN_LANGUAGES and has_latin:
        try:
            converted = transliterate_text(
                text, source, only_known_indic=mixing["is_code_mixed"]
            )
            if converted != text:
                notes.append("transliterated romanized words to native script")
            text = converted
        except TransliterationUnavailable:
            warnings.append("Transliteration package missing; romanized text was sent as it is.")

    # 6. Translate (skip when both languages are the same, or the phrase is known)
    known_phrase = None if style == "literal" else lookup_phrase(text, source, target_lang)
    if source == target_lang:
        warnings.append("Source and target language are the same; nothing was translated.")
        translated = text
    elif known_phrase:
        translated = known_phrase
        notes.append("used the hand-written greeting table (model not called)")
    else:
        translated = translate_fn(text, source, target_lang)

    # 7. Polish the model output
    translated, polish_notes = polish_output(translated, target_lang, style)
    notes += polish_notes

    # 8. Basic output check (output_validator.py replaces this in Stage 6)
    if not translated.strip():
        raise RuntimeError("The translation came back empty.")

    return {
        "translated_text": translated,
        "source_lang_used": source,
        "target_lang": target_lang,
        "style": style,
        "detected": detection,
        "code_mixed": {"is_code_mixed": mixing["is_code_mixed"],
                       "languages_found": mixing["languages_found"]},
        "tone": tone,
        "processed_input": text,
        "warnings": warnings,
        "notes": notes,
    }