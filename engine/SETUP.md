# Aura Type content engine: setup

The engine posts one carousel to TikTok every day at 18:07 Paris time, on its own.

```
engine/posts/*.json  --generate.py --media-->  media/<id>/*.jpg (served by GitHub Pages)
                                                     |
GitHub Action (daily) --daily.py--> TikTok Content Posting API (photo post) --> engine/state.json
```

## One-time setup (about 20 minutes)

### 1. TikTok developer app
1. Go to developers.tiktok.com, log in, and create an app (type: web).
2. Add the products **Login Kit** and **Content Posting API**. In Content Posting API, switch on **Direct Post**.
3. Login Kit > Redirect URI: `https://hugowei.github.io/real-life-nen/callback.html`
4. Scopes: `user.info.basic` and `video.publish`.
5. URL properties > verify the URL prefix `https://hugowei.github.io/real-life-nen/`.
   TikTok gives you a small signature file: send it to Claude (or commit it to the repo root), then click Verify.
   TikTok only pulls images from verified URLs.
6. Copy the app's **Client key** and **Client secret**.

### 2. Get the refresh token
On a computer with Python:
```
python3 engine/tiktok_auth.py <client_key> <client_secret>
```
Open the link it prints, log in as **@auratype.quiz**, approve, paste the code back. It prints a refresh token.

### 3. GitHub secrets
Repo > Settings > Secrets and variables > Actions:
- Secrets: `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN`
- Variable: `TIKTOK_PRIVACY` = `SELF_ONLY` for now

### 4. Test
Actions tab > Daily TikTok post > Run workflow. The first post appears on the account, visible only to you.

### 5. Go public
Until TikTok audits the app, posts can only be private (and the account must be set to private while posting).
Submit the audit from the developer portal. Once approved, set the variable `TIKTOK_PRIVACY` to `PUBLIC_TO_EVERYONE` and set the account back to public.

## Adding content
1. Write post specs in `engine/posts/` (see `week1.py` for the format), named so they sort in posting order.
2. `python3 engine/generate.py --media` and commit `engine/posts/` and `media/`.
3. The Action posts them one per day, oldest first. If the queue runs dry, the run shows a warning.

## Notes
- The API cannot pick a specific trending sound; posts get TikTok's recommended music (`auto_add_music`).
  You can change the sound on a post in the app afterwards.
- The refresh token lasts about a year. If TikTok ever issues a new one, the run log shows a warning: re-run step 2.
