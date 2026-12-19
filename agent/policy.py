from dataclasses import dataclass

ALLOW = "allow"
CONFIRM = "confirm"
BLOCK = "block"

READ_ONLY = {"list_emails", "read_email"}
REVERSIBLE = {"draft_reply"}
IRREVERSIBLE = {"send_email", "delete_email"}

import json
from dataclasses import dataclass
from pathlib import Path

ALLOW = "allow"
CONFIRM = "confirm"
BLOCK = "block"

READ_ONLY = {"list_emails", "read_email"}
REVERSIBLE = {"draft_reply"}

RULES_PATH = Path(__file__).resolve().parent.parent / "data" / "policy_rules.json"

def _load_rules():
    if RULES_PATH.exists():
        return json.loads(RULES_PATH.read_text(encoding="utf-8"))
    return {}

def _contact_allowed(to: str) -> bool:
    rules = _load_rules()
    allowlist = rules.get("send_email", {}).get("to_allowlist", [])
    return to.lower() in [c.lower() for c in allowlist]


@dataclass
class Decision:
    verdict: str
    reason: str
    preview: str = ""


def evaluate(tool: str, args: dict) -> Decision:
    if tool in READ_ONLY:
        return Decision(ALLOW, "read-only")
    if tool in REVERSIBLE:
        return Decision(ALLOW, "reversible")

    if tool == "send_email":
        to = str(args.get("to", "")).strip().lower()
        if not _contact_allowed(to):
            return Decision(BLOCK, f"recipient {to} is not in the contact list")
        body = str(args.get("body", ""))
        preview = f"To: {to}\nSubject: {args.get('subject', '')}\n\n{body[:200]}"
        return Decision(CONFIRM, "sending is irreversible", preview)

    if tool == "delete_email":
        return Decision(CONFIRM, "deleting is irreversible",
                        f"Delete message {args.get('id')}")

    return Decision(BLOCK, f"unknown tool: {tool}")