from flask import Flask, redirect, render_template, request, jsonify
import storage
import payment
import webhook
import machine
import leaderboard
import config
import threading
import time

app = Flask(__name__)
app.secret_key = config.SESSION_SECRET

storage.init_db()
unlock_ctrl = machine.UnlockController()


@app.route("/")
def index():
    return redirect("/leaderboard")


@app.route("/play")
def play():
    return render_template("pay.html")


@app.route("/play/start", methods=["POST"])
def play_start():
    data = request.get_json()
    nickname = data["nickname"]
    phone = data.get("phone")
    provider = data["provider"]
    player = storage.get_or_create_player(nickname, phone)
    payment_id = storage.create_payment(player["id"], provider)
    if provider == "wechat":
        order = payment.create_wechat_order(payment_id, nickname)
    else:
        order = payment.create_alipay_order(payment_id, nickname)
    return jsonify({
        "payment_id": order["payment_id"],
        "qr_base64": order["qr_base64"],
        "provider": order["provider"],
        "expires_at": order["expires_at"],
    })


@app.route("/play/status/<payment_id>")
def play_status(payment_id):
    unlocked = payment_id in webhook.PENDING_UNLOCKS
    return jsonify({"unlocked": unlocked})


@app.route("/play/unlock/<payment_id>", methods=["POST"])
def play_unlock(payment_id):
    if webhook.consume_unlock(payment_id):
        unlock_ctrl.unlock()
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 403


@app.route("/play/result", methods=["POST"])
def play_result():
    data = request.get_json()
    payment_id = data["payment_id"]
    force_kg = data["force_kg"]
    score = data["score"]
    category = data["category"]
    nickname = data["nickname"]
    player = storage.get_or_create_player(nickname)
    player_id = player["id"]
    storage.save_attempt(player_id, payment_id, force_kg, score, category)
    best = storage.get_player_best(player_id)
    is_personal_best = best is not None and best["score"] == score
    rank = leaderboard.get_rank(player_id)
    return jsonify({"ok": True, "rank": rank, "is_personal_best": is_personal_best})


@app.route("/mock/pay/<payment_id>", methods=["POST"])
def mock_pay(payment_id):
    if not config.MOCK_MODE:
        return jsonify({"ok": False}), 403
    webhook.mock_payment_success(payment_id)
    return jsonify({"ok": True})


@app.route("/leaderboard")
def leaderboard_page():
    return render_template("leaderboard.html")


@app.route("/api/leaderboard")
def api_leaderboard():
    return jsonify(leaderboard.get_top())


@app.route("/api/stats")
def api_stats():
    return jsonify(leaderboard.summary_stats())


@app.route("/admin")
def admin():
    return render_template("admin.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.FLASK_PORT, debug=False)
