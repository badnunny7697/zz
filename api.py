"""Grid Plant REST API: POST a plant photo, get full plant info as JSON."""
import hmac
import logging
import os

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from core import LANGUAGES, analyze_image, prepare_image

MAX_BYTES = 10 * 1024 * 1024
ALLOWED = {"image/jpeg", "image/png", "image/webp"}

app = FastAPI(title="Grid Plant API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def check_key(x_api_key: str | None = Header(None)):
    """Optional client auth: enforced only if APP_API_KEY is set."""
    required = os.environ.get("APP_API_KEY")
    if required and not hmac.compare_digest(x_api_key or "", required):
        raise HTTPException(401, "Invalid or missing X-API-Key")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze", dependencies=[Depends(check_key)])
def analyze(image: UploadFile = File(...), lang: str = Form("en")):
    if lang not in LANGUAGES:
        raise HTTPException(400, f"lang must be one of {list(LANGUAGES)}")
    if image.content_type not in ALLOWED:
        raise HTTPException(415, "Use JPG, PNG or WEBP")
    raw = image.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Image larger than 10 MB")
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise HTTPException(500, "Server is missing ANTHROPIC_API_KEY")
    try:
        jpeg = prepare_image(raw)
    except Exception:
        raise HTTPException(400, "Could not read the image")
    try:
        return analyze_image(jpeg, LANGUAGES[lang], key)
    except Exception:
        logging.exception("analysis failed")
        raise HTTPException(502, "AI analysis failed, try again")
