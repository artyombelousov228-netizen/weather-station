import os
import time

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="static")

# Ключ, который должен совпадать с API_KEY в прошивке ESP8266.
# На хостинге задайте переменную окружения API_KEY.
API_KEY = os.environ.get("API_KEY", "change-me")

# Допустимые пределы для каждого типа помещения (можно менять под себя)
THRESHOLDS = {
    "room":       {"name": "Комната",       "t_min": 18, "t_max": 25, "h_min": 30, "h_max": 60},
    "classroom":  {"name": "Учебный класс", "t_min": 18, "t_max": 24, "h_min": 40, "h_max": 60},
    "greenhouse": {"name": "Теплица",       "t_min": 18, "t_max": 30, "h_min": 50, "h_max": 80},
}

# Данные хранятся в памяти (при перезапуске сервера сбрасываются)
state = {
    "mode": "room",
    "temp": None,
    "hum": None,
    "pressure": None,
    "updated": None,  # unix-время последнего приёма данных
}
history = []  # последние измерения для графика
HISTORY_LIMIT = 200


def check_alerts():
    """Возвращает список текстовых предупреждений по текущим данным."""
    t, h = state["temp"], state["hum"]
    if t is None or h is None:
        return []
    th = THRESHOLDS[state["mode"]]
    alerts = []
    if t > th["t_max"]:
        alerts.append(f"Слишком жарко: {t:.1f} °C (макс. {th['t_max']})")
    if t < th["t_min"]:
        alerts.append(f"Слишком холодно: {t:.1f} °C (мин. {th['t_min']})")
    if h > th["h_max"]:
        alerts.append(f"Влажность высокая: {h:.0f} % (макс. {th['h_max']})")
    if h < th["h_min"]:
        alerts.append(f"Влажность низкая: {h:.0f} % (мин. {th['h_min']})")
    return alerts


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/data", methods=["POST"])
def receive_data():
    """Сюда ESP8266 отправляет JSON: {"key": "...", "temp": 22.5, "hum": 45.1, "pressure": 745.2}"""
    data = request.get_json(silent=True) or {}
    if data.get("key") != API_KEY:
        return jsonify({"error": "bad key"}), 403
    try:
        state["temp"] = float(data["temp"])
        state["hum"] = float(data["hum"])
        state["pressure"] = float(data["pressure"]) if "pressure" in data else None
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "bad data"}), 400
    state["updated"] = time.time()
    history.append({"t": state["updated"], "temp": state["temp"], "hum": state["hum"],
                    "pres": state["pressure"]})
    del history[:-HISTORY_LIMIT]
    # ESP в ответ получает режим (вдруг пригодится)
    return jsonify({"ok": True, "mode": state["mode"]})


@app.route("/api/latest")
def latest():
    """Эту ручку опрашивает веб-страница каждые пару секунд."""
    age = None if state["updated"] is None else round(time.time() - state["updated"])
    alerts = check_alerts()
    return jsonify({
        "mode": state["mode"],
        "mode_name": THRESHOLDS[state["mode"]]["name"],
        "thresholds": THRESHOLDS[state["mode"]],
        "temp": state["temp"],
        "hum": state["hum"],
        "pressure": state["pressure"],
        "age": age,
        "online": age is not None and age < 60,
        "alerts": alerts,
        "alarm": bool(alerts),
        "modes": {k: v["name"] for k, v in THRESHOLDS.items()},
    })


@app.route("/api/mode", methods=["POST"])
def set_mode():
    data = request.get_json(silent=True) or {}
    mode = data.get("mode")
    if mode not in THRESHOLDS:
        return jsonify({"error": "unknown mode"}), 400
    state["mode"] = mode
    return jsonify({"ok": True, "mode": mode})


@app.route("/api/history")
def get_history():
    return jsonify(history)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
