"""Shared AI logic: used by both the Streamlit app and the REST API."""
import base64
import io
import json
import os
import re

import anthropic
from PIL import Image, ImageOps

MODEL = os.environ.get("PLANT_MODEL", "claude-sonnet-5-5")

LANGUAGES = {
    "ar": "Egyptian-friendly Modern Standard Arabic (simple wording)",
    "en": "English",
}

PROMPT = """You are an expert botanist helping complete beginners care for plants.
Look at the image and respond with ONLY a JSON object (no markdown, no extra text).
Write all string values in {language}. Keep keys exactly as below, in English.

If the image does not clearly show a plant, return {{"is_plant": false}}.

Otherwise return:
{{
  "is_plant": true,
  "common_name": "...",
  "scientific_name": "...",
  "confidence": <integer 0-100>,
  "description": "1-2 simple sentences about the plant",
  "difficulty": "Easy | Medium | Hard (in {language})",
  "light": "how much light, and where to place it at home",
  "water": "how much and how often, with a simple way to check if it needs water",
  "temperature": "ideal range in °C",
  "humidity": "ideal level and how to achieve it",
  "soil": "best soil mix and pot tips",
  "fertilizer": "type of fertilizer, how often, and how much",
  "pet_safety": "safe or toxic to cats/dogs/children, in one sentence",
  "beginner_tips": ["3 to 5 short practical tips"],
  "common_problems": ["2 to 4 common problems with a one-line fix each"],
  "health_check": "short note on visible health issues in the photo (yellow leaves, pests, etc.), or that it looks healthy"
}}
If unsure between similar species, give the most likely one and lower the confidence."""


def prepare_image(raw: bytes) -> bytes:
    """Fix rotation, shrink and convert to JPEG for faster, cheaper analysis."""
    img = Image.open(io.BytesIO(raw))
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((1568, 1568))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return buf.getvalue()


def analyze_image(jpeg: bytes, language_name: str, api_key: str) -> dict:
    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                             "data": base64.b64encode(jpeg).decode()}},
                {"type": "text", "text": PROMPT.format(language=language_name)},
            ],
        }],
    )
    text = "".join(b.text for b in msg.content if b.type == "text")
    if msg.stop_reason == "max_tokens":
        raise RuntimeError("AI answer was cut off (max_tokens); try again")
    m = re.search(r"\{.*\}", text, re.S)  # tolerate fences / extra text
    if not m:
        raise ValueError(f"No JSON in model answer: {text[:200]!r}")
    return json.loads(m.group(0))
