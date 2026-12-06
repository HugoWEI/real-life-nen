"""Publishes the next queued carousel to TikTok through the Content Posting API (photo post, direct post).

Run by .github/workflows/daily-post.yml once a day. Posts go out in file-name order from
engine/posts/; engine/state.json records what has been published, so each post goes out once.

Environment (GitHub repo secrets and variables):
  TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET   from your app on developers.tiktok.com
  TIKTOK_REFRESH_TOKEN                      from engine/tiktok_auth.py (valid about a year)
  TIKTOK_PRIVACY      SELF_ONLY until TikTok has audited your app, then PUBLIC_TO_EVERYONE
  MEDIA_BASE          public URL prefix of the media/ folder (default: the GitHub Pages site)
Without the three TikTok values the script does a dry run: it prints what it would post and changes nothing.
"""
import json, os, pathlib, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent
STATE = ROOT / "state.json"
API = "https://open.tiktokapis.com/v2"
MEDIA_BASE = os.environ.get("MEDIA_BASE", "https://hugowei.github.io/real-life-nen/media").rstrip("/")
PRIVACY = os.environ.get("TIKTOK_PRIVACY", "SELF_ONLY")


def call(url, body=None, token=None, form=False):
    if form:
        data = urllib.parse.urlencode(body).encode()
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
    else:
        data = json.dumps(body or {}).encode()
        headers = {"Content-Type": "application/json; charset=UTF-8"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"TikTok API error {e.code} on {url}: {e.read().decode()[:800]}")


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"posted": []}


def next_post(state):
    done = {p["id"] for p in state["posted"]}
    for f in sorted((ROOT / "posts").glob("*.json")):
        post = json.loads(f.read_text(encoding="utf-8"))
        if post["id"] in done:
            continue
        imgs = sorted((REPO / "media" / post["id"]).glob("*.jpg"))
        if not imgs:
            print(f"Skipping {post['id']}: no rendered media yet (run generate.py --media)")
            continue
        return post, [f"{MEDIA_BASE}/{post['id']}/{i.name}" for i in imgs]
    return None, None


def url_live(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def access_token():
    r = call(f"{API}/oauth/token/", {
        "client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
        "grant_type": "refresh_token", "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"]}, form=True)
    if "access_token" not in r:
        raise SystemExit(f"Could not refresh the TikTok token: {r}")
    if r.get("refresh_token") and r["refresh_token"] != os.environ["TIKTOK_REFRESH_TOKEN"]:
        print("::warning::TikTok issued a new refresh token. Update the TIKTOK_REFRESH_TOKEN secret "
              "(run engine/tiktok_auth.py again) before the old one expires.")
    return r["access_token"]


def publish(post, urls):
    token = access_token()
    info = call(f"{API}/post/publish/creator_info/query/", token=token).get("data", {})
    options = info.get("privacy_level_options", [])
    if PRIVACY not in options:
        raise SystemExit(f"Privacy {PRIVACY} not allowed for this account now. Allowed: {options}")
    caption = post["caption"]
    title = caption.split(" #")[0][:90]
    body = {"post_info": {"title": title, "description": caption[:4000], "privacy_level": PRIVACY,
                          "disable_comment": False, "auto_add_music": True},
            "source_info": {"source": "PULL_FROM_URL", "photo_cover_index": 0, "photo_images": urls},
            "post_mode": "DIRECT_POST", "media_type": "PHOTO"}
    r = call(f"{API}/post/publish/content/init/", body, token=token)
    if r.get("error", {}).get("code") not in (None, "ok"):
        raise SystemExit(f"Publish refused: {r['error']}")
    pid = r["data"]["publish_id"]
    print(f"Publishing {post['id']} as {pid}")
    status = "PROCESSING"
    for _ in range(20):
        time.sleep(15)
        s = call(f"{API}/post/publish/status/fetch/", {"publish_id": pid}, token=token).get("data", {})
        status = s.get("status", status)
        print("status:", status, s.get("fail_reason", ""))
        if status in ("PUBLISH_COMPLETE", "FAILED"):
            break
    if status == "FAILED":
        raise SystemExit(f"TikTok rejected {post['id']}: {s.get('fail_reason')}")
    return pid, status


def main():
    state = load_state()
    post, urls = next_post(state)
    if not post:
        print("::warning::Queue is empty. Add posts to engine/posts/ and render them with generate.py --media.")
        return
    print(f"Next post: {post['id']} ({len(urls)} slides)\n{post['caption']}")
    missing = [u for u in urls if not url_live(u)]
    if missing:
        raise SystemExit(f"{len(missing)} slide URLs are not live yet (first: {missing[0]}). Has GitHub Pages deployed?")
    if not all(os.environ.get(k) for k in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")):
        print("Dry run: TikTok secrets are not set, so nothing was posted.")
        return
    pid, status = publish(post, urls)
    state["posted"].append({"id": post["id"], "publish_id": pid, "status": status, "privacy": PRIVACY,
                            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    STATE.write_text(json.dumps(state, indent=1) + "\n")
    print(f"Done: {post['id']} -> {status}")


if __name__ == "__main__":
    main()
