import json
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template, request
import agent

app = Flask(__name__)

BASE_DIR = Path(agent.__file__).resolve().parent
SESSIONS_FILE = BASE_DIR / "charliz_sessions.json"


def reset_chat() -> None:
    agent.config = agent.build_config()
    agent.chat = agent.client.chats.create(model=agent.active_model, config=agent.config)
    agent.write_log("RESET", "Web UI: Chat history cleared; memory reloaded.")


def _load_sessions() -> dict:
    if not SESSIONS_FILE.exists():
        return {"active_id": None, "sessions": []}
    try:
        data = json.loads(SESSIONS_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("sessions"), list):
            return data
    except Exception:
        pass
    return {"active_id": None, "sessions": []}


def _save_sessions(data: dict) -> None:
    SESSIONS_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _ensure_sessions() -> dict:
    data = _load_sessions()
    if not data["sessions"]:
        sid = str(uuid.uuid4())[:8]
        new_session = {"id": sid, "title": "Шинэ яриа", "messages": []}
        data = {"active_id": sid, "sessions": [new_session]}
        _save_sessions(data)
    elif not any(s.get("id") == data.get("active_id") for s in data["sessions"]):
        data["active_id"] = data["sessions"][0]["id"]
        _save_sessions(data)
    return data


def _append_message(session_id: str | None, role: str, text: str, source: str = "ai") -> dict:
    data = _ensure_sessions()
    target = None
    for s in data["sessions"]:
        if s["id"] == session_id:
            target = s
            break
    if target is None:
        target = next(s for s in data["sessions"] if s["id"] == data["active_id"])

    target["messages"].append({"role": role, "text": text, "source": source})
    if role == "user" and target.get("title") in ("", "Шинэ яриа"):
        clean = " ".join(text.strip().split())
        target["title"] = (clean[:32] + "…") if len(clean) > 32 else clean or "Шинэ яриа"

    data["active_id"] = target["id"]
    _save_sessions(data)
    return target


@app.route("/")
def index():
    return render_template("index.html", model_name=agent.active_model)


@app.route("/api/sessions", methods=["GET"])
def api_sessions():
    return jsonify(_ensure_sessions())


@app.route("/api/sessions", methods=["POST"])
def api_create_session():
    data = _load_sessions()
    sid = str(uuid.uuid4())[:8]
    new_session = {"id": sid, "title": "Шинэ яриа", "messages": []}
    data["sessions"].insert(0, new_session)
    data["active_id"] = sid
    _save_sessions(data)
    reset_chat()
    return jsonify(new_session)


@app.route("/api/sessions/<sid>", methods=["GET"])
def api_get_session(sid: str):
    data = _ensure_sessions()
    for s in data["sessions"]:
        if s["id"] == sid:
            data["active_id"] = sid
            _save_sessions(data)
            return jsonify(s)
    return jsonify({"error": "Яриа олдсонгүй."}), 404


@app.route("/api/sessions/<sid>", methods=["DELETE"])
def api_delete_session(sid: str):
    data = _load_sessions()
    data["sessions"] = [s for s in data["sessions"] if s["id"] != sid]
    if not data["sessions"]:
        new_id = str(uuid.uuid4())[:8]
        data["sessions"] = [{"id": new_id, "title": "Шинэ яриа", "messages": []}]
        data["active_id"] = new_id
    elif data["active_id"] == sid:
        data["active_id"] = data["sessions"][0]["id"]
    _save_sessions(data)
    return jsonify({"ok": True, "active_id": data["active_id"]})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    mode = data.get("mode", "chat")
    session_id = data.get("session_id")

    if not message:
        return jsonify({"error": "Хоосон зурвас байна."}), 400

    try:
        _append_message(session_id, "user", message, source="user")
        agent.write_log("USER", f"[WEB] {message[:240]}")

        local_reply = agent.handle_local_command(message)
        if local_reply:
            agent.write_log("ACTION", f"[WEB] {local_reply[:240]}")
            updated = _append_message(session_id, "assistant", local_reply, source="system")
            return jsonify({
                "reply": local_reply,
                "source": "system",
                "session_id": updated["id"],
                "title": updated["title"],
            })

        if mode == "search" or message.lower().startswith("search "):
            query = message[7:].strip() if message.lower().startswith("search ") else message
            result = agent.web_search(query, agent.active_model)
            updated = _append_message(session_id, "assistant", result, source="web")
            return jsonify({
                "reply": result,
                "source": "web",
                "session_id": updated["id"],
                "title": updated["title"],
            })

        response = agent.send_with_retry(message)
        reply = response.text or ""
        agent.write_log("ASSISTANT", f"[WEB] {reply[:240]}")
        updated = _append_message(session_id, "assistant", reply, source="ai")
        return jsonify({
            "reply": reply,
            "source": "ai",
            "session_id": updated["id"],
            "title": updated["title"],
        })
    except Exception as e:
        agent.write_log("ERROR", f"[WEB] {str(e)[:240]}")
        return jsonify({"error": f"Алдаа гарлаа: {e}"}), 500


@app.route("/api/memory", methods=["GET"])
def api_memory():
    return jsonify({"memory": agent.load_memory()})


@app.route("/api/logs", methods=["GET"])
def api_logs():
    return jsonify({"logs": agent.read_logs(40)})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    reset_chat()
    return jsonify({"ok": True, "message": "Ярианы түүх цэвэрлэгдлээ."})


if __name__ == "__main__":
    agent.write_log("START", f"Charliz Web UI started with model={agent.active_model}")
    print("=== Charliz Web UI аслаа: http://127.0.0.1:5000 ===")
    app.run(host="127.0.0.1", port=5000, debug=False)