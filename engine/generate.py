"""Aura Type content engine: turns post specs (JSON) into ready-to-post TikTok carousels.

Usage:  python3 engine/generate.py [--media] [post_id ...]   (no ids = every post in engine/posts/)
Output: engine/out/<post_id>/01.png ... NN.png + caption.txt
        with --media, also media/<post_id>/01.jpg ... at the repo root, which GitHub Pages
        serves publicly so TikTok's API can pull the images (photo posts take JPEG/WebP).

A post spec is a JSON file with "id", "caption" and "slides". Each slide has a "kind":
  hook  {text, sub?}                  dark slide with the hook, shown first
  type  {type, text, label?}          one aura type: its colour, icon and name, plus your line
  pair  {a, b, text}                  two opposite types side by side
  cta   {text?, sub?}                 closing slide pointing to the quiz
Type names are the eight from the site: Abstract, Spatial, Pragmatic, Artistic,
Dexterity, Inner, Social, Verbal. Icons are read from index.html, so the site and the posts stay in sync.
"""
import asyncio, base64, html, json, pathlib, re, sys
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent
SITE = ROOT.parent / "index.html"
HANDLE = "@auratype.quiz"
LINK = "hugowei.github.io/real-life-nen"
W, H = 1080, 1920
COL = {"Abstract": "#3F5EFB", "Spatial": "#1F9DE6", "Pragmatic": "#0FA894", "Artistic": "#E8418D",
       "Dexterity": "#EE930A", "Inner": "#8466EE", "Social": "#E8413F", "Verbal": "#C99A00"}
DARK = "#16142B"


def load_icons():
    src = SITE.read_text(encoding="utf-8")
    icons = dict(re.findall(r"\{n:'(\w+)',c:'--\w+',d:'[^']*',nat:'[^']*',ic:'(.*?)'\}", src))
    missing = set(COL) - set(icons)
    if missing:
        raise SystemExit(f"Could not read icons for {missing} from index.html")
    return icons


ICONS = load_icons()
E = html.escape


def icon(t, size):
    return (f'<svg viewBox="0 0 46 46" width="{size}" height="{size}" style="color:#fff">'
            f'{ICONS[t]}</svg>')


def rainbow():
    return '<div class="rb">' + "".join(f'<span style="background:{c}"></span>' for c in COL.values()) + "</div>"


def body(slide, idx, total):
    k = slide["kind"]
    foot = f'<div class="foot"><span>{HANDLE}</span><span>{idx}/{total}</span></div>'
    if k == "hook":
        return DARK, (f'{rainbow()}<div class="mid"><h1 class="hook">{E(slide["text"])}</h1>'
                      + (f'<p class="sub">{E(slide["sub"])}</p>' if slide.get("sub") else "")
                      + '</div><p class="swipe">swipe →</p>' + foot)
    if k == "type":
        t = slide["type"]
        return COL[t], (f'<div class="top">{icon(t, 150)}<p class="label">{E(slide.get("label", "aura type"))}</p>'
                        f'<h2 class="tname">{E(t.upper())}</h2></div>'
                        f'<div class="mid"><p class="line">{E(slide["text"])}</p></div>' + foot)
    if k == "pair":
        a, b = slide["a"], slide["b"]
        half = lambda t: (f'<div class="half" style="background:{COL[t]}">{icon(t, 110)}'
                          f'<h2 class="pname">{E(t.upper())}</h2></div>')
        return DARK, (f'<div class="pair">{half(a)}<div class="vs">vs</div>{half(b)}</div>'
                      f'<div class="mid low"><p class="line">{E(slide["text"])}</p></div>' + foot)
    if k == "cta":
        return DARK, (f'{rainbow()}<div class="mid"><h1 class="hook">{E(slide.get("text", "Which one were you born with?"))}</h1>'
                      f'<p class="sub">{E(slide.get("sub", "32 taps. Free. Link in bio."))}</p>'
                      f'<p class="link">{LINK}</p></div>' + foot)
    raise ValueError(f"unknown slide kind {k!r}")


def font_uri(name):
    return "data:font/ttf;base64," + base64.b64encode((ROOT / "fonts" / name).read_bytes()).decode()


