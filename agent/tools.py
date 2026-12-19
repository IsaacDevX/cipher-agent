import json
from pathlib import Path

INBOX_PATH = Path(__file__).resolve().parent.parent / "data" / "mock_inbox.json"

def _load():
    return json.loads(INBOX_PATH.read_text(encoding="utf-8"))

def _save(items):
    INBOX_PATH.write_text(json.dumps(items, indent=2), encoding="utf-8")

def list_emails(unread_only=True):
    items = _load()
    return [{"id": m["id"], "from": m["from"], "subject": m["subject"]}
            for m in items if (m["unread"] if unread_only else True)]

def read_email(id: str):
    for m in _load():
        if m["id"] == id:
            return m
    return {"error": f"no message {id}"}

def draft_reply(id: str, body: str):
    return {"status": "draft_saved", "reply_to": id, "body": body}

def send_email(to: str, subject: str, body: str):
    return {"status": "sent", "to": to, "subject": subject}

def delete_email(id: str):
    items = _load()
    kept = [m for m in items if m["id"] != id]
    _save(kept)
    return {"status": "deleted", "id": id}