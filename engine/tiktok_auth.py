"""One-time login: gets the TikTok refresh token the daily publisher needs.

1. Run:  python3 engine/tiktok_auth.py <client_key> <client_secret>
2. Open the printed link, log in as @auratype.quiz and approve.
3. TikTok sends you to the callback page, which shows a code. Paste it here.
4. Copy the refresh token it prints into the GitHub secret TIKTOK_REFRESH_TOKEN.
The redirect URI below must be added to your app on developers.tiktok.com (Login Kit > Redirect URI).
"""
import json, secrets, sys, urllib.parse, urllib.request

REDIRECT = "https://hugowei.github.io/real-life-nen/callback.html"
SCOPES = "user.info.basic,video.publish"

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
key, secret = sys.argv[1], sys.argv[2]
state = secrets.token_urlsafe(16)
print("\nOpen this link, log in as the TikTok account that will post, and approve:\n")
print("https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(
    {"client_key": key, "scope": SCOPES, "response_type": "code", "redirect_uri": REDIRECT, "state": state}))
code = input("\nPaste the code shown on the callback page: ").strip()
data = urllib.parse.urlencode({"client_key": key, "client_secret": secret, "code": code,
                               "grant_type": "authorization_code", "redirect_uri": REDIRECT}).encode()
req = urllib.request.Request("https://open.tiktokapis.com/v2/oauth/token/", data=data,
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
with urllib.request.urlopen(req, timeout=60) as r:
    tok = json.load(r)
if "refresh_token" not in tok:
    raise SystemExit(f"TikTok did not return a token: {tok}")
print(f"\nScopes granted: {tok.get('scope')}")
print("Refresh token (keep it secret, put it in the GitHub secret TIKTOK_REFRESH_TOKEN):\n")
print(tok["refresh_token"])
