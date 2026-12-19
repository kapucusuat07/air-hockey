import random
import string
import time
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# Odaları bellekte tut (Küçük çaplı 2 kişilik oyun için en hızlı yöntem)
rooms = {}

def generate_code():
    chars = string.ascii_uppercase + "23456789"
    while True:
        code = "".join(random.choices(chars, k=4))
        if code not in rooms:
            return code

def cleanup_old_rooms():
    now = time.time()
    expired = [c for c, r in rooms.items() if now - r["updated"] > 1800] # 30 dk pasifse sil
    for c in expired:
        del rooms[c]

@app.route("/")
def index():
    return render_template("air_hockey.html")

@app.route("/api/create", methods=["POST"])
def create_room():
    cleanup_old_rooms()
    code = generate_code()
    rooms[code] = {
        "updated": time.time(),
        "p2_joined": False,
        "p1_x": 200, "p1_y": 590,
        "p2_x": 200, "p2_y": 90,
        "px": 200, "py": 340,
        "s1": 0, "s2": 0,
        "ev": None, "ex": 0, "ey": 0, "ec": "",
        "ev_id": 0,
        "over": False,
        "rematch": 0
    }
    return jsonify({"code": code})

@app.route("/api/join", methods=["POST"])
def join_room():
    data = request.get_json() or {}
    code = str(data.get("code", "")).strip().upper()
    if code not in rooms:
        return jsonify({"ok": False, "error": "Oda bulunamadı!"}), 404
    rooms[code]["p2_joined"] = True
    rooms[code]["updated"] = time.time()
    return jsonify({"ok": True, "code": code})

@app.route("/api/sync", methods=["POST"])
def sync():
    data = request.get_json() or {}
    code = str(data.get("code", "")).strip().upper()
    role = data.get("role") # "p1" (host) veya "p2" (guest)

    if code not in rooms:
        return jsonify({"ok": False, "error": "Oda kapandı"}), 404

    r = rooms[code]
    r["updated"] = time.time()

    if role == "p1":
        # Host fizik durumunu ve kendi tokmak konumunu yazar
        r["px"] = data.get("px", r["px"])
        r["py"] = data.get("py", r["py"])
        r["p1_x"] = data.get("x", r["p1_x"])
        r["p1_y"] = data.get("y", r["p1_y"])
        r["s1"] = data.get("s1", r["s1"])
        r["s2"] = data.get("s2", r["s2"])
        r["over"] = data.get("over", r["over"])
        if data.get("ev"):
            r["ev"] = data["ev"]
            r["ex"] = data.get("ex", 0)
            r["ey"] = data.get("ey", 0)
            r["ec"] = data.get("ec", "#00f3ff")
            r["ev_id"] += 1
        return jsonify({
            "ok": True,
            "p2_joined": r["p2_joined"],
            "opp_x": r["p2_x"],
            "opp_y": r["p2_y"],
            "rematch": r["rematch"]
        })

    elif role == "p2":
        # Guest kendi tokmak konumunu yazar, oyun durumunu okur
        r["p2_x"] = data.get("x", r["p2_x"])
        r["p2_y"] = data.get("y", r["p2_y"])
        return jsonify({
            "ok": True,
            "px": r["px"],
            "py": r["py"],
            "opp_x": r["p1_x"],
            "opp_y": r["p1_y"],
            "s1": r["s1"],
            "s2": r["s2"],
            "over": r["over"],
            "ev": r["ev"],
            "ex": r["ex"],
            "ey": r["ey"],
            "ec": r["ec"],
            "ev_id": r["ev_id"],
            "rematch": r["rematch"]
        })

    return jsonify({"ok": False}), 400

@app.route("/api/rematch", methods=["POST"])
def rematch():
    data = request.get_json() or {}
    code = str(data.get("code", "")).strip().upper()
    if code in rooms:
        rooms[code]["rematch"] += 1
        rooms[code]["s1"] = 0
        rooms[code]["s2"] = 0
        rooms[code]["over"] = False
        rooms[code]["px"] = 200
        rooms[code]["py"] = 340
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)