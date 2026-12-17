import os

import requests
import streamlit as st

# Where the backend lives. Can be changed with an environment variable.
API_URL = os.getenv("SETU_API_URL", "http://127.0.0.1:8000")

LANGUAGES = {"English": "en", "Hindi": "hi", "Gujarati": "gu", "Marathi": "mr"}
LANGUAGE_NAMES = {code: name for name, code in LANGUAGES.items()}
STYLES = ["Natural", "Formal", "Literal"]

st.set_page_config(page_title="Setu", layout="centered")


def call_api(method, path, **kwargs):
    """Call the backend. Returns (data, error_message); one of them is None."""
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=180, **kwargs)
    except requests.exceptions.RequestException:
        return None, "Backend not reachable. Start it with: python -m uvicorn api:app --reload"
    try:
        data = response.json()
    except ValueError:
        return None, "The backend sent an unreadable reply."
    if response.status_code >= 400:
        message = data.get("error", "Request failed.") if isinstance(data, dict) else "Request failed."
        for problem in (data.get("details", []) if isinstance(data, dict) else []):
            message += f" ({problem['field']}: {problem['message']})"
        return None, message
    return data, None


def language_name(code):
    return LANGUAGE_NAMES.get(code, code)


# ---------- header and backend status ----------
st.title("SETU")
st.caption("A Context-Aware Multilingual Translation System for Indian Languages")
st.write(
    "Setu translates between English, Hindi, Gujarati and Marathi, "
    "with attention to conversational context, code-mixed text and tone."
)

health, health_error = call_api("GET", "/health")
if health_error:
    st.error(health_error)
else:
    st.success("Backend connected")
    if not health["model_loaded"]:
        st.caption("The translation model loads on the first translation, which can take a while.")

# ---------- sidebar: optional history ----------
with st.sidebar:
    st.header("History")
    save_history = st.checkbox("Save my translations to history", value=False)
    if st.button("Show history"):
        items, error = call_api("GET", "/history", params={"limit": 20})
        if error:
            st.error(error)
        elif not items:
            st.info("No saved translations.")
        else:
            for item in items:
                # The label contains no user text; the text is shown with st.text (plain).
                with st.expander(f"#{item['id']}  {item['source_lang']} to {item['target_lang']}"):
                    st.text(item["source_text"])
                    st.text(item["translated_text"])
    confirm_delete = st.checkbox("I want to delete all saved history")
    if st.button("Delete history", disabled=not confirm_delete):
        deleted, error = call_api("DELETE", "/history")
        st.error(error) if error else st.success(f"Deleted {deleted['deleted']} item(s).")

# ---------- input ----------
col_source, col_target = st.columns(2)
with col_source:
    source_choice = st.selectbox("From", ["Auto-detect"] + list(LANGUAGES))
with col_target:
    target_choice = st.selectbox("To", list(LANGUAGES), index=1)
style_choice = st.selectbox("Translation style", STYLES)
text = st.text_area("Text to translate", height=150, max_chars=1000)

if st.button("Translate"):
    if not text.strip():
        st.warning("Please enter some text.")
    else:
        payload = {
            "text": text,
            "source_lang": "auto" if source_choice == "Auto-detect" else LANGUAGES[source_choice],
            "target_lang": LANGUAGES[target_choice],
            "style": style_choice.lower(),
            "save_history": save_history,
        }
        with st.spinner("Translating..."):
            data, error = call_api("POST", "/translate", json=payload)
        if error:
            st.session_state.pop("result", None)
            st.error(error)
        else:
            st.session_state["result"] = {"original": text, **data}

# ---------- result ----------
result = st.session_state.get("result")
if result:
    col_original, col_translated = st.columns(2)
    with col_original:  # disabled text areas show plain text, never HTML
        st.text_area("Original", result["original"], height=130, disabled=True)
    with col_translated:
        st.text_area("Translation", result["translated_text"], height=130, disabled=True)

    detected = result["detected"]
    st.write(
        f"**Detected:** {language_name(detected['language'])}"
        f"{' (romanized)' if detected['is_romanized'] else ''}, "
        f"confidence {detected['confidence']}  \n"
        f"**Translated from:** {language_name(result['source_lang_used'])}  \n"
        f"**Code-mixed:** {'yes' if result['code_mixed']['is_code_mixed'] else 'no'}  \n"
        f"**Tone:** {result['tone']['tone']}"
    )
    for warning in result["warnings"]:
        st.warning(warning)
    if result["notes"]:
        st.caption("Rules applied: " + "; ".join(result["notes"]))

    with st.form("feedback_form"):
        st.write("How was this translation?")
        rating = st.slider("Rating (1 = poor, 5 = excellent)", 1, 5, 4)
        comment = st.text_input("Comment (optional)", max_chars=500)
        if st.form_submit_button("Send feedback"):
            feedback = {
                "rating": rating,
                "comment": comment or None,
                "source_lang": result["source_lang_used"],
                "target_lang": result["target_lang"],
                "style": result["style"],
                "translation_id": result["history_id"],
            }
            _, error = call_api("POST", "/feedback", json=feedback)
            st.error(error) if error else st.success("Thank you for your feedback.")