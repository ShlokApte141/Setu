from fastapi import FastAPI

# Create the application object. Uvicorn will run this object.
app = FastAPI(title="Setu API", version="0.1.0")


@app.get("/health")
def health_check():
    """Tell callers that the backend is running."""
    return {"status": "ok", "service": "setu", "stage": 1}