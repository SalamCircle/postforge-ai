"""Build only the public static client, with a content-derived revision."""
import hashlib
import json
from pathlib import Path
import re
import sys

FILES = ("api.mjs", "app.mjs", "icon-192.svg", "icon-512.svg", "index.html",
         "logo-pro.svg", "logo-shared.svg", "logo.svg", "manifest.webmanifest",
         "privacy.html", "responsible-ai.html", "style.css", "sw.js",
         "terms.html", "trust.html", "vault.mjs")

def build(source, target):
    source, target = Path(source), Path(target)
    if source.is_symlink() or target.exists():
        raise ValueError("Use a real public frontend directory and a new output directory")
    if {p.name for p in source.iterdir()} != set(FILES):
        raise ValueError("Unexpected frontend files; review the public allowlist")
    contents = {}
    for name in FILES:
        path = source / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Unexpected non-regular frontend file")
        contents[name] = path.read_bytes()
    digest = hashlib.sha256()
    for name in sorted(contents):
        digest.update(name.encode() + b"\0" + contents[name] + b"\0")
    revision = "r-" + digest.hexdigest()[:24]
    manifest = json.loads(contents["manifest.webmanifest"])
    release = manifest["postforge_release"]
    if (not isinstance(release.get("announcement"), str) or
            len(release["announcement"]) > 500 or manifest["id"] != "./" or
            manifest["start_url"] != "./" or manifest["scope"] != "./"):
        raise ValueError("Invalid release metadata or changed PWA identity")
    release["id"] = revision
    contents["manifest.webmanifest"] = (json.dumps(manifest, indent=2) + "\n").encode()
    html = contents["index.html"].decode()
    html, n = re.subn(r'(<meta name="postforge-build" content=")[^"]+(")', lambda m: m[1]+revision+m[2], html)
    if n != 1:
        raise ValueError("Missing build identifier")
    for asset in ("style.css", "app.mjs"):
        pattern = r'\./' + re.escape(asset) + r'(?:\?v=[^"]+)?(?=")'
        html, n = re.subn(pattern, "./"+asset+"?v="+revision, html)
        if n != 1:
            raise ValueError("Missing versioned entry asset")
    contents["index.html"] = html.encode()
    app = contents["app.mjs"].decode()
    for asset in ("api.mjs", "vault.mjs"):
        pattern = r'from "\./' + re.escape(asset) + r'(?:\?v=[^"]+)?(?=")'
        app, n = re.subn(pattern, 'from "./'+asset+'?v='+revision, app)
        if n != 1:
            raise ValueError("Missing versioned module import")
    contents["app.mjs"] = app.encode()
    mobile = target / "mobile"
    mobile.mkdir(parents=True)
    for name, value in contents.items():
        (mobile / name).write_bytes(value)
    (target / ".nojekyll").write_text("")
    (target / "index.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>PostForge AI</title><meta http-equiv="refresh" content="0;url=./mobile/"><a href="./mobile/">Open PostForge AI</a></html>\n')
    return revision

if __name__ == "__main__":
    print(build(Path("docs/mobile"), Path(sys.argv[1])))
