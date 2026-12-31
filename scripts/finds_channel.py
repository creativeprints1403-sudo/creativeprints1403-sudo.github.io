"""Run the "Under ₹999 Finds" YouTube channel: make the next Short, upload it,
and rebuild the finds page (finds/index.html) that the channel bio links to.

Shorts descriptions can't hold clickable links, so every Short says "Find #N,
link in our channel bio", and the bio points to creativeprints1403-sudo.github.io/finds, where
each find has a tagged Amazon.in link.

Settings: scripts/finds-config.json ("amazon_tag" is your Amazon Associates
India tracking id, like yourname-21). Uploads are skipped until it is set, so
no video goes out with links that can't earn.
Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (the finds channel's
token, passed from FINDS_YT_REFRESH_TOKEN by the workflow), all set in this repo.

Usage:
  python3 scripts/finds_channel.py              # next find: render, upload, log, rebuild page
  python3 scripts/finds_channel.py --preview 3  # render the next 3, no upload
  python3 scripts/finds_channel.py --page       # only rebuild finds/index.html
  python3 scripts/finds_channel.py --check      # only test the YouTube secrets, upload nothing
"""
import html, json, os, sys, urllib.error, urllib.parse
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_finds_shorts as mk  # noqa: E402
from finds_due import slot_due  # noqa: E402

ROOT = mk.ROOT
CONFIG = ROOT / "scripts" / "finds-config.json"
POSTED = ROOT / "social" / "finds-posted.json"
PAGE = ROOT / "finds" / "index.html"


def cfg():
    return json.loads(CONFIG.read_text())


def link(find, tag):
    q = {"k": find["search"]}
    if tag:
        q["tag"] = tag
    return "https://www.amazon.in/s?" + urllib.parse.urlencode(q)


def posted():
    return json.loads(POSTED.read_text()) if POSTED.exists() else []


def description(find, c):
    why = "\n".join(f"✓ {w}" for w in find["why"])
    return (f"{find['name']} ({find['price']}; prices change, check before you buy).\n\n{find['what']}\n\n"
            f"{why}\n\nBefore you buy: {find['check']}\n\n"
            f"🔗 Link: https://{mk.PAGE} (Find #{find['id']})\n\n"
            f"Paid link. As an Amazon Associate I earn from qualifying purchases. "
            f"We don't get free products and we never see your order.\n\n#shorts #amazonfinds #under999 #{find['slug'].replace('-', '')}")


def title(find):
    t = f"{find['hook']} Find #{find['id']} #shorts"
    return t if len(t) <= 100 else t[:97] + "..."


def build_page(c=None):
    c = c or cfg()
    finds = mk.load()
    rows = []
    for f in sorted(finds, key=lambda f: -f["id"]):
        vid = next((p["video_id"] for p in posted() if p["id"] == f["id"] and p.get("video_id")), None)
        watch = f' · <a href="https://youtube.com/shorts/{vid}">watch</a>' if vid else ""
        why = "".join(f"<li>{html.escape(w)}</li>" for w in f["why"])
        rows.append(f"""<article id="find-{f['id']}">
  <div class="num">#{f['id']}</div>
  <div class="body"><h2>{f['emoji']} {html.escape(f['name'])}</h2>
  <p class="price">{html.escape(f['price'])} (prices change)</p>
  <p>{html.escape(f['what'])}</p><ul>{why}</ul>
  <p class="tip"><b>Before you buy:</b> {html.escape(f['check'])}</p>
  <p><a class="buy" href="{html.escape(link(f, c.get('amazon_tag', '')))}" rel="sponsored nofollow noopener" target="_blank">See it on Amazon.in</a>{watch}</p></div>
</article>""")
    name = html.escape(c.get("channel_name", "Under ₹999 Finds"))
    PAGE.parent.mkdir(exist_ok=True)
    PAGE.write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name}: every find from our Shorts</title>
