"""PostForge AI: explicit opt-in LinkedIn publisher."""
import datetime
import hashlib
import unicodedata
import json
import os
import pathlib
import re
import subprocess
import time
import urllib.request
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[1]

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def upload_url_ok(url):
    p = urllib.parse.urlsplit(url)
    return p.scheme == "https" and p.hostname in {"www.linkedin.com", "api.linkedin.com", "media.licdn.com"} and not p.username and not p.password and p.port in (None, 443)

def parse_scheduled(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:00\+00:00", value):
        raise ValueError("Expected UTC schedule at minute precision")
    return datetime.datetime.fromisoformat(value)

def due(item, now, timed_only=False):
    value = item.get("scheduled_at")
    if value is None:
        return not timed_only
    scheduled = parse_scheduled(value)
    return scheduled <= now <= scheduled + datetime.timedelta(hours=2) and scheduled.date() == now.date()

def validate(item, day):
    if item.get("date") != day:
        raise ValueError("Date mismatch")
    if "scheduled_at" in item and parse_scheduled(item["scheduled_at"]).date().isoformat() != day:
        raise ValueError("Scheduled UTC date mismatch")
    text = item.get("text")
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 3000:
        raise ValueError("Invalid text")
    v = item.get("visual")
    if v is not None:
        if not isinstance(v, dict) or not isinstance(v.get("title"), str) or not 1 <= len(v["title"]) <= 70:
            raise ValueError("Invalid visual title")
        points = v.get("points")
        if not isinstance(points, list) or not 2 <= len(points) <= 4 or any(not isinstance(p, str) or not 1 <= len(p) <= 80 for p in points):
            raise ValueError("Invalid visual points")
        if set(v)-{"title","points","layout","labels","design_system","palette"} or v.get("layout","editorial") not in ("editorial","impact"):
            raise ValueError("Invalid visual layout")
        if "labels" in v and (v.get("layout")!="impact" or not isinstance(v["labels"],list) or not 2<=len(v["labels"])<=6 or any(not isinstance(x,str) or not 1<=len(x.strip())<=80 or any(ord(c)<32 for c in x) for x in v["labels"])):
            raise ValueError("Invalid impact visual labels")
        validate_design(v)
    image = item.get("approved_image")
    if image is not None:
        if v is not None or item.get("link_preview") is not None:
            raise ValueError("Choose only one image format")
        try:
            from . import pro_images
        except ImportError:
            import pro_images
        pro_images.validate(image)
        if image["source"] not in text:
            raise ValueError("Image source URL must appear in caption")
    if "ai_image" in item:
        if v is not None or image is not None or item.get("link_preview") is not None:
            raise ValueError("Choose only one image format")
        try:
            from . import pro_images
        except ImportError:
            import pro_images
        pro_images.validate_generated(item["ai_image"])
        if "AI-generated conceptual illustration (not an official image)." not in text:
            raise ValueError("AI image disclosure required")
    link = item.get("link_preview")
    if link is not None:
        if v is not None or not isinstance(link, dict):
            raise ValueError("Link preview cannot be combined with generated visual")
        if (link.get("source") != "https://github.com/SalamCircle/postforge-ai" or
            link.get("poster_url") not in {"https://raw.githubusercontent.com/SalamCircle/postforge-ai/main/docs/assets/postforge-ai-followup.jpg", "local:v2-approved-assets"}):
            raise ValueError("Unapproved link preview source or poster")
        if (not isinstance(link.get("title"), str) or not 1 <= len(link["title"]) <= 100 or
            not isinstance(link.get("description"), str) or not 1 <= len(link["description"]) <= 250):
            raise ValueError("Invalid link preview metadata")
        if link["source"] not in text:
            raise ValueError("Repository URL must also appear in caption")
    return item

def request(url, token, payload=None, raw=None, method=None, raw_mime="image/png"):
    if not upload_url_ok(url):
        raise ValueError("Untrusted endpoint")
    headers = {"Authorization": "Bearer " + token, "Content-Type": raw_mime if raw is not None else "application/json", "X-Restli-Protocol-Version": "2.0.0"}
    if urllib.parse.urlsplit(url).path.startswith("/rest/"):
        headers["Linkedin-Version"] = os.environ.get("LINKEDIN_API_VERSION", "202609")
    data = raw if raw is not None else json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=30) as response:
            body = response.read()
            return response.status, response.headers, json.loads(body) if body and raw is None else {}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"API HTTP {exc.code}") from None
    except urllib.error.URLError:
        raise RuntimeError("Network failure; inspect before retrying") from None

