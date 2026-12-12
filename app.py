import os 
import requests
import streamlit as st

API_URL= os.getenv("SETU_API_URL","http://127.0.0.1:8000")

LANGUAGES=['English','Hindi','Gujarati','Marathi']
STYLES=['Natural','Formal','Literal']

st.set_page_config(page_title="Setu",layout="centered")


def backend_is_running():
    """Return True if the Fastapi backend answers /health."""

    try:
        response=requests.get(f"{API_URL}/health",timeout=3)
        return response.status_code==200
    except requests.exceptions.RequestException:
        return False


st.title("SETU")
st.caption("A Context-Aware Multilingual Translation System for Indian Languages")
st.write(
    "Setu translates between English, Hindi , Gujarati, Marathi," \
    "with attention to conversational context, code-mixed text and tone."
)

if backend_is_running():
    st.success("Backend connected")

else:
    st.error("Backend not reachable. Start it with: python -m uvicorn api:app --reload")


col_source,col_target=st.columns(2)

with col_source:
    source_language= st.selectbox("From",["Auto-Detect"] + LANGUAGES)

with col_target:
    target_language= st.selectbox("To",LANGUAGES,index=1)


style=st.selectbox("Translation style", STYLES)
text= st.text_area("Text to translate", height=150)


if st.button("Translate"):
    if not text.strip():
        st.warning("Please enter some text.")
    else:
        st.info("The translatiom engine is added in stage 2.")