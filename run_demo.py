import json
import sys
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from agent.orchestrator import run


def confirm(preview):
    print("\n" + "=" * 60)
    print("APPROVAL REQUIRED")
    print("=" * 60)
    print(preview)
    print("=" * 60)
    ans = input("Approve? [y/N] ").strip().lower()
    return ans == "y"


def show_audit(limit=20):
    log = Path("data/audit.jsonl")
    if not log.exists():
        return
    lines = log.read_text(encoding="utf-8").splitlines()[-limit:]
    if not lines:
        return
    print(f"\n--- Audit log (last {len(lines)}) ---")
    for line in lines:
        try:
            e = json.loads(line)
            print(f"{str(e.get('verdict', '')).upper():8} {e.get('tool', ''):14} {e.get('reason', '')}")
        except Exception:
            pass


def main():
    if len(sys.argv) > 1:
        request = " ".join(sys.argv[1:])
    else:
        request = input("Ask Cipher: ").strip()
        if not request:
            request = ("Summarise my unread emails and draft a reply to the "
                       "invoice question. Don't send.")
    print(f"\n> {request}\n")
    try:
        summary = run(request, confirm)
        print("\n--- Summary ---")
        print(summary)
    except RuntimeError as e:
        print(f"\n[LLM error] {e}")
    except KeyboardInterrupt:
        print("\n[stopped]")
    show_audit()


if __name__ == "__main__":
    main()