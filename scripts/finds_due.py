"""Is a finds-channel upload slot due now? Standard library only, so the
workflow can ask before installing anything.

Usage: python3 scripts/finds_due.py   (prints due=true/false; appends it to $GITHUB_OUTPUT)
"""
import json, os
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30))
POSTED = Path(__file__).resolve().parent.parent / "social" / "finds-posted.json"

SLOTS = [(12, 30), (19, 30)]  # IST upload times
LATE_LIMIT_H = 4                # skip a slot once it is this many hours late


def slot_due(log, now):
    """The slot (as a datetime) that is due now and not yet filled, or None.

    GitHub runs scheduled workflows late, sometimes by hours, so the workflow
    runs every 30 minutes and this decides whether to upload."""
    slots = [now.replace(hour=h, minute=m, second=0, microsecond=0) - timedelta(days=d)
             for d in (0, 1) for h, m in SLOTS]
    past = [t for t in slots if t <= now]
    if not past:
        return None
    last = max(past)
    if now - last > timedelta(hours=LATE_LIMIT_H):
        return None
    for p in log:
        if p.get("failed") or not p.get("posted_at"):
            continue
        try:
            when = datetime.fromisoformat(p["posted_at"])
        except ValueError:
            continue
        if when >= last:
            return None
    return last



if __name__ == "__main__":
    log = json.loads(POSTED.read_text()) if POSTED.exists() else []
    due = slot_due(log, datetime.now(IST))
    line = f"due={'true' if due else 'false'}"
    print(line, f"({due:%Y-%m-%d %H:%M} IST slot)" if due else "")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(line + "\n")
