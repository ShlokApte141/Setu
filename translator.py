"Translation with a pretrained model (NLLB-200 distilled, 600M)."
import os
import threading
from functools import lru_cache

from text_preprocessor import split_sentences

MODEL_NAME = os.getenv("SETU_MODEL_NAME", "facebook/nllb-200-distilled-600M")
MODEL_REVISION = os.getenv("SETU_MODEL_REVISION","f8d333a098d19b4fd9a8b18f94170487ad3f821d") or None  # pin a commit later
REQUIRE_SAFETENSORS = os.getenv("SETU_REQUIRE_SAFETENSORS", "false").lower() == "true"


LANGUAGE_CODES = {
    "en": "eng_Latn",
    "hi": "hin_Deva",
    "gu": "guj_Gujr",
    "mr": "mar_Deva",
}

MAX_INPUT_TOKENS = 256
MAX_NEW_TOKENS = 256


_generate_lock = threading.Lock()


class ModelUnavailableError(RuntimeError):
    """The model or its libraries could not be loaded."""


class UnsupportedLanguageError(ValueError):
    """The requested language pair is not supported."""


def check_languages(source_lang, target_lang):
    """Raise UnsupportedLanguageError unless the pair can be translated."""
    for code in (source_lang, target_lang):
        if code not in LANGUAGE_CODES:
            raise UnsupportedLanguageError(f"Unsupported language: {code}")
    if source_lang == target_lang:
        raise UnsupportedLanguageError("Source and target language are the same.")


def get_device():
    """'cuda' if a GPU is available, otherwise 'cpu' (SETU_DEVICE overrides)."""
    import torch
    forced = os.getenv("SETU_DEVICE")
    if forced:
        return forced
    return "cuda" if torch.cuda.is_available() else "cpu"


@lru_cache(maxsize=1)
def load_model():
    """Load tokenizer + model once and reuse them (lru_cache = a simple cache)."""
    try:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as error:
        raise ModelUnavailableError(
            "PyTorch/Transformers are not installed. See requirements-ml.txt."
        ) from error

    device = get_device()
    dtype = torch.float16 if device == "cuda" else torch.float32
    try:
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, revision=MODEL_REVISION)
        model = AutoModelForSeq2SeqLM.from_pretrained(
            MODEL_NAME,
            revision=MODEL_REVISION,
            dtype=dtype,
            # True = refuse pickle .bin files; None = use safetensors if available
            use_safetensors=True if REQUIRE_SAFETENSORS else None,
        ).to(device)
    except Exception as error:
        raise ModelUnavailableError(f"Could not load model {MODEL_NAME}.") from error
    model.eval()
    return tokenizer, model, device


def translate_sentences(sentences, source_lang, target_lang):
    """Translate a list of sentences in one batch. Returns a list of strings."""
    import torch
    tokenizer, model, device = load_model()
    target_id = tokenizer.convert_tokens_to_ids(LANGUAGE_CODES[target_lang])

    with _generate_lock:
        tokenizer.src_lang = LANGUAGE_CODES[source_lang]
        inputs = tokenizer(
            sentences, return_tensors="pt", padding=True,
            truncation=True, max_length=MAX_INPUT_TOKENS,
        ).to(device)
        with torch.no_grad():
            generated = model.generate(
                **inputs,
                forced_bos_token_id=target_id,  # tells the model the output language
                num_beams=4,
                max_new_tokens=MAX_NEW_TOKENS,
            )
    return [text.strip() for text in tokenizer.batch_decode(generated, skip_special_tokens=True)]


def translate_text(text, source_lang, target_lang):
    """Translate text (any length) sentence by sentence."""
    check_languages(source_lang, target_lang)
    sentences = split_sentences(text)
    if not sentences:
        return ""
    return " ".join(translate_sentences(sentences, source_lang, target_lang))