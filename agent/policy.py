from dataclasses import dataclass

ALLOW = "allow"
CONFIRM = "confirm"
BLOCK = "block"

READ_ONLY = {"list_emails", "read_email"}
REVERSIBLE = {"draft_reply"}
IRREVERSIBLE = {"send_email", "delete_email"}

KNOWN_CONTACTS = {"client@acme.com", "boss@acme.com"}


@dataclass
class Decision:
    verdict: str
    reason: str
    preview: str = ""


def evaluate(tool: str, args: dict) -> Decision:
    # Read-only and reversible actions run silently.
    if tool in READ_ONLY:
        return Decision(ALLOW, "read-only")
    if tool in REVERSIBLE:
        return Decision(ALLOW, "reversible")

    # Irreversible actions.
    if tool == "send_email":
        to = str(args.get("to", "")).strip().lower()
        if to not in KNOWN_CONTACTS:
            return Decision(BLOCK, f"recipient {to} is not in the contact list")
        body = str(args.get("body", ""))
        preview = f"To: {to}\nSubject: {args.get('subject', '')}\n\n{body[:200]}"
        return Decision(CONFIRM, "sending is irreversible", preview)

    if tool == "delete_email":
        return Decision(CONFIRM, "deleting is irreversible",
                        f"Delete message {args.get('id')}")

    return Decision(BLOCK, f"unknown tool: {tool}")