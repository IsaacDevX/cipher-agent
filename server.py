import json
import os
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(dotenv_path=ROOT / ".env")

from flask import Flask, jsonify, request, send_from_directory

from agent.orchestrator import run
from agent.llm import propose

AUDIT = ROOT / "data" / "audit.jsonl"
FRONTEND = ROOT / "frontend"

app = Flask(__name__, static_folder=None)

STATE = {
    "status": "idle",
    "request": "",
    "summary": "",
    "error": "",
    "pending": None,
    "killed": False,
    "audit_start": 0,
}

APPROVAL = {"event": threading.Event(), "approved": False}


def audit_lines():
    if not AUDIT.exists():
        return []
    return AUDIT.read_text(encoding="utf-8").splitlines()


def audit_entries_since(n):
    out = []
    for line in audit_lines()[n:]:
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def make_proposer():
    def wrapped(user_request, history):
        if STATE["killed"]:
            return {"done": True, "summary": "Stopped by kill switch."}
        return propose(user_request, history)
    return wrapped


def confirm_fn(preview):
    if STATE["killed"]:
        return False
    STATE["pending"] = {"preview": preview}
    STATE["status"] = "waiting_approval"
    APPROVAL["event"].clear()
    APPROVAL["approved"] = False
    APPROVAL["event"].wait(timeout=300)
    STATE["pending"] = None
    if STATE["killed"]:
        return False
    return APPROVAL["approved"]


def worker(text):
    try:
        STATE["status"] = "running"
        summary = run(text, confirm_fn, proposer=make_proposer(), max_steps=8)
        if STATE["killed"]:
            STATE["status"] = "killed"
        else:
            STATE["status"] = "done"
        STATE["summary"] = summary or ""
    except Exception as e:
        STATE["status"] = "error"
        STATE["error"] = str(e)[:500]
    finally:
        STATE["pending"] = None


@app.get("/")
def index():
    return send_from_directory(FRONTEND, "index.html")

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/api/run")
def api_run():
    if STATE["status"] in ("running", "waiting_approval"):
        return jsonify({"error": "already running"}), 409
    data = request.get_json(force=True, silent=True) or {}
    text = (data.get("request") or "").strip()
    if not text:
        return jsonify({"error": "empty request"}), 400

    STATE.update({
        "status": "running",
        "request": text,
        "summary": "",
        "error": "",
        "pending": None,
        "killed": False,
        "audit_start": len(audit_lines()),
    })
    APPROVAL["event"].clear()
    APPROVAL["approved"] = False
    threading.Thread(target=worker, args=(text,), daemon=True).start()
    return jsonify({"ok": True})


@app.get("/api/state")
def api_state():
    return jsonify({
        "status": STATE["status"],
        "request": STATE["request"],
        "summary": STATE["summary"],
        "error": STATE["error"],
        "pending": STATE["pending"],
        "entries": audit_entries_since(STATE["audit_start"]),
    })


@app.post("/api/approve")
def api_approve():
    data = request.get_json(force=True, silent=True) or {}
    APPROVAL["approved"] = bool(data.get("approved"))
    APPROVAL["event"].set()
    return jsonify({"ok": True})


@app.post("/api/kill")
def api_kill():
    STATE["killed"] = True
    APPROVAL["approved"] = False
    APPROVAL["event"].set()
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, threaded=True, debug=False)