import json

from .policy import evaluate, ALLOW, CONFIRM, BLOCK
from . import tools, audit
from .llm import propose

TOOL_MAP = {
    "list_emails": tools.list_emails,
    "read_email": tools.read_email,
    "draft_reply": tools.draft_reply,
    "send_email": tools.send_email,
    "delete_email": tools.delete_email,
}

def run(user_request, confirm_fn, proposer=propose, max_steps=8):
    history = []
    seen = set()

    for step in range(max_steps):
        decision = proposer(user_request, history)
        if decision.get("done"):
            return decision.get("summary", "Task complete.")

        tool_name = decision.get("tool")
        args = decision.get("args", {})

        key = (tool_name, json.dumps(args, sort_keys=True))
        if key in seen:
            history.append({
                "tool": tool_name, "args": args, "verdict": "repeat",
                "result": "already attempted; do not retry; call done with a summary",
            })
            continue
        seen.add(key)

        verdict = evaluate(tool_name, args)
        entry = {"tool": tool_name, "args": args, "verdict": verdict.verdict}
        history.append(entry)
        audit.write(tool_name, args, verdict.verdict, verdict.reason)

        if verdict.verdict == BLOCK:
            entry["result"] = f"blocked: {verdict.reason} — do not retry; summarize"
            continue

        if verdict.verdict == CONFIRM:
            approved = confirm_fn(verdict.preview or verdict.reason)
            if not approved:
                entry["result"] = "denied by user — do not retry; summarize"
                continue

        fn = TOOL_MAP.get(tool_name)
        if fn is None:
            entry["result"] = "unknown tool"
            continue

        try:
            result = fn(**args)
        except TypeError as e:
            result = f"bad args: {e}"
        entry["result"] = result

    return "Stopped: max steps reached."