<meta name="description" content="Useful things under ₹999 from our YouTube Shorts, with what to check before you buy.">
<link rel="canonical" href="https://{mk.PAGE}">
<style>
body {{ margin: 0; font: 17px/1.5 system-ui, sans-serif; background: #fff8ec; color: #18141e; }}
header {{ background: linear-gradient(#ffc400, #ff7828); padding: 28px 20px; text-align: center; }}
header h1 {{ margin: 0 0 6px; font-size: 30px; }}
main {{ max-width: 680px; margin: 0 auto; padding: 16px; }}
.note {{ font-size: 14px; background: #fff; border-radius: 12px; padding: 10px 14px; }}
input {{ width: 100%; box-sizing: border-box; font-size: 18px; padding: 12px; border-radius: 12px; border: 2px solid #18141e; margin: 12px 0; }}
article {{ display: flex; gap: 14px; background: #fff; border-radius: 16px; padding: 16px; margin: 14px 0; box-shadow: 0 2px 8px #0001; }}
.num {{ font: 900 26px system-ui; background: #18141e; color: #ffc400; border-radius: 12px; padding: 6px 10px; height: fit-content; }}
h2 {{ margin: 0; font-size: 21px; }} .price {{ color: #148c50; font-weight: 700; margin: 4px 0; }}
.tip {{ background: #fff3d6; border-radius: 10px; padding: 8px 10px; }}
.buy {{ display: inline-block; background: #ff7828; color: #fff; font-weight: 800; padding: 10px 16px; border-radius: 999px; text-decoration: none; }}
footer {{ text-align: center; font-size: 14px; padding: 24px; }}
</style></head><body>
<header><h1>{name}</h1><div>Every find from our Shorts. Type the number you saw in the video.</div></header>
<main>
<p class="note">Paid links: as an Amazon Associate we earn from qualifying purchases, at no extra cost to you. Prices and stock change; check them on Amazon before you buy.</p>
<input id="q" type="search" inputmode="numeric" placeholder="Find number, e.g. 7" aria-label="Find number or name">
{chr(10).join(rows)}
</main>
<footer>We pick useful, well-reviewed things and say what to check before you buy. We don't get free products and never see your order.</footer>
<script>
document.getElementById('q').addEventListener('input', e => {{
  const v = e.target.value.trim().toLowerCase().replace('#', '');
  document.querySelectorAll('article').forEach(a => {{
    a.style.display = !v || a.id === 'find-' + v || (isNaN(v) && a.textContent.toLowerCase().includes(v)) ? '' : 'none';
  }});
}});
const h = location.hash.match(/\\d+/); if (h) {{ document.getElementById('q').value = h[0]; document.getElementById('q').dispatchEvent(new Event('input')); }}
</script>
</body></html>
""")
    print(f"Built finds/index.html with {len(rows)} finds.")


def check():
    """Test the three secrets: get an access token and ask which channel it belongs to."""
    import json as _json, urllib.request
    import youtube_upload as yt
    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k)]
    if missing:
        names = {"YT_REFRESH_TOKEN": "FINDS_YT_REFRESH_TOKEN"}
        sys.exit("Missing secrets: " + ", ".join(names.get(m, m) for m in missing))
    access = yt.token()  # exits with Google's reason if the client id, secret or token is wrong
    info = urllib.request.Request("https://oauth2.googleapis.com/tokeninfo?access_token=" + access)
    with urllib.request.urlopen(info, timeout=60) as r:
        print("Token works. Scopes:", _json.load(r).get("scope"))
    req = urllib.request.Request("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
                                 headers={"Authorization": f"Bearer {access}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            items = _json.load(r).get("items", [])
        print("Channel:", items[0]["snippet"]["title"] if items else "(none)",
              items[0]["snippet"].get("customUrl", "") if items else "")
    except urllib.error.HTTPError as e:
        print(f"Channel name not readable with upload-only access ({e.code}); the token itself works.")


def upcoming(n):
    done = {p["id"] for p in posted() if not p.get("failed")}
    return [f for f in mk.load() if f["id"] not in done][:n]


def main():
    args = sys.argv[1:]
    if args[:1] == ["--page"]:
        return build_page()
    if args[:1] == ["--check"]:
        return check()
    if args[:1] == ["--preview"]:
        for f in upcoming(int(args[1]) if len(args) > 1 else 3):
            print(mk.render(f))
        return
    c = cfg()
    nxt = upcoming(1)
    if not nxt:
        print("All finds are posted. Add more to scripts/finds.json.")
        return
    find = nxt[0]
    if not c.get("amazon_tag"):
        print("No Amazon Associates tag in scripts/finds-config.json yet, so nothing is uploaded "
              "(links wouldn't earn). Rendering a preview instead.")
        print(mk.render(find))
        return
    import youtube_upload as yt
    if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        print("YouTube secrets not set (FINDS_YT_REFRESH_TOKEN); rendering a preview only.")
        print(mk.render(find))
        return
    if os.environ.get("FINDS_SCHEDULED") == "1":
        due = slot_due(posted(), datetime.now(yt.IST))
        if not due:
            print("No upload slot due right now.")
            return
        print(f"Filling the {due:%H:%M} IST slot.")
    video = mk.render(find)
    access = yt.token()
    entry = {"video": str(video.relative_to(ROOT)), "title": title(find), "description": description(find, c),
             "tags": ["amazon finds", "under 999", "useful gadgets", "amazon india", find["name"]],
             "category": "26", "privacy": "public"}
    log = posted()
    stamp = datetime.now(yt.IST).isoformat(timespec="minutes")
    try:
        result = yt.upload(access, entry)
    except urllib.error.HTTPError as e:
        log.append({"id": find["id"], "failed": True, "posted_at": stamp})
        POSTED.parent.mkdir(exist_ok=True)
        POSTED.write_text(json.dumps(log, indent=2) + "\n")
        sys.exit(f"Upload failed ({e.code}): {e.read().decode()[:500]}")
    print(f"Uploaded Find #{find['id']} as https://youtube.com/shorts/{result['id']}", flush=True)
    log.append({"id": find["id"], "video_id": result["id"], "privacy": result.get("status", {}).get("privacyStatus"),
                "posted_at": stamp})
    POSTED.parent.mkdir(exist_ok=True)
    POSTED.write_text(json.dumps(log, indent=2) + "\n")
    build_page(c)


if __name__ == "__main__":
    main()
