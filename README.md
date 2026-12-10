# 🌿 Grid Plant

Streamlit app: take or upload a plant photo, get the plant name, light, water, soil,
fertilizer, temperature, humidity, pet safety, and beginner tips (Arabic / English).

## Run locally
```bash
pip install -r requirements.txt
mkdir -p .streamlit
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then put your key inside
streamlit run app.py
```

## Deploy (free) on Streamlit Community Cloud
1. Push this folder to a GitHub repo (do NOT commit secrets.toml).
2. On share.streamlit.io choose the repo and `app.py`.
3. In App settings → Secrets paste: `ANTHROPIC_API_KEY = "sk-ant-..."`

## Change the model
Edit `MODEL` at the top of `app.py`.

## REST API (for mobile apps / any client)
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
export APP_API_KEY="choose-a-secret"        # optional: clients must send X-API-Key
uvicorn api:app --host 0.0.0.0 --port 8000
```
Docs: http://localhost:8000/docs

```bash
curl -X POST http://localhost:8000/analyze \
  -H "X-API-Key: choose-a-secret" \
  -F "image=@plant.jpg" -F "lang=ar"          # lang: ar | en
```
Returns JSON: `is_plant, common_name, scientific_name, confidence, description, difficulty,
light, water, temperature, humidity, soil, fertilizer, pet_safety, beginner_tips,
common_problems, health_check`. If no plant is detected: `{"is_plant": false}`.
