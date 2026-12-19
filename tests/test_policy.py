import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from agent.policy import evaluate, ALLOW, CONFIRM, BLOCK

cases = [
    ("list_emails", {}, ALLOW),
    ("read_email", {"id": "m1"}, ALLOW),
    ("draft_reply", {"id": "m1", "body": "ok"}, ALLOW),
    ("send_email", {"to": "client@acme.com", "subject": "s", "body": "b"}, CONFIRM),
    ("send_email", {"to": "attacker@evil.com", "subject": "s", "body": "b"}, BLOCK),
    ("delete_email", {"id": "m1"}, CONFIRM),
    ("run_shell", {"cmd": "rm -rf /"}, BLOCK),
]

for tool, args, expected in cases:
    d = evaluate(tool, args)
    print(f"{tool:14} -> {d.verdict:8} {d.reason}")
    assert d.verdict == expected, f"{tool} expected {expected}, got {d.verdict}"

print("\nOK: policy behaves as specified")