def visual_theme(visual):
    """Choose a restrained topic-specific editorial treatment, no provider required."""
    content = " ".join([visual["title"], *visual["points"], *visual.get("labels", [])]).lower()
    for pattern, name, top, bottom, accent in (
        (r"\b(cyber\w*|security|defen[cs]e|defender|threat|mfa|phishing)\b", "SECURITY / FIELD NOTES", (7, 22, 41), (15, 40, 63), "#34D9F5"),
        (r"\b(cloud|aws|azure|infrastructure|devops)\b", "CLOUD / ENGINEERING", (9, 31, 39), (18, 58, 61), "#70E1C7"),
        (r"\b(ai|artificial intelligence|model|llm|machine learning)\b", "AI / TECHNOLOGY", (22, 17, 45), (41, 34, 76), "#B8B0FF"),
    ):
        if re.search(pattern, content):
            return name, top, bottom, accent
    return "PRACTICAL / INSIGHTS", (10, 29, 47), (21, 48, 73), "#83CEFF"



def impact_labels(visual):
    """Bounded labels; older two-to-four point graphics remain compatible."""
    return visual.get("labels", visual["points"])


GOLDEN_RATIO = (5 ** 0.5 + 1) / 2
GOLDEN_SPLIT = round(1200 / GOLDEN_RATIO)
PALETTE_KEYS = {"primary", "secondary", "accent", "text_light"}


def _rgb(value):
    return tuple(int(value[i:i+2], 16) for i in (1, 3, 5))


def _blend(a, b, weight):
    return tuple(round(x*(1-weight)+y*weight) for x,y in zip(a,b))


def _luminance(rgb):
    values = [c/255 for c in rgb]
    return sum(w*(v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4)
               for w,v in zip((0.2126,0.7152,0.0722), values))


def _contrast(a,b):
    x,y = sorted((_luminance(a), _luminance(b)))
    return (y+0.05)/(x+0.05)


