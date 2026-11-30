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
        if key is None and p.name == "postforge-launch-" + str(d.get("hash")) + ".json":
            key = d.get("hash")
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


def maintain(root, now=None):
    """Compact completed queue entries, retaining all receipts and media."""
    root = pathlib.Path(root)
    now = now or datetime.datetime.now(datetime.timezone.utc)
    folder = root / "history"
    folder.mkdir(exist_ok=True)
    marker = folder / "last-cleanup.json"
    index = snapshot(root)
    if marker.exists():
        last = datetime.datetime.fromisoformat(json.loads(marker.read_text())["at"])
        if now - last < datetime.timedelta(hours=48):
            return False
    for name, entry in index["queue"].items():
        if entry["status"] != "published":
            continue
        receipt = index["receipts"][entry["fingerprint"]]
        if receipt.get("queue") != name:
            continue
        if datetime.date.fromisoformat(entry["date"]) >= now.date():
            continue
        source = root / "queue" / name
        target = folder / "queue" / name
        target.parent.mkdir(exist_ok=True)
        if target.exists():
            if target.read_bytes() != source.read_bytes():
                raise ValueError("Archive conflict: " + name)
            source.unlink()
        else:
            source.rename(target)
    marker.write_text(json.dumps({"at": now.isoformat()}) + "\n")
    return True


def verified_snapshot(root):
    """Bind each input to its Git blob identity; consumers compare to main tree."""
    import hashlib
    root = pathlib.Path(root)
    paths = []
    for folder in ("state", "queue", "studio/drafts", "history/queue"):
        paths.extend((root / folder).glob("*.json"))
    def blob(p):
        data = p.read_bytes()
        return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data, usedforsecurity=False).hexdigest()
    before = {p.relative_to(root).as_posix(): blob(p) for p in sorted(paths)}
    result = snapshot(root)
    result["inputs"] = before
    result["topics"] = {}
    for p in paths:
        if p.parent == root / "state":
            continue
        d = json.loads(p.read_text())
        result["topics"][p.relative_to(root).as_posix()] = d.get("text", d.get("caption", ""))
    if any(blob(root / name) != sha for name, sha in before.items()):
        raise ValueError("Index inputs changed during scan")
    return result

def write_index(root):
    root = pathlib.Path(root)
    target = root / "history" / "publication-index.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(verified_snapshot(root), sort_keys=True, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    print(json.dumps(snapshot(pathlib.Path(__file__).resolve().parents[1]), sort_keys=True))
