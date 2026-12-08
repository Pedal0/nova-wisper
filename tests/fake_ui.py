"""Stand-in for nova-ui.exe in tests: announces ready, echoes every message, quits on quit or EOF."""
import json
import sys

sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
die_after = int(sys.argv[sys.argv.index("--die-after") + 1]) if "--die-after" in sys.argv else None

print("rune: some diagnostic that is not JSON", flush=True)
print(json.dumps({"e": "ready"}), flush=True)
for count, line in enumerate(sys.stdin, start=1):
    msg = json.loads(line)
    if msg.get("t") == "quit":
        break
    print(json.dumps({"e": "echo", "msg": msg}, ensure_ascii=False), flush=True)
    if die_after is not None and count >= die_after:
        sys.exit(3)