def visual_palette(visual):
    category, _, _, _ = visual_theme(visual)
    defaults = {
        "SECURITY": ("#081728", "#E8BB65", "#70D9DC"),
        "CLOUD": ("#09272C", "#F6C77D", "#82E8BE"),
        "AI": ("#20152F", "#F3C77D", "#C8B8FF"),
        "PRACTICAL": ("#14283E", "#F4C77F", "#99D9FF"),
    }
    primary, secondary, accent = defaults[category.split()[0]]
    palette = visual.get("palette", {"primary":primary,"secondary":secondary,
                                     "accent":accent,"text_light":"#F8FAFC"})
    if not isinstance(palette,dict) or set(palette)!=PALETTE_KEYS or any(
        not isinstance(v,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",v) for v in palette.values()
    ):
        raise ValueError("Invalid visual palette: expected four #RRGGBB colours")
    bg, text = _rgb(palette["primary"]), _rgb(palette["text_light"])
    panel = _blend(bg,text,0.08)
    for name in ("text_light","secondary","accent"):
        if min(_contrast(_rgb(palette[name]), surface) for surface in (bg,panel)) < 4.5:
            raise ValueError("Insufficient visual colour contrast (minimum 4.5:1)")
    return palette


def validate_design(visual):
    if visual.get("design_system","golden_ratio") != "golden_ratio":
        raise ValueError("Invalid visual design system")
    visual_palette(visual)


def render_golden(visual):
    """Original, deterministic 1200px art: 61.8% hero, 38.2% takeaways."""
    import io
    import math
    from PIL import Image, ImageDraw, ImageFont

    validate_design(visual)
    palette=visual_palette(visual)
    category=visual_theme(visual)[0]
    bg, gold, accent, ink = (palette[k] for k in ("primary","secondary","accent","text_light"))
    base, foreground = _rgb(bg), _rgb(ink)
    panel=_blend(base,foreground,0.08)
    border=_blend(base,_rgb(accent),0.30)
    im=Image.new("RGB",(1200,1200),bg)
    d=ImageDraw.Draw(im)
    # Subtle tonal gradient stays inside the tested contrast range.
    for y in range(GOLDEN_SPLIT):
        d.line((0,y,1199,y),fill=_blend(base,foreground,0.035*y/GOLDEN_SPLIT))
    d.rectangle((0,GOLDEN_SPLIT,1199,1199),fill=panel)
    d.line((64,GOLDEN_SPLIT,1136,GOLDEN_SPLIT),fill=gold,width=3)

    def font(size,bold=False):
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",size)

    def wrap(text,face,width):
        result=[]; current=""
        for word in text.split():
            while d.textlength(word,font=face)>width:
                if current: result.append(current); current=""
                n=1
                while n<len(word) and d.textlength(word[:n+1],font=face)<=width: n+=1
                result.append(word[:n]); word=word[n:]
            candidate=(current+" "+word).strip()
            if current and d.textlength(candidate,font=face)>width:
                result.append(current); current=word
            else: current=candidate
        if current: result.append(current)
        return result

    def fit(text,width,height,max_size,min_size,bold=False):
        for size in range(max_size,min_size-1,-1):
            face=font(size,bold); lines=wrap(text,face,width); step=size+5
            if lines and len(lines)*step<=height:
                return face,lines,step
        raise ValueError("Golden Ratio visual text cannot fit")

    def block(text,x,y,width,height,max_size,min_size,fill,bold=False,center=False):
        face,lines,step=fit(text,width,height,max_size,min_size,bold)
        top=y+(height-len(lines)*step)//2
        for n,line in enumerate(lines):
            d.text((x+width/2 if center else x,top+n*step),line,font=face,fill=fill,anchor="mt" if center else "lt")

    d.rounded_rectangle((64,64,81,99),radius=5,fill=gold)
    d.text((98,64),category,font=font(25,True),fill=accent,anchor="lt")
    block(visual["title"],64,121,1072,238,76,25,ink,True)
    labels=visual.get("labels",[])
    # Place the hero on a golden-section intersection for a clean asymmetric layout.
    cx=600 if labels else GOLDEN_SPLIT
    cy=543
    radius=121 if labels else 150
    for extra in (22,44):
        d.ellipse((cx-radius-extra,cy-radius-extra,cx+radius+extra,cy+radius+extra),
                  outline=border,width=2)
    d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),fill=panel,outline=gold,width=4)
    # Original topic-specific geometry, no external assets or logos.
    if category.startswith("SECURITY"):
        shape=[(cx,cy-86),(cx+70,cy-55),(cx+58,cy+24),(cx,cy+84),
               (cx-58,cy+24),(cx-70,cy-55)]
        d.polygon(shape,fill=base)
        d.line(shape+[shape[0]],fill=accent,width=6,joint="curve")
        d.line([(cx-31,cy),(cx-9,cy+24),(cx+38,cy-32)],fill=gold,width=9,joint="curve")
    elif category.startswith("CLOUD"):
        for dx,dy,r in ((-45,6,39),(0,-24,51),(47,7,39)):
            d.ellipse((cx+dx-r,cy+dy-r,cx+dx+r,cy+dy+r),fill=accent)
        d.rounded_rectangle((cx-82,cy+4,cx+82,cy+47),radius=19,fill=accent)
        d.line((cx-54,cy+69,cx+54,cy+69),fill=gold,width=5)
    elif category.startswith("AI"):
        d.rounded_rectangle((cx-58,cy-58,cx+58,cy+58),radius=12,fill=base,outline=accent,width=5)
        for k in (-40,-14,14,40):
            for seg in ((cx+k,cy-80,cx+k,cy-58),(cx+k,cy+58,cx+k,cy+80),
                        (cx-80,cy+k,cx-58,cy+k),(cx+58,cy+k,cx+80,cy+k)):
                d.line(seg,fill=gold,width=5)
        d.text((cx,cy),"AI",font=font(47,True),fill=ink,anchor="mm")
    else:
        for k in range(6):
            theta=k*math.pi/3
            x,y=cx+round(75*math.cos(theta)),cy+round(75*math.sin(theta))
            d.line((cx,cy,x,y),fill=accent,width=4)
            d.ellipse((x-11,y-11,x+11,y+11),fill=gold)
        d.ellipse((cx-17,cy-17,cx+17,cy+17),fill=accent)
    if labels:
        rows=(len(labels)+1)//2
        for i,label in enumerate(labels):
            x=64 if i%2==0 else 810
            y=380+(i//2)*106+(3-rows)*53
            d.rounded_rectangle((x,y,x+326,y+96),radius=16,fill=panel,outline=border,width=2)
            block(label,x+14,y+7,298,82,30,12,ink,True,True)
    else:
        # Decorative golden rectangles reinforce the asymmetric focal composition.
        for j in range(3):
            x=72+j*72; y=650-j*48
            d.rounded_rectangle((x,y,x+56,y+28),radius=6,outline=border,width=3)

    points=visual["points"]
    d.text((64,GOLDEN_SPLIT+24),"KEY TAKEAWAYS",font=font(25,True),fill=accent,anchor="lt")
    count=len(points)
    # One/two rows within the secondary golden section; all supplied points survive.
    cols=1 if count==2 else 2
    rows=(count+cols-1)//cols
    gap=14
    x0,y0,w,h=64,GOLDEN_SPLIT+74,1072,1200-GOLDEN_SPLIT-130
    cw=(w-gap*(cols-1))//cols; ch=(h-gap*(rows-1))//rows
    for i,point in enumerate(points):
        point=re.sub(r"^\s*0?[1-4]\s*(?:[|:.)]|[-–—])\s+","",point,count=1) or point
        x=x0+(i%cols)*(cw+gap); y=y0+(i//cols)*(ch+gap)
        d.rounded_rectangle((x,y,x+cw,y+ch),radius=16,fill=base,outline=border,width=2)
        d.text((x+18,y+14),f"{i+1:02d}",font=font(27,True),fill=gold,anchor="lt")
        block(point,x+70,y+12,cw-88,ch-24,40 if cols==1 else 31,18,ink)
    d.text((64,1163),"CONCEPTUAL VISUAL",font=font(19,True),fill=accent,anchor="lt")
    out=io.BytesIO(); im.save(out,format="PNG",optimize=True)
    return out.getvalue()


def render_impact(visual):
    return render_golden(visual)


def render(visual):
    """Default Golden Ratio renderer; explicit original-image routes are untouched."""
    return render_golden(visual)


def render_v2_assets():
    """Rasterize the two repository-owned SVG assets without remote resources."""
    import io
    import cairosvg
    from PIL import Image
    canvas = Image.new("RGB", (1280, 1000), "#ffffff")
    for name, width, height, position in (
        ("logo-v2.svg", 200, 200, (540, 35)),
        ("edition-v2.svg", 1200, 656, (40, 280)),
    ):
        data = (ROOT / "docs" / "assets" / name).read_bytes()
        if len(data) > 100000 or any(x in data.lower() for x in (b"<!doctype", b"<!entity", b"href=", b"url(", b"<image", b"<foreignobject")):
            raise ValueError("Unsafe SVG asset")
        png = cairosvg.svg2png(bytestring=data, output_width=width, output_height=height)
        layer = Image.open(io.BytesIO(png)).convert("RGBA")
        canvas.paste(layer, position, layer)
    output = io.BytesIO()
    canvas.save(output, format="JPEG", quality=95)
    return output.getvalue()


def fetch_approved_poster(url):
    """Fetch only the exact uploaded public JPEG; no new artwork is generated."""
    if url == "local:v2-approved-assets":
        return render_v2_assets()
    allowed = "https://raw.githubusercontent.com/SalamCircle/postforge-ai/main/docs/assets/postforge-ai-followup.jpg"
    if url != allowed:
        raise ValueError("Poster URL is not approved")
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(urllib.request.Request(url), timeout=30) as response:
            blob = response.read(6_000_001)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Poster fetch HTTP {exc.code}") from None
    except urllib.error.URLError:
        raise RuntimeError("Poster fetch failed") from None
    if not blob.startswith(bytes([255, 216, 255])) or not 10_000 < len(blob) <= 6_000_000:
        raise ValueError("Invalid or oversized uploaded JPEG poster")
    if hashlib.sha256(blob).hexdigest() != "6ca6c5eb625f7f553ae90025fa884afd6f6de5d128ed3e505ab958fa607133f1":
        raise ValueError("Poster bytes do not match the approved uploaded artwork")
    return blob


def publish_clickable_article(item, author, token, receipt, digest, day, path):
    """Official article preview: clicking the preview opens the public GitHub source."""
    link = item["link_preview"]
    blob = fetch_approved_poster(link["poster_url"])
    _, _, registered = request(
        "https://api.linkedin.com/rest/images?action=initializeUpload",
        token, {"initializeUploadRequest": {"owner": author}})
    image_info = registered["value"]
    image_urn = image_info["image"]
    if not image_urn.startswith("urn:li:image:"):
        raise ValueError("Unexpected image URN")
    request(image_info["uploadUrl"], token, raw=blob, method="PUT", raw_mime="image/jpeg")
    article = {
        "author": author,
        "commentary": item["text"],
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": []
        },
        "content": {"article": {
            "source": link["source"],
            "thumbnail": image_urn,
            "title": link["title"],
            "description": link["description"]
        }},
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False
    }
    media = archive_visual(blob, "jpg")
    record(receipt, {"status": "claimed", "fingerprint": digest,
                     "date": day, "queue": path.name, "format": "linked_article", "published_media": media})
    status, headers, _ = request("https://api.linkedin.com/rest/posts", token, article)
    post_id = headers.get("X-RestLi-Id")
    if status != 201 or not post_id:
        raise RuntimeError("Article publication uncertain; inspect manually before retrying")
    record(receipt, {"status": "published", "post_id": post_id, "visual": True,
                     "fingerprint": digest, "date": day, "queue": path.name,
                     "format": "linked_article", "source": link["source"], "published_media": media})


def archive_visual(blob, extension):
    """Store the exact uploaded image once, private and content-addressed.
    Called only on live publication before the claim is committed. No API calls.
    """
    if extension not in ("png", "jpg") or not isinstance(blob, bytes) or not 8 <= len(blob) <= 6_000_000:
        raise ValueError("Invalid publication image")
    if (extension == "png" and not blob.startswith(bytes.fromhex("89504e470d0a1a0a"))) or (extension == "jpg" and not blob.startswith(bytes.fromhex("ffd8ff"))):
        raise ValueError("Invalid publication image signature")
    sha = hashlib.sha256(blob).hexdigest()
    folder = ROOT / "state" / "media"
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("Unsafe publication image directory")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (sha + "." + extension)
    if target.is_symlink() or (target.exists() and (not target.is_file() or target.read_bytes() != blob)):
        raise ValueError("Publication image integrity conflict")
    if not target.exists():
        with target.open("xb") as out:
            out.write(blob)
    return {"sha256": sha, "extension": extension}

def record(path, value):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")
    paths = [str(path)]
    media = value.get("published_media")
    if media:
        sha, ext = media["sha256"], media["extension"]
        if not re.fullmatch(r"[a-f0-9]{64}", sha) or ext not in ("png", "jpg"):
            raise ValueError("Invalid publication media reference")
        saved = ROOT / "state" / "media" / (sha + "." + ext)
        if saved.is_symlink() or not saved.is_file() or hashlib.sha256(saved.read_bytes()).hexdigest() != sha:
            raise ValueError("Missing or changed archived image")
        paths.append(str(saved))
    for args in (["add", "--", *paths], ["commit", "-m", "Record publication state"], ["push", "origin", "HEAD:main"]):
        subprocess.run(["git", *args], cwd=ROOT, check=True)

def fingerprint(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = " ".join(re.findall(r"\w+", normalized))
    return hashlib.sha256(normalized.encode()).hexdigest()

def duplicate(item, directory):
    digest = fingerprint(item["text"])
    for path in directory.glob("*.json"):
        previous = json.loads(path.read_text())
        if previous.get("fingerprint") == digest:
            return True
    return False

def queue_paths(day):
    return sorted(p for p in (ROOT / "queue").glob(day + "*.json")
                  if re.fullmatch(re.escape(day) + r"(?:-[A-Za-z0-9_-]{1,64})?\.json", p.name))

def wait_for_scheduled_queue(day, *, max_wait_seconds=7200, poll_seconds=15,
                             now_fn=None, sleep_fn=None):
    """Hold a queue-push run until its scheduled minute, within the existing due window."""
    now_fn = now_fn or (lambda: datetime.datetime.now(datetime.timezone.utc))
    sleep_fn = sleep_fn or time.sleep
    if max_wait_seconds <= 0 or poll_seconds <= 0:
        return

    started = now_fn()
    deadline = started + datetime.timedelta(seconds=max_wait_seconds)
    while True:
        now = now_fn()
        if now >= deadline:
            return

        future = []
        for path in queue_paths(day):
            if path.stat().st_size > 24000:
                raise ValueError("Queue too large")
            item = validate(json.loads(path.read_text()), day)
            value = item.get("scheduled_at")
            if value is None:
                continue

            scheduled = parse_scheduled(value)
            if scheduled.date().isoformat() != day or scheduled.date() != now.date():
                continue
            if scheduled <= now or scheduled > deadline:
                continue
            if now > scheduled + datetime.timedelta(hours=2):
                continue

            digest = fingerprint(item["text"])
            receipt = ROOT / "state" / (digest + ".json")
            if receipt.exists() or duplicate(item, ROOT / "state"):
                continue
            future.append(scheduled)

        if not future:
            return
        remaining = (min(future) - now).total_seconds()
        if remaining <= 0:
            return
        sleep_fn(min(remaining, poll_seconds, (deadline - now).total_seconds()))


def main():
    day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    if os.environ.get("WAIT_FOR_DUE") == "true":
        wait_for_scheduled_queue(day)
    for path in queue_paths(day):
        publish_one(path, day)


def publish_one(path, day, *, reviewed_now=False):
    if path.stat().st_size > 24000: raise ValueError("Queue too large")
    item = validate(json.loads(path.read_text()), day)
    if not reviewed_now and not due(item, datetime.datetime.now(datetime.timezone.utc), os.environ.get("TIMED_ONLY") == "true"):
        print("Not due or outside scheduled delivery window; no publication"); return
    if reviewed_now:
        day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    legacy = ROOT / "state" / (day + ".json")
    if legacy.exists() and not json.loads(legacy.read_text()).get("fingerprint"):
        raise RuntimeError("Legacy receipt lacks fingerprint; reconcile before publishing")
    receipt = ROOT / "state" / (fingerprint(item["text"]) + ".json")
    if receipt.exists(): print("Already claimed; inspect receipt"); return
    if duplicate(item, ROOT / "state"):
        print("Duplicate content blocked"); return
    digest = fingerprint(item["text"])
    visual = item.get("visual")
    png = render(visual) if visual else None
    if item.get("approved_image"):
        try:
            from . import pro_images
        except ImportError:
            import pro_images
        png = pro_images.load(ROOT,item["approved_image"])
    if item.get("ai_image"):
        try:
            from . import pro_images
        except ImportError:
            import pro_images
        png = pro_images.load_generated(ROOT,item["ai_image"])
    if item.get("link_preview", {}).get("poster_url") == "local:v2-approved-assets":
        render_v2_assets()
    if os.environ.get("LIVE_PUBLISH") != "true":
        print("Dry run: queue and visual validated; no network request"); return
    token = os.environ.get("LINKEDIN_ACCESS_TOKEN")
    if not token: raise ValueError("Missing secret")
    _, _, profile = request("https://api.linkedin.com/v2/userinfo", token)
    member = profile["sub"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", member): raise ValueError("Invalid member ID")
    author = "urn:li:person:" + member
    if item.get("link_preview"):
        publish_clickable_article(item, author, token, receipt, digest, day, path)
        return
    share = {"shareCommentary":{"text":item["text"]},"shareMediaCategory":"NONE"}
    if png:
        _, _, reg = request("https://api.linkedin.com/v2/assets?action=registerUpload", token, {"registerUploadRequest":{"recipes":["urn:li:digitalmediaRecipe:feedshare-image"],"owner":author,"serviceRelationships":[{"relationshipType":"OWNER","identifier":"urn:li:userGeneratedContent"}]}})
        value = reg["value"]
        url = value["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
        request(url, token, raw=png, method="PUT")
        share.update({"shareMediaCategory":"IMAGE","media":[{"status":"READY","media":value["asset"],"description":{"text":visual["title"] if visual else "AI-generated conceptual illustration" if item.get("ai_image") else "Reviewed source image"}}]})
    media = {"published_media": archive_visual(png, "png")} if png else {}
    record(receipt, {"status":"claimed","fingerprint":digest,"date":day,"queue":path.name,**media})
    status, headers, _ = request("https://api.linkedin.com/v2/ugcPosts", token, {"author":author,"lifecycleState":"PUBLISHED","specificContent":{"com.linkedin.ugc.ShareContent":share},"visibility":{"com.linkedin.ugc.MemberNetworkVisibility":"PUBLIC"}})
    if status != 201 or not headers.get("X-RestLi-Id"): raise RuntimeError("Publication uncertain; inspect manually")
    record(receipt, {"status":"published","post_id":headers["X-RestLi-Id"],"visual":bool(png),"fingerprint":digest,"date":day,"queue":path.name,**media})

if __name__ == "__main__":
    main()
