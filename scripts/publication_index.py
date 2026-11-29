"""Read-only consolidated publication preflight; never deletes claims."""
import json
import pathlib
import re
import datetime
try:
    from .publish import fingerprint
except ImportError:
    from publish import fingerprint

def snapshot(root):
    root = pathlib.Path(root)
    receipts = {}
    for p in sorted((root / "state").glob("*.json")):
        d = json.loads(p.read_text())
        key = d.get("fingerprint")
        if not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{64}", key):
            raise ValueError("Unresolved legacy receipt: " + p.name)
        if d.get("status") not in ("claimed", "published"):
            raise ValueError("Unknown receipt status: " + p.name)
        if d["status"] == "published" and not d.get("post_id"):
            raise ValueError("Missing publication ID: " + p.name)
        if key in receipts and receipts[key] != d:
            raise ValueError("Conflicting receipts: " + key)
        receipts[key] = d
    queue = {}
    for p in sorted((root / "queue").glob("*.json")):
        d = json.loads(p.read_text())
        key = fingerprint(d["text"])
        queue[p.name] = {"date": d["date"], "fingerprint": key,
                         "status": receipts.get(key, {}).get("status", "pending")}
    return {"version": 1, "receipts": receipts, "queue": queue}

if __name__ == "__main__":
    print(json.dumps(snapshot(pathlib.Path(__file__).resolve().parents[1]), sort_keys=True))
