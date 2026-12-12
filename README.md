# Setu

A Context-Aware Multilingual Translation System for Indian Languages.

**Status:** Stage 1 (foundation). Translation is not implemented yet.

## Run

    python -m pip install -r requirements.txt
    python -m uvicorn api:app --reload        # terminal 1
    python -m streamlit run app.py            # terminal 2

## Test

    python -m pytest