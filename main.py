import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# Put your WeatherAPI key here (from Step 3)
WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY", "b0f76a1c4b35eec755c9648f6d84569e")

def get_mumbai_weather():
    """Fetches real-time weather and AQI data for Mumbai"""
    url = f"https://api.weatherapi.com/v1/current.json"
    params = {
        "key": WEATHER_API_KEY,
        "q": "Mumbai",
        "aqi": "yes"
    }
    r = requests.get(url, params=params, timeout=12)
    r.raise_for_status()
    return r.json()["current"]

def get_from_contexts(qr: dict, key: str):
    """Safely extracts parameters from Dialogflow's output contexts"""
    for ctx in qr.get("outputContexts", []) or []:
        p = ctx.get("parameters", {}) or {}
        if p.get(key):
            return p[key]
    return None

def df_response(text: str, chips=None):
    """Formats the response in the exact Custom Payload style required by the teacher"""
    msgs = [{"text": {"text": [text]}}]
    if chips:
        msgs.append({"payload": {"richContent": [[{"type": "chips", "options": chips}]]}})
    return jsonify({"fulfillmentText": text, "fulfillmentMessages": msgs})

@app.route("/", methods=["GET", "HEAD"])
def health():
    return "ok", 200

@app.post("/")
def webhook():
    req = request.get_json(force=True)
    qr = req.get("queryResult", {}) or {}
    params = qr.get("parameters", {}) or {}

    # 1. Pull the metric from current turn, fallback to contexts
    metric = params.get("weather_metric") or get_from_contexts(qr, "weather_metric") or "temperature"
    metric = str(metric).lower().strip()

    try:
        # 2. Fetch the real-time weather data
        data = get_mumbai_weather()
        
        # 3. Determine response based on chosen metric
        if "temp" in metric:
            answer = f"The current temperature in Mumbai is {data['temp_c']}°C."
        elif "aqi" in metric:
            epa_index = data['air_quality']['us-epa-index']
            answer = f"The Air Quality Index (US-EPA) in Mumbai is {epa_index}."
        elif "humid" in metric:
            answer = f"The humidity in Mumbai is currently {data['humidity']}%."
        elif "wind" in metric:
            answer = f"The wind speed in Mumbai is currently {data['wind_kph']} km/h."
        else:
            answer = f"Right now in Mumbai, it is {data['temp_c']}°C with {data['humidity']}% humidity."

        # 4. Return answer along with navigation chips to restart or check another metric
        return df_response(
            answer,
            chips=[
                {"text": "Check Mumbai Weather"},
                {"text": "Help"}
            ]
        )

    except Exception as e:
        return df_response(
            f"Sorry, I couldn't fetch Mumbai weather data right now. ({str(e)})",
            chips=[{"text": "Check Mumbai Weather"}]
        )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)