CSS = f"""
@font-face{{font-family:B;font-weight:100 900;src:url('{font_uri('BricolageGrotesque.ttf')}')}}
@font-face{{font-family:D;font-weight:100 900;src:url('{font_uri('DMSans.ttf')}')}}
*{{margin:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden}}
body{{color:#fff;font-family:D,sans-serif;position:relative;padding:150px 90px 170px;display:flex;flex-direction:column}}
.rb{{display:flex;gap:10px;height:16px}}.rb span{{flex:1;border-radius:8px}}
.mid{{flex:1;display:flex;flex-direction:column;justify-content:center}}
.mid.low{{justify-content:flex-start;padding-top:70px}}
.hook{{font-family:B;font-weight:800;font-size:104px;line-height:1.02;letter-spacing:-1px}}
.sub{{font-size:46px;line-height:1.3;margin-top:40px;opacity:.85}}
.swipe{{font-family:B;font-weight:700;font-size:48px;opacity:.7;text-align:right}}
.link{{font-size:44px;margin-top:60px;padding:22px 34px;border:3px solid #fff;border-radius:999px;align-self:flex-start}}
.top{{display:flex;flex-direction:column;align-items:flex-start}}
.label{{font-weight:700;font-size:40px;letter-spacing:4px;text-transform:uppercase;opacity:.8;margin-top:50px}}
.tname{{font-family:B;font-weight:800;font-size:150px;line-height:1;margin-top:10px;letter-spacing:-2px}}
.line{{font-family:B;font-weight:700;font-size:84px;line-height:1.12}}
.pair{{display:flex;flex-direction:column;gap:0;margin-top:20px}}
.half{{border-radius:36px;padding:44px;display:flex;align-items:center;gap:36px}}
.pname{{font-family:B;font-weight:800;font-size:96px;line-height:1}}
.vs{{font-family:B;font-weight:800;font-size:56px;text-align:center;padding:18px;opacity:.7}}
.foot{{position:absolute;left:90px;right:90px;bottom:80px;display:flex;justify-content:space-between;font-size:36px;font-weight:700;opacity:.75}}
"""


def page(slide, idx, total):
    bg, inner = body(slide, idx, total)
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}body{{background:{bg}}}</style></head><body>{inner}</body></html>'


async def render(posts, media=False):
    out_root = ROOT / "out"
    media_root = ROOT.parent / "media"
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": W, "height": H})
        for post in posts:
            d = out_root / post["id"]
            d.mkdir(parents=True, exist_ok=True)
            for old in d.glob("*.png"):
                old.unlink()
            n = len(post["slides"])
            for i, s in enumerate(post["slides"], 1):
                await pg.set_content(page(s, i, n), wait_until="load")
                await pg.evaluate("document.fonts.ready")
                # shrink any text that overflows its slide
                await pg.evaluate("""()=>{for(const el of document.querySelectorAll('.hook,.line,.tname')){
                  let fs=parseFloat(getComputedStyle(el).fontSize);
                  while(document.body.scrollHeight>document.body.clientHeight+1&&fs>40){fs-=4;el.style.fontSize=fs+'px'}}}""")
                await pg.screenshot(path=str(d / f"{i:02d}.png"))
            (d / "caption.txt").write_text(post["caption"] + "\n", encoding="utf-8")
            if media:
                from PIL import Image
                m = media_root / post["id"]
                m.mkdir(parents=True, exist_ok=True)
                for old in m.glob("*.jpg"):
                    old.unlink()
                for png in sorted(d.glob("*.png")):
                    Image.open(png).convert("RGB").save(m / (png.stem + ".jpg"), quality=90)
            print(f"{post['id']}: {n} slides")
        await b.close()


def main():
    files = sorted((ROOT / "posts").glob("*.json"))
    args = sys.argv[1:]
    media = "--media" in args
    want = {a for a in args if not a.startswith("--")}
    posts = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    posts = [p for p in posts if not want or p["id"] in want]
    if not posts:
        raise SystemExit("No posts found")
    for p in posts:
        for s in p["slides"]:
            for key in ("type", "a", "b"):
                if key in s and s[key] not in COL:
                    raise SystemExit(f"{p['id']}: unknown type {s[key]!r}")
    asyncio.run(render(posts, media))


if __name__ == "__main__":
    main()
