# app.py - Flask + SocketIO backend for EdgeStress
import os
import csv
import pickle
from datetime import datetime
from collections import deque
from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO
import numpy as np
import pandas as pd
import requests

# Flask
app = Flask(__name__, static_folder="static", template_folder="templates")
socketio = SocketIO(app, cors_allowed_origins="*")

# Model paths (if you have models)
MODEL_PATH = "model/stress_model.pkl"
SCALER_PATH = "model/scaler.pkl"
ENCODER_PATH = "model/label_encoder.pkl"

# Try to load models if available, otherwise fallback
model = None
scaler = None
label_encoder = None
if os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH) and os.path.exists(ENCODER_PATH):
    with open(MODEL_PATH, "rb") as f: model = pickle.load(f)
    with open(SCALER_PATH, "rb") as f: scaler = pickle.load(f)
    with open(ENCODER_PATH, "rb") as f: label_encoder = pickle.load(f)
    print("Model + scaler + encoder loaded")
else:
    print("Model files not found: continuing without ML model (using physiologic fallback)")

# Data buffer and logs
BUFFER_SIZE = 5
recent_readings = deque(maxlen=BUFFER_SIZE)

os.makedirs("logs", exist_ok=True)
LOG_FILE = os.path.join("logs", "logs.csv")
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "GSR", "BPM", "HRV", "Stress_Index", "Stress_Level"])

# Prediction function (works with or without model)
def predict_stress(gsr, bpm, hrv=0):
    try:
        # If model exists, use it for base index
        if model is not None and scaler is not None and label_encoder is not None:
            scaled = scaler.transform([[gsr, bpm]])
            probs = model.predict_proba(scaled)[0]
            prob_dict = dict(zip(label_encoder.classes_, probs))
            base_index = int(
                (prob_dict.get("Low",0) * 25) +
                (prob_dict.get("Normal",0) * 60) +
                (prob_dict.get("High",0) * 95)
            )
        else:
            # fallback base_index from simple physiologic heuristics
            base_index = int(min(100, max(20, (bpm - 50) * 0.8 + gsr*60)))

        # physiologic blend
        scaled_gsr = min(1.5, max(0.0, gsr)) / 1.5
        scaled_bpm = min(130, max(40, bpm)) / 130
        scaled_hrv = min(120, max(0, hrv)) / 120
        physio_factor = (scaled_gsr * 0.5 + scaled_bpm * 0.3 + (1 - scaled_hrv) * 0.2) * 100

        stress_index = int(0.7 * base_index + 0.3 * physio_factor)
        stress_index = max(0, min(100, stress_index))

        if stress_index < 40:
            label = "Low"
        elif stress_index < 70:
            label = "Normal"
        else:
            label = "High"
        return label, stress_index
    except Exception as e:
        print("Prediction error:", e)
        return "Unknown", 50

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/data", methods=["POST"])
def receive_data():
    try:
        data = request.get_json() or {}
        gsr = float(data.get("gsr", 0))
        bpm = float(data.get("bpm", 75))
        hrv = float(data.get("hrv", 0))

        # always append (GSR is important)
        recent_readings.append({"gsr": gsr, "bpm": bpm, "hrv": hrv, "time": datetime.now()})

        # Need a short buffer to smooth
        if len(recent_readings) < BUFFER_SIZE:
            return jsonify({"status":"buffering"}), 200

        avg_gsr = float(np.mean([r["gsr"] for r in recent_readings]))
        avg_bpm = float(np.mean([r["bpm"] for r in recent_readings]))
        avg_hrv = float(np.mean([r["hrv"] for r in recent_readings]))

        label, stress_index = predict_stress(avg_gsr, avg_bpm, avg_hrv)

        # log
        with open(LOG_FILE, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), avg_gsr, avg_bpm, avg_hrv, stress_index, label])

        # emit to socket clients
        socketio.emit("sensor_update", {
            "gsr": avg_gsr,
            "bpm": avg_bpm,
            "hrv": avg_hrv,
            "stress_index": stress_index,
            "stress_level": label,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        })
        return jsonify({"status":"success"}), 200
    except Exception as e:
        print("Error /data:", e)
        return jsonify({"error": str(e)}), 500

