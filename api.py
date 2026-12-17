"""FastAPI backend: validates requests, runs the pipeline, stores history."""
import logging
from contextlib import asynccontextmanager
from typing import Literal, Optional

from fastapi import FastAPI, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import database
import pipeline
import translator
from language_detector import detect_code_mixing, detect_language
from text_preprocessor import normalize_text
from transliterator import TransliterationUnavailable, transliterate_text

logger = logging.getLogger("setu")

MAX_TEXT_CHARS = 1000  # moves to security.py in Stage 6

SourceLang = Literal["auto", "en", "hi", "gu", "mr"]
TargetLang = Literal["en", "hi", "gu", "mr"]
IndicLang = Literal["hi", "gu", "mr"]
Style = Literal["natural", "formal", "literal"]


# ---------- request and response shapes (Pydantic validates them) ----------

class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)
    source_lang: SourceLang = "auto"
    target_lang: TargetLang
    style: Style = "natural"
    save_history: bool = False


class TranslateResponse(BaseModel):
    translated_text: str
    source_lang_used: str
    target_lang: str
    style: str
    detected: dict
    code_mixed: dict
    tone: dict
    processed_input: str
    warnings: list[str]
    notes: list[str]
    history_id: Optional[int] = None


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)


class TransliterateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)
    target_lang: IndicLang


class FeedbackRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=500)
    source_lang: TargetLang
    target_lang: TargetLang
    style: Style
    translation_id: Optional[int] = Field(default=None, ge=1)


# ---------- the app ----------

@asynccontextmanager
async def lifespan(app):
    database.init_db()  # create tables on startup
    yield


app = FastAPI(title="Setu API", version="0.4.0", lifespan=lifespan)


@app.get("/health")
def health_check():
    """Tell callers that the backend is running."""
    return {
        "status": "ok",
        "service": "setu",
        "model_loaded": translator.load_model.cache_info().currsize > 0,
    }


@app.post("/translate", response_model=TranslateResponse)
def translate(body: TranslateRequest):
    result = pipeline.run_pipeline(body.text, body.source_lang, body.target_lang, body.style)
    result["history_id"] = None
    if body.save_history:
        try:
            result["history_id"] = database.save_translation(
                result["source_lang_used"], body.target_lang, body.style,
                body.text, result["translated_text"],
            )
        except database.DatabaseError:
            # The translation worked, so still return it.
            result["warnings"].append("History could not be saved.")
    # Log only metadata. Never log what the user typed.
    logger.info("translated %s->%s style=%s chars=%d", result["source_lang_used"],
                body.target_lang, body.style, len(body.text))
    return result


@app.post("/detect-language")
def detect(body: TextRequest):
    text = normalize_text(body.text)
    mixing = detect_code_mixing(text)
    return {
        "detected": detect_language(text),
        "code_mixed": {"is_code_mixed": mixing["is_code_mixed"],
                       "languages_found": mixing["languages_found"]},
    }


@app.post("/transliterate")
def transliterate(body: TransliterateRequest):
    text = normalize_text(body.text)
    return {"text": transliterate_text(text, body.target_lang)}


@app.post("/feedback")
def feedback(body: FeedbackRequest):
    feedback_id = database.save_feedback(
        body.rating, body.comment, body.source_lang, body.target_lang,
        body.style, body.translation_id,
    )
    return {"id": feedback_id}


@app.get("/history")
def history(limit: int = Query(default=20, ge=1, le=100)):
    return database.get_history(limit)


@app.delete("/history")
def delete_history():
    return {"deleted": database.delete_history()}


# ---------- error handling: safe messages, no internal details ----------

def error_response(status_code, message):
    return JSONResponse(status_code=status_code, content={"error": message})


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request, error):
    problems = [
        {"field": ".".join(str(part) for part in item["loc"] if part != "body"),
         "message": item["msg"]}
        for item in error.errors()
    ]  # the user's input is deliberately NOT included
    return JSONResponse(status_code=422,
                        content={"error": "Invalid request.", "details": problems})


@app.exception_handler(pipeline.InputError)
async def handle_input_error(request, error):
    return error_response(400, str(error))


@app.exception_handler(translator.UnsupportedLanguageError)
async def handle_unsupported_language(request, error):
    return error_response(400, str(error))


@app.exception_handler(translator.ModelUnavailableError)
async def handle_model_unavailable(request, error):
    logger.error("model unavailable: %s", error)
    return error_response(503, "The translation model is not available on this server.")


@app.exception_handler(TransliterationUnavailable)
async def handle_transliteration_unavailable(request, error):
    return error_response(503, "Transliteration is not available on this server.")


@app.exception_handler(database.DatabaseError)
async def handle_database_error(request, error):
    logger.error("database error: %s", error)
    return error_response(500, "A database error occurred.")


@app.exception_handler(Exception)
async def handle_unexpected_error(request, error):
    logger.exception("unexpected error")
    return error_response(500, "Internal server error.")