@app.route("/get_data", methods=["GET"])
def get_data():
    if len(recent_readings) == 0:
        return jsonify({"status":"waiting"}), 200
    avg_gsr = float(np.mean([r["gsr"] for r in recent_readings]))
    avg_bpm = float(np.mean([r["bpm"] for r in recent_readings]))
    avg_hrv = float(np.mean([r["hrv"] for r in recent_readings]))
    label, stress_index = predict_stress(avg_gsr, avg_bpm, avg_hrv)
    return jsonify({"gsr":avg_gsr,"bpm":avg_bpm,"hrv":avg_hrv,"stress_index":stress_index,"stress_level":label})

@app.route("/trend", methods=["GET"])
def trend():
    try:
        df = pd.read_csv(LOG_FILE)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        # aggregate each hour across logs, compute mean Stress_Index per hour
        df["hour"] = df["timestamp"].dt.hour
        hourly = df.groupby("hour")["Stress_Index"].mean().reset_index()
        return jsonify(hourly.to_dict(orient="records"))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/today_trend", methods=["GET"])
def today_trend():
    try:
        df = pd.read_csv(LOG_FILE)
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        today = datetime.now().date()
        df = df[df["timestamp"].dt.date == today]
        df["hour"] = df["timestamp"].dt.hour
        hourly = df.groupby("hour")["Stress_Index"].mean().reset_index()
        return jsonify(hourly.to_dict(orient="records"))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/download_logs", methods=["GET"])
def download_logs():
    try:
        return send_file(LOG_FILE, as_attachment=True)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Joke endpoint (backend fetch)
@app.route("/api/joke", methods=["GET"])
def api_joke():
    try:
        r = requests.get("https://v2.jokeapi.dev/joke/Any?safe-mode", timeout=6)
        j = r.json()
        if j.get("type") == "single":
            return jsonify({"joke": j.get("joke")})
        else:
            return jsonify({"joke": f'{j.get("setup")} — {j.get("delivery")}'})
    except Exception as e:
        return jsonify({"joke": "Take a short mindful breath — you got this."})

# AI-tip proxy (Ways to reduce stress chat)
@app.route("/api/ai-tip", methods=["POST"])
def api_ai_tip():
    try:
        body = request.get_json() or {}
        prompt = body.get("prompt", "Give a short practical tip to reduce stress in 1-2 sentences.")
        # Use OpenRouter if key provided, otherwise return canned tips
        OPEN_KEY = os.getenv("OPENROUTER_API_KEY")
        OPEN_MODEL = os.getenv("OPENROUTER_MODEL", "gpt-4o-mini")
        if OPEN_KEY:
            headers = {"Authorization": f"Bearer {OPEN_KEY}", "Content-Type": "application/json"}
            payload = {
               "model": OPEN_MODEL,
               "messages": [
                 {"role":"system", "content":"You are a friendly wellness assistant. Keep replies short and practical."},
                 {"role":"user", "content": prompt}
               ],
               "temperature":0.7,
               "max_tokens":200
            }
            r = requests.post("https://openrouter.ai/v1/chat/completions", json=payload, headers=headers, timeout=12)
            j = r.json()
            text = ""
            if "choices" in j and len(j["choices"])>0:
                text = j["choices"][0].get("message",{}).get("content","")
            if not text:
                text = j.get("error","No response")
            return jsonify({"text": text})
        else:
            # fallback tips
            tips = [
                "Try a 4-4-4 breathing cycle: inhale 4s, hold 4s, exhale 4s — repeat for 1 minute.",
                "Stand up and stretch your shoulders and neck for 60 seconds.",
                "Take a short walk for 2–3 minutes and focus on your breath.",
                "Progressive muscle relaxation: tense and release major muscle groups for 30 seconds each."
            ]
            return jsonify({"text": tips[hash(prompt) % len(tips)]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# SocketIO connect/disconnect
@socketio.on("connect")
def on_connect():
    print("Client connected")

@socketio.on("disconnect")
def on_disconnect():
    print("Client disconnected")

if __name__ == "__main__":
    # use eventlet for socketio if available; otherwise default
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)
