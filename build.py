#!/usr/bin/env python3
"""
Builds the EGG website into ./dist as plain static files.

  python3 build.py            clean URLs for hosting (egg.ie/stream/)
  python3 build.py --local    links end in index.html so pages open straight from disk

Content lives in content/site.json. Styles and scripts live in src/ and are
inlined into every page, so each page is a single self-contained file.

To add a new section (for example egg.ie/careers):
  1. write a function that returns the page body HTML (see page_stream below)
  2. add it to PAGES at the bottom:  "careers": ("Careers", page_careers)
  3. optionally add {"label": "Careers", "path": "careers"} to "nav" in site.json
"""
import json, os, shutil, sys
from html import escape as e
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(ROOT, "content", "site.json"), encoding="utf-8"))
CSS = open(os.path.join(ROOT, "src", "site.css"), encoding="utf-8").read()
JS = open(os.path.join(ROOT, "src", "site.js"), encoding="utf-8").read()
LOCAL = "--local" in sys.argv
NAMED = "--plain" not in sys.argv   # each page file is named after its page: home.html, stream/stream.html
INLINE_FONTS = "--inline-fonts" in sys.argv
# --base=/egg-website/  where the site lives on its host ("/" on egg.ie, "/<repo>/" on GitHub Pages)
BASE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--base=")), "/")
BASE = "/" + BASE.strip("/") + "/" if BASE.strip("/") else "/"
# --display  a preview copy (GitHub Pages): hidden from search engines, old addresses handled by redirect pages
DISPLAY = "--display" in sys.argv
FONT_DIR = os.path.join(ROOT, "src", "fonts")
L = C["legal"]
WARN = []
LATIN = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
LATIN_EXT = "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"


def font_css(cx):
    import base64
    out = []
    for w in (300, 400, 500):
        for sub, rng in (("latin", LATIN), ("latin-ext", LATIN_EXT)):
            fn = f"inter-{sub}-{w}-normal.woff2"
            if INLINE_FONTS:
                data = base64.b64encode(open(os.path.join(FONT_DIR, fn), "rb").read()).decode()
                src = f"data:font/woff2;base64,{data}"
            else:
                src = "../" * cx.depth + "assets/fonts/" + fn
            out.append(f"@font-face{{font-family:'Inter';font-style:normal;font-weight:{w};font-display:swap;src:url({src}) format('woff2');unicode-range:{rng}}}")
    return "".join(out)


OUT = os.path.join(ROOT, "dist")
CDN = "https://images.squarespace-cdn.com/content/v1/6841cb58327ce72449e576a3/"

S = C["site"]
PROJ = {p["slug"]: p for p in C["projects"]}
TEAM = {t["slug"]: t for t in C["team"]}
REELS = {r["id"]: r for r in C["reels"]}


def img(path, w=1000):
    if not path:
        return ""
    if is_local(path):
        return full(path)
    if path.startswith("http"):
        return path
    return f"{CDN}{path}?format={w}w"


WIDTHS = (300, 500, 750, 1000, 1500, 2500)


def is_local(path):
    """Images stored in the project (src/img/...) are written in site.json as "img/<file>"."""
    return bool(path) and path.startswith("img/")


def full(path):
    if not path:
        return ""
    if is_local(path):
        return "{{ROOT}}assets/" + path      # resolved per page in page()
    if path.startswith("http"):
        return path.split("?")[0]
    return CDN + path


def pic(path, sizes, alt="", lazy=True, cls="", maxw=1500, extra=""):
    """<img> with a srcset so phones download a small file and big screens a sharp one.
    Squarespace's image host resizes on the fly with ?format=NNNw."""
    u = full(path)
    if is_local(path):
        attrs = f' class="{cls}"' if cls else ""
        load = ' loading="lazy"' if lazy else ' fetchpriority="high"'
        return f'<img src="{u}" alt="{e(alt)}"{attrs}{load} decoding="async"{extra}>'
    ws = [w for w in WIDTHS if w <= maxw]
    srcset = ", ".join(f"{u}?format={w}w {w}w" for w in ws)
    attrs = f' class="{cls}"' if cls else ""
    load = ' loading="lazy"' if lazy else ' fetchpriority="high"'
    return (f'<img src="{u}?format=750w" srcset="{srcset}" sizes="{sizes}" alt="{e(alt)}"'
            f'{attrs}{load} decoding="async"{extra}>')


SZ_CARD = "(max-width: 600px) 80vw, (max-width: 1100px) 45vw, 340px"
SZ_HALF = "(max-width: 860px) 94vw, 50vw"
SZ_PERSON = "(max-width: 600px) 46vw, 240px"


class Ctx:
    """Knows how deep the current page is, so links and assets resolve relatively."""
    def __init__(self, path):
        self.path = path
        self.depth = 0 if path == "" else path.count("/") + 1

    def link(self, target=""):
        up = "../" * self.depth
        if NAMED:
            return up + page_file(target)
        idx = "index.html" if LOCAL else ""
        if target == "":
            return (up + idx) or "./"
        return f"{up}{target}/{idx}"


def page_file(path):
    """Where a page's file lives: '' -> home.html, 'stream' -> stream/stream.html."""
    if not NAMED:
        return os.path.join(path, "index.html") if path else "index.html"
    if path == "":
        return "home.html"
    return f"{path}/{path.split('/')[-1]}.html"


PLAY = '<span class="play-ico" aria-hidden="true"></span>'


def fmt_date(s):
    d = date.fromisoformat(s)
    return f"{d.day} {d.strftime('%B %Y')}"


# ---------- shared pieces ----------

def flat_nav():
    out = []
    for n in C["nav"]:
        out.extend(n["children"] if "children" in n else [n])
    return out


def header(cx, current):
    cur = ' aria-current="page"'
    parts = []
    for i, n in enumerate(C["nav"]):
        if "children" in n:
            here = any(current == c["path"] for c in n["children"])
            links = "".join(
                f'<a href="{cx.link(c["path"])}"{cur if current == c["path"] else ""}><span class="t">{e(c["label"])}</span><span class="d">{e(c.get("desc", ""))}</span></a>'
                for c in n["children"])
            parts.append(
                f'<div class="dd{" is-current" if here else ""}"><button class="dd-btn" type="button" aria-expanded="false" aria-controls="dd-{i}">'
                f'{e(n["label"])}<span class="chev" aria-hidden="true"></span></button>'
                f'<div class="dd-panel" id="dd-{i}"><div class="dd-inner">{links}</div></div></div>')
        else:
            parts.append(f'<a class="top" href="{cx.link(n["path"])}"{cur if current == n["path"] else ""}>{e(n["label"])}</a>')
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap">
  <a class="brand" href="{cx.link()}" aria-label="{e(S["name"])}, home">
    <img class="logo" src="{S["logo"]}?format=500w" srcset="{S["logo"]}?format=300w 300w, {S["logo"]}?format=500w 500w, {S["logo"]}?format=750w 750w" sizes="200px" alt="{e(S["name"])}" fetchpriority="high">
    <span class="logo-text" hidden><span class="name">EGG</span><span class="sub">Post Production &amp; VFX</span></span>
  </a>
  <button class="menu-btn" aria-expanded="false" aria-controls="nav">Menu</button>
  <nav class="nav" id="nav" aria-label="Main">{"".join(parts)}</nav>
</div><span class="progress" aria-hidden="true"></span></header>'''


def footer(cx):
    ct = C["contact"]
    locs = "".join(f'<h2>{e(l["name"])}</h2><address>{"<br>".join(e(x) for x in l["lines"])}</address>' for l in ct["locations"])
    soc = "".join(f'<li><a href="{e(s["url"])}" rel="noopener">{e(s["label"])}</a></li>' for s in ct["social"])
    nav = "".join(f'<li><a href="{cx.link(n["path"])}">{e(n["label"])}</a></li>' for n in flat_nav())
    return f'''<footer class="site-footer"><div class="wrap">
  <div class="foot-grid">
    <div><p class="foot-cta">Tell us about your project.</p>
      <p><a class="big-link" href="mailto:{ct["email"]}">{ct["email"]}</a></p>
      <p><a href="tel:{ct["phone_href"]}">{e(ct["phone"])}</a></p></div>
    <div>{locs}</div>
    <div><h2>Explore</h2><ul>{nav}</ul></div>
    <div><h2>Follow</h2><ul>{soc}</ul>
      <h2 style="margin-top:24px">Commitments</h2>
      <ul><li><a href="https://www.safetocreate.ie/" rel="noopener">We support Safe to Create</a></li>
      <li><a href="https://www.safetocreate.ie/" rel="noopener">Signatory of the Dignity at Work Code of Behaviour</a></li></ul></div>
  </div>
  <div class="foot-legal">
    <a href="{cx.link("privacy")}">Privacy Policy</a><a href="{cx.link("cookies")}">Cookie Policy</a><a href="{cx.link("terms")}">Terms of Use</a><a href="{cx.link("accessibility")}">Accessibility</a><a href="{cx.link("legal")}">Company information</a><button class="link-btn" type="button" data-cookie-settings>Cookie settings</button>
  </div>
  <div class="foot-base">
    <span>© {date.today().year} {e(L["entities"][0]["name"])}. Registered in Ireland, company number {e(L["entities"][0]["number"])}. Registered office: {e(L["entities"][0]["office"])}.</span>
    <span>Trailers and key art © their respective owners.</span>
  </div>
</div></footer>
{consent_ui(cx)}
<dialog class="player" id="player" aria-label="Video player">
  <div class="frame"></div>
  <div class="bar"><strong></strong><a href="#" target="_blank" rel="noopener">Open in a new tab</a><button class="close" type="button">Close</button></div>
</dialog>'''


def consent_ui(cx):
    return f'''<section class="cookie-banner" id="cookie-banner" aria-label="Cookie choices" hidden>
  <div class="cb-text">
    <h2>Cookies</h2>
    <p>We don't use tracking or advertising cookies. Our trailers, showreels and maps come from YouTube, EGG Stream and Google Maps, which can set cookies when they load. Can we load them? You can change this at any time. <a href="{cx.link("cookies")}">Cookie Policy</a></p>
  </div>
  <div class="cb-actions">
    <button class="btn btn-sm" type="button" data-consent="all">Accept all</button>
    <button class="btn btn-sm" type="button" data-consent="none">Reject all</button>
    <button class="btn btn-sm" type="button" data-cookie-settings>Settings</button>
  </div>
</section>
<dialog class="cookie-dialog" id="cookie-dialog" aria-labelledby="cd-title">
  <form method="dialog">
    <h2 id="cd-title">Cookie settings</h2>
    <p class="muted">Choose what this website may load. Your choice is saved in your browser for six months.</p>
    <div class="cd-row">
      <div><h3>Strictly necessary</h3><p>Remembers your cookie choice. Always on, because the site needs it to respect what you pick.</p></div>
      <span class="cd-always">Always on</span>
    </div>
    <div class="cd-row">
      <div><h3><label for="cd-media">Embedded media</label></h3><p>Lets trailers (YouTube), showreels (EGG Stream) and maps (Google Maps) load on this site. These providers may set their own cookies and receive your IP address.</p></div>
      <input class="switch" type="checkbox" id="cd-media" name="media">
    </div>
    <div class="cd-actions">
      <button class="btn btn-sm" type="button" data-consent="save">Save choices</button>
      <button class="btn btn-sm" type="button" data-consent="all">Accept all</button>
      <button class="btn btn-sm" type="button" data-consent="none">Reject all</button>
    </div>
    <p class="small muted" style="margin-top:16px">More in our <a href="{cx.link("cookies")}">Cookie Policy</a> and <a href="{cx.link("privacy")}">Privacy Policy</a>.</p>
  </form>
</dialog>'''


def page(cx, title, body, current="", desc=None, dark=False, og=None, noindex=False):
    if og and is_local(og):
        og = S["url"] + "/assets/" + og
    html = _page(cx, title, body, current, desc, dark, og, noindex or DISPLAY)
    html = html.replace('content="{{ROOT}}', 'content="' + S["url"] + "/")   # og:image must be a full address
    return html.replace("{{ROOT}}", "../" * cx.depth)


def _page(cx, title, body, current="", desc=None, dark=False, og=None, noindex=False):
    full = S["name"] if not title else f"{title} | {S['name']}"
    canon = S["url"] + "/" + (cx.path + "/" if cx.path else "")
    return f'''<!DOCTYPE html>
<html lang="en-IE" data-consent-days="{L["consent_days"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="format-detection" content="telephone=no">{'<meta name="robots" content="noindex, nofollow">' if noindex else ''}
<meta name="apple-mobile-web-app-title" content="EGG">
<link rel="apple-touch-icon" href="{"../" * cx.depth}assets/apple-touch-icon.png">
<title>{e(full)}</title>
<meta name="description" content="{e(desc or S["description"])}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{e(desc or S["description"])}"><meta property="og:image" content="{e(og or S["og_image"])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#000000">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%23000'/%3E%3Ctext x='16' y='22' font-family='Helvetica,Arial' font-size='15' font-weight='600' fill='%23fff' text-anchor='middle' letter-spacing='1'%3EEGG%3C/text%3E%3C/svg%3E">
<style>{font_css(cx)}{CSS}</style>
</head>
<body>
{header(cx, current)}
<main id="main">
{body}
</main>
{footer(cx)}
<script>{JS}</script>
</body>
</html>'''


def logo_svg(slug):
    """Inline an openly licensed logo from src/logos (Simple Icons, CC0) so it can be recoloured."""
    import re
    path = os.path.join(ROOT, "src", "logos", slug + ".svg")
    if not os.path.isfile(path):
        return ""
    svg = open(path, encoding="utf-8").read()
    svg = re.sub(r"<title>.*?</title>", "", svg)
    return svg.replace("<svg ", '<svg aria-hidden="true" focusable="false" fill="currentColor" ', 1)


def marquee_toggle(label):
    return f'<button class="marquee-toggle" type="button" aria-pressed="false" aria-label="Pause {e(label)}"><span class="ico" aria-hidden="true"></span></button>'


def clients_strip():
    items = ""
    for c in C["clients"]:
        logo = logo_svg(c["logo"]) if c.get("logo") else ""
        style = f' style="--brand:{c["hover"]}"' if c.get("hover") else ""
        items += f'<span class="client{" has-logo" if logo else ""}"{style}>{logo}<span class="cname">{e(c["name"])}</span></span>'
    return f'''<section class="marquee clients" aria-label="Clients and partners">
  <div class="track"><div class="grp">{items}</div><div class="grp" aria-hidden="true">{items}</div></div>
  {marquee_toggle("client logos")}
</section>'''


def testimonials():
    t = C.get("testimonials", [])
    if not t:
        return ""
    def card(x, i):
        return (f'<figure class="quote" style="--i:{i}"><span class="qmark" aria-hidden="true">“</span>'
                f'<blockquote>{e(x["quote"])}</blockquote>'
                f'<figcaption><strong>{e(x["name"])}</strong><span>{e(x["role"])}</span></figcaption></figure>')
    half = (len(t) + 1) // 2
    rows = ""
    for r, part in enumerate((t[:half], t[half:])):
        cards = "".join(card(x, i) for i, x in enumerate(part))
        rows += f'<div class="qrow{" rev" if r else ""}"><div class="track"><div class="grp">{cards}</div><div class="grp" aria-hidden="true">{cards}</div></div></div>'
    return f'''<section class="section testimonials rule-top" aria-labelledby="t-head">
  <div class="wrap"><div class="section-head"><h2 id="t-head">{e(C.get("testimonials_heading", "What our collaborators say"))}</h2>{marquee_toggle("testimonials")}</div></div>
  <div class="qrows">{rows}</div>
</section>'''


def project_card(p, show_about=False, img_w=1000):
    kinds = [p["type"].lower()] + (["animation"] if p.get("animation") else [])
    yr = f'<span class="year">{e(p["year"])}</span>' if p["year"] else ""
    about = f'<p class="about">{e(p["about"])}</p>' if show_about else ""
    return f'''<article class="card" data-kind="{" ".join(kinds)}">
  <button class="thumb" type="button" data-video="yt:{p["yt"]}" data-title="{e(p["title"])}: trailer" aria-label="Play trailer: {e(p["title"])}">
    {pic(p["img"], SZ_CARD)}<span class="pip">{PLAY}</span></button>
  <div class="meta"><h3>{e(p["title"])}</h3>{yr}</div>
  <p class="co">{e(p["company"])}</p>{about}
</article>'''


def reel_card(r):
    return f'''<button class="reel" type="button" data-video="{r["host"]}:{r["video"]}" data-title="{e(r["title"])}">
  {pic(r["poster"], SZ_HALF)}
  <span class="cap"><span class="pip">{PLAY}</span><span><strong>{e(r["title"])}</strong><span class="s">{e(r["about"])}</span></span></span>
</button>'''


def person(t, show_bio=True):
    bio = f'<p class="bio">{e(t["bio"])}</p>' if show_bio and t.get("bio") else ""
    mail = f'<a class="mail" href="mailto:{t["email"]}">{t["email"]}</a>' if t.get("email") else ""
    return f'''<div class="person" id="{t["slug"]}">
  <div class="ph">{pic(t["img"], SZ_PERSON, alt=t["name"], maxw=1000)}</div>
  <h3>{e(t["name"])}</h3><p class="role">{e(t["role"])}</p>{bio}{mail}
</div>'''


def post_card(cx, p):
    pic_html = f'<div class="img">{pic(p["img"] or S["hero_image"], SZ_CARD)}</div>'
    return f'''<a class="post" href="{cx.link("latest/" + p["slug"])}">{pic_html}
  <div><time datetime="{p["date"]}">{fmt_date(p["date"])}</time><h3>{e(p["title"])}</h3></div></a>'''


# ---------- pages ----------

def page_home(cx):
    studio = REELS["studio"]
    strip = "".join(project_card(PROJ[s]) for s in ["bad-sisters", "good-omens", "the-woman-king", "the-apprentice", "how-to-divorce-during-the-war", "irish-blood", "the-gone", "father-mother-sister-brother"])
    svc = ""
    for key in ["picture", "sound", "vfx"]:
        s = C["services"][key]
        lis = "".join(f"<li>{e(x)}</li>" for x in s["list"][:4])
        svc += f'<div><h3>{e(s["title"])}</h3><p class="muted">{e(s["headline"])}.</p><ul>{lis}</ul><a href="{cx.link(key)}">{e(s["title"])} services</a></div>'
    founders = "".join(f'''<div class="founder"><div class="ph">{pic(TEAM[k]["img"], SZ_HALF, alt=TEAM[k]["name"])}</div>
      <div><h3>{e(TEAM[k]["name"])}</h3><p class="role">{e(TEAM[k]["role"])}</p><p>{e(TEAM[k]["bio"])}</p></div></div>''' for k in ["gareth", "gary"])
    posts = "".join(post_card(cx, p) for p in C["posts"][:3])
    return f'''
<section class="hero">
  {pic(S["hero_image"], "100vw", lazy=False, cls="parallax", maxw=2500)}
  <span class="scroll-cue" aria-hidden="true"></span>
  <div class="wrap">
    <h1><span class="ln">The Story</span> <span class="ln">of EGG</span></h1>
    <p class="tag">Created by storytellers for storytellers.</p>
    <div class="actions">
      <button class="btn btn-solid" type="button" data-video="egg:{studio["video"]}" data-title="{e(studio["title"])}">{PLAY} View our studio reel</button>
      <a class="btn" href="{cx.link("ourwork")}">Our Work</a>
    </div>
  </div>
</section>

<section class="section"><div class="wrap">
  <div class="story">
    <h2>Post production and VFX for film and television, in Dublin since 2004</h2>
    <div>
      <p class="lede">EGG was founded by Dublin editors who felt post production had started to put technical efficiency ahead of creative collaboration. What began as a boutique is now a full-service post and VFX facility.</p>
      <p>We still work the way a boutique does: close to the director and producer, telling stories rather than running an assembly line. Our clients include {e(S["clients"])}.</p>
    </div>
  </div>
  <div class="facts">
    <div><strong>2004</strong><span>Founded in Dublin</span></div>
    <div><strong><span data-count="70">70</span><span class="plus">+</span></strong><span>Artists across picture, sound and VFX</span></div>
    <div><strong>BAFTA &amp; IFTA</strong><span>Winning and nominated work</span></div>
  </div>
</div></section>

{clients_strip()}

<section class="section-tight panel"><div class="wrap">
  <div class="section-head"><div><h2>Recent work</h2><p class="muted">Select a title to watch the trailer.</p></div><a class="btn btn-sm" href="{cx.link("stream")}">All trailers on Stream</a></div>
  <div class="strip">{strip}</div>
</div></section>

<section class="section"><div class="wrap">
  <div class="section-head"><h2>Picture, sound and VFX under one roof</h2></div>
  <div class="trio">{svc}</div>
</div></section>

<section class="section rule-top"><div class="wrap">
  <div class="section-head"><div><h2>Showreels</h2><p class="muted">The latest from our cutting rooms, grading suite and mix stages.</p></div><a class="btn btn-sm" href="{cx.link("stream")}">Open Stream</a></div>
  <div class="reels">{"".join(reel_card(r) for r in C["reels"])}</div>
</div></section>

<section class="section rule-top"><div class="wrap">
  <div class="section-head"><div><h2>Founded by two editors</h2><p class="muted">Gareth and Gary started EGG in 2004 to put creative collaboration back at the centre of post production.</p></div><a class="btn btn-sm" href="{cx.link("team")}">Meet the team</a></div>
  <div class="founders">{founders}</div>
</div></section>

{testimonials()}

<section class="section-tight tax-band"><div class="wrap">
  <div><h2>Up to 40% back on Irish spend</h2><p class="lede" style="margin-top:16px">Ireland's Section 481 credit is paid as a direct tax credit, usually within months of delivery. For post and VFX-only projects, EGG can act as the applicant.</p></div>
  <div class="actions"><a class="btn" href="{cx.link("tax-incentives")}">How the tax credit works</a></div>
</div></section>


<section class="section"><div class="wrap">
  <div class="section-head"><h2>Latest</h2><a class="btn btn-sm" href="{cx.link("latest")}">All news</a></div>
  <div class="posts">{posts}</div>
</div></section>'''


def page_stream(cx):
    cards = "".join(project_card(p, show_about=True, img_w=750) for p in C["projects"])
    n = len(C["projects"])
    return f'''
<section class="page-hero"><div class="wrap">
  <p class="kicker">Stream</p>
  <h1>Watch our work</h1>
  <p class="lede">Showreels and trailers from the films and series we've finished, all in one place.</p>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap">
  <h2 class="vh">Showreels</h2>
  <div class="reels">{"".join(reel_card(r) for r in C["reels"])}</div>
  <div class="filters" role="group" aria-label="Filter trailers">
    <button class="chip" data-filter="all" aria-pressed="true">All</button>
    <button class="chip" data-filter="series" aria-pressed="false">Series</button>
    <button class="chip" data-filter="film" aria-pressed="false">Film</button>
    <button class="chip" data-filter="animation" aria-pressed="false">Animation</button>
    <span class="count" aria-live="polite">{n} titles</span>
  </div>
  <h2 class="vh">Trailers</h2>
  <div class="work-grid">{cards}</div>
  <p class="note" style="margin-top:56px">Trailers and key art are the property of their respective owners and are shown to illustrate EGG's work. Trailers play from YouTube. See our <a href="{cx.link("cookies")}">Cookie Policy</a>.</p>
</div></section>'''


def page_work(cx):
    cards = "".join(project_card(p, show_about=True) for p in C["projects"])
    return f'''
<section class="page-hero"><div class="wrap">
  <h1>Our Work</h1>
  <p class="lede">Drama, features, documentary and animation for broadcasters, streamers and independent producers. Select any title to play its trailer.</p>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap"><div class="work-grid">{cards}</div>
  <p class="note" style="margin-top:56px">Trailers and key art are the property of their respective owners and are shown to illustrate EGG's work. Trailers play from YouTube. See our <a href="{cx.link("cookies")}">Cookie Policy</a>.</p></div></section>'''


def service_page(key):
    def render(cx):
        s = C["services"][key]
        lis = "".join(f"<li>{e(x)}</li>" for x in s["list"])
        leads = "".join(person(TEAM[k], show_bio=False) for k in s["leads"])
        reel = ""
        if s["reel"]:
            reel = f'<section class="section-tight rule-top"><div class="wrap"><div class="section-head"><h2>Watch the reel</h2></div><div class="reels">{reel_card(REELS[s["reel"]])}</div></div></section>'
        stills = ""
        if s["stills"]:
            stills = '<div class="stills">' + "".join(pic(x, SZ_HALF) for x in s["stills"]) + "</div>"
        work = "".join(project_card(PROJ[w]) for w in s["work"])
        return f'''
<section class="page-hero"><div class="wrap">
  <p class="kicker">{e(s["title"])}</p>
  <h1>{e(s["headline"])}</h1>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap svc">
  <div><p class="lede">{e(s["intro"])}</p>{stills}</div>
  <div class="list"><h2>{e(s["title"])} services</h2><ul>{lis}</ul></div>
</div></section>
{reel}
<section class="section"><div class="wrap">
  <div class="section-head"><h2>Who you'll work with</h2></div>
  <div class="leads people">{leads}</div>
</div></section>
<section class="section-tight panel"><div class="wrap">
  <div class="section-head"><h2>Selected work</h2><a class="btn btn-sm" href="{cx.link("stream")}">More on Stream</a></div>
  <div class="work-grid">{work}</div>
</div></section>'''
    return render


def page_team(cx):
    founders = "".join(f'''<div class="founder" id="{k}"><div class="ph">{pic(TEAM[k]["img"], SZ_HALF, alt=TEAM[k]["name"])}</div>
      <div><h3>{e(TEAM[k]["name"])}</h3><p class="role">{e(TEAM[k]["role"])}</p><p>{e(TEAM[k]["bio"])}</p></div></div>''' for k in ["gareth", "gary"])
    depts = []
    groups = [("Leadership and production", ["Leadership", "Production"]), ("Picture", ["Picture"]), ("Sound", ["Sound"]), ("VFX", ["VFX"])]
    for d, keys in groups:
        ppl = [t for t in C["team"] if t["dept"] in keys and not t.get("founder")]
        if ppl:
            depts.append(f'<div class="dept"><h2>{d}</h2><div class="people">{"".join(person(t) for t in ppl)}</div></div>')
    return f'''
<section class="page-hero"><div class="wrap">
  <h1>Meet the team</h1>
  <p class="lede">Editors, colourists, mixers, compositors and producers across two Dublin studios.</p>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap">
  <div class="founders">{founders}</div>
  {"".join(depts)}
</div></section>'''


def page_tax(cx):
    t = C["tax"]
    rows = "".join(f'''<tr><td><span class="rate">{e(r["rate"])}<small>{e(r["name"])}</small></span></td>
      <td data-h="Who it's for">{e(r["for"])}</td><td data-h="Key conditions">{e(r["terms"])}</td><td data-h="Status">{e(r["status"])}</td></tr>''' for r in t["routes"])
    why = "".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in t["why"])
    links = "".join(f'<li><a href="{e(u)}" rel="noopener">{e(l)}</a></li>' for l, u in t["links"])
    contacts = "".join(f'''<div class="contact-card">{pic(TEAM[k]["img"], "72px", maxw=300)}
      <div><strong>{e(TEAM[k]["name"])}</strong><span class="small muted">{e(TEAM[k]["role"])}</span><br><a href="mailto:{TEAM[k]["email"]}">{TEAM[k]["email"]}</a></div></div>''' for k in ["rory", "drew"])
    return f'''
<section class="page-hero"><div class="wrap">
  <p class="kicker">Section 481, updated for 2026</p>
  <h1>Ireland's film and TV tax incentives: up to 40%</h1>
  <p class="lede">Section 481 is one of the most competitive production incentives in Europe, with higher rates for VFX-heavy projects, lower-budget features and unscripted television. Here is how each route works and where EGG fits in.</p>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap">
  <h2 style="margin-bottom:24px">Four routes to 20–40% back on Irish spend</h2>
  <table class="routes"><thead><tr><th>Rate</th><th>Who it's for</th><th>Key conditions</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table>
</div></section>
<section class="section"><div class="wrap">
  <div class="section-head"><h2>Designed for simplicity and speed</h2></div>
  <div class="why">{why}</div>
</div></section>
<section class="section-tight panel"><div class="wrap svc">
  <div><h2>Your partner for post, VFX and tax credit access</h2>
    <p class="lede" style="margin-top:20px">EGG offers offline, grading, sound, online, deliverables and over 70 VFX seats in Dublin. On post-only and VFX-only projects we can act as the Section 481 applicant, so international productions can access the credit without setting up in Ireland.</p>
    <h3 style="margin:32px 0 16px">Co-production enquiries</h3><div class="contacts">{contacts}</div></div>
  <div class="list"><h2>Useful links</h2><ul>{links}</ul></div>
</div></section>
<section class="section-tight"><div class="wrap"><p class="note">This page is general information only and is not tax, legal or financial advice. Rates, caps and conditions can change. Please confirm the details with an Irish tax adviser and with Screen Ireland and Revenue before relying on them. See our <a href="{cx.link("terms")}">Terms of Use</a>.</p></div></section>'''


def page_latest(cx):
    return f'''
<section class="page-hero"><div class="wrap"><h1>Latest</h1><p class="lede">Festival news, awards and guides for producers.</p></div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap"><div class="posts">{"".join(post_card(cx, p) for p in C["posts"])}</div></div></section>'''


def post_page(p):
    def render(cx):
        hero = pic(p["img"], "(max-width: 800px) 94vw, 760px", cls="hero-img", lazy=False) if p["img"] else ""
        body = "".join(f"<p>{e(x)}</p>" for x in p["body"])
        return f'''
<article class="section-tight"><div class="wrap"><div class="article">
  <p><a href="{cx.link("latest")}">Latest</a></p>
  <time class="muted" datetime="{p["date"]}">{fmt_date(p["date"])}</time>
  <h1 style="font-size:clamp(2rem,4.4vw,3.2rem);margin-top:10px">{e(p["title"])}</h1>
  {hero}<div style="margin-top:28px">{body}</div>
</div></div></article>'''
    return render


def page_contact(cx):
    ct = C["contact"]
    locs = ""
    for l in ct["locations"]:
        q = l["map"].replace(" ", "+")
        locs += f'''<div class="loc"><h2>{e(l["name"])}</h2><address>{"<br>".join(e(x) for x in l["lines"])}</address>
          <div class="map-wrap" data-map-src="https://www.google.com/maps?q={e(q)}&amp;output=embed" data-map-title="Map: {e(l["name"])}">
            <div class="map-gate"><p>The map is provided by Google Maps, which may set cookies and receive your IP address.</p>
            <p><button class="btn btn-sm" type="button" data-load-map>Show map</button> <a href="https://www.google.com/maps/search/?api=1&amp;query={e(q)}" target="_blank" rel="noopener">Open in Google Maps</a></p></div>
          </div></div>'''
    return f'''
<section class="page-hero"><div class="wrap">
  <h1>Start a project</h1>
  <p class="lede">Tell us what you're making and when. We'll come back to you with the right people and a plan, whether that's a full post package or a single service.</p>
  <p style="margin-top:24px"><a class="big-link" href="mailto:{ct["email"]}">{ct["email"]}</a><br><a class="big-link" href="tel:{ct["phone_href"]}">{e(ct["phone"])}</a></p>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap contact-grid">
  <form class="enquiry" data-to="{ct["email"]}">
    <h2 style="font-size:1.5rem;margin-bottom:24px">Send an enquiry</h2>
    <div class="row2"><div class="field"><label for="f-name">Name</label><input id="f-name" name="name" required autocomplete="name"></div>
    <div class="field"><label for="f-co">Company</label><input id="f-co" name="company" autocomplete="organization"></div></div>
    <div class="field"><label for="f-email">Email</label><input id="f-email" name="email" type="email" required autocomplete="email"></div>
    <div class="field"><label for="f-svc">What do you need?</label><select id="f-svc" name="service">
      <option>Full post package</option><option>Picture</option><option>Sound</option><option>VFX</option><option>Section 481 and co-production</option><option>Something else</option></select></div>
    <div class="field"><label for="f-msg">About the project</label><textarea id="f-msg" name="message" placeholder="Format, schedule, delivery date, budget range"></textarea></div>
    <button class="btn btn-solid" type="submit">Send enquiry</button>
    <p class="small muted" style="margin-top:12px">This opens your email app with your enquiry filled in. We'll only use your details to reply and to discuss your project. See our <a href="{cx.link("privacy")}">Privacy Policy</a>.</p>
  </form>
  <div>{locs}</div>
</div></section>'''


def legal_page(slug, title, intro_date=True):
    def render(cx):
        raw = open(os.path.join(ROOT, "content", "legal", slug + ".html"), encoding="utf-8").read()
        ct = C["contact"]
        ent = L["entities"]
        vals = {
            "controller": e(L["controller"]),
            "co_no": e(ent[0]["number"]), "co_office": e(ent[0]["office"]),
            "vfx_name": e(ent[1]["name"]), "vfx_no": e(ent[1]["number"]),
            "email": ct["email"], "phone": e(ct["phone"]), "phone_href": ct["phone_href"],
            "updated": e(L["updated"]), "enquiry_retention": e(L["enquiry_retention"]),
        }
        if "{{entities}}" in raw:
            blocks = ""
            for x in ent:
                blocks += f'''<h2>{e(x["name"])}</h2><dl class="facts-list">
<dt>Legal form</dt><dd>Private company limited by shares</dd>
<dt>Registered in</dt><dd>Ireland (Companies Registration Office)</dd>
<dt>Company number</dt><dd>{e(x["number"])}</dd>
<dt>Registered office</dt><dd>{e(x["office"])}</dd></dl>'''
            raw = raw.replace("{{entities}}", blocks)
        for k, v in vals.items():
            if "{{" + k + "}}" in raw:
                raw = raw.replace("{{" + k + "}}", v)
        import re
        raw = re.sub(r"\{\{link:([a-z0-9/-]+)\}\}", lambda m: cx.link(m.group(1)), raw)
        left = re.findall(r"\{\{[^}]+\}\}", raw)
        if left:
            WARN.append(f"unfilled tokens in {slug}: {left}")
        return f'''
<section class="page-hero"><div class="wrap">
  <p class="kicker">Last updated {e(L["updated"])}</p>
  <h1>{e(title)}</h1>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap"><div class="legal">{raw}</div></div></section>'''
    return render


def page_contact_test(cx):
    t = C["contact_test"]
    return f'''
<section class="test-banner" role="note"><div class="wrap">
  <strong>Test page.</strong> Enquiries sent from this page go to <a href="mailto:{t["to"]}">{t["to"]}</a>. It isn't linked from the site and is hidden from search engines.
</div></section>
<section class="page-hero"><div class="wrap">
  <p class="kicker">Contact form test</p>
  <h1>Send a test enquiry</h1>
  <p class="lede">Fill in the form and press Send. The enquiry is emailed straight to {t["to"]}, and the panel on the right shows exactly what the email will contain.</p>
</div></section>
<section class="section-tight" style="padding-top:0"><div class="wrap contact-grid">
  <form class="enquiry test-form" data-to="{t["to"]}" data-endpoint="{t["service"]}{t["to"]}" novalidate>
    <h2 style="font-size:1.5rem;margin-bottom:24px">Test enquiry</h2>
    <div class="row2"><div class="field"><label for="t-name">Name</label><input id="t-name" name="name" required autocomplete="name" value="Test Person"></div>
    <div class="field"><label for="t-co">Company</label><input id="t-co" name="company" autocomplete="organization" value="Test Productions"></div></div>
    <div class="field"><label for="t-email">Your email (replies go here)</label><input id="t-email" name="email" type="email" required autocomplete="email" placeholder="you@example.com"></div>
    <div class="field"><label for="t-svc">What do you need?</label><select id="t-svc" name="service">
      <option>Full post package</option><option>Picture</option><option>Sound</option><option>VFX</option><option>Section 481 and co-production</option><option>Something else</option></select></div>
    <div class="field"><label for="t-msg">About the project</label><textarea id="t-msg" name="message">This is a test enquiry from the new EGG website contact form.</textarea></div>
    <div class="hp" aria-hidden="true"><label for="t-hp">Leave this empty</label><input id="t-hp" name="_honey" tabindex="-1" autocomplete="off"></div>
    <p class="form-error" role="alert" hidden></p>
    <button class="btn btn-solid" type="submit">Send test enquiry</button>
    <div class="form-status" role="status" aria-live="polite" hidden></div>
  </form>
  <div>
    <div class="email-preview" aria-label="Preview of the email">
      <h2>What {t["to"]} will receive</h2>
      <dl>
        <dt>To</dt><dd>{t["to"]}</dd>
        <dt>Reply to</dt><dd data-pv="email">(your email)</dd>
        <dt>Subject</dt><dd data-pv="subject"></dd>
      </dl>
      <pre data-pv="body"></pre>
    </div>
    <div class="note" style="margin-top:28px">
      <p><strong>First test only:</strong> the form service, FormSubmit, emails {t["to"]} once with an "Activate Form" button. Click it, then send the test again. After that, enquiries arrive straight away.</p>
      <p>This only works on the live website or a local preview server. If you open this file straight from your computer, Send opens your email app with the same message to {t["to"]} instead.</p>
    </div>
  </div>
</div></section>'''


def page_404(cx):
    return f'''<section class="page-hero"><div class="wrap"><h1>This page isn't here</h1>
<p class="lede">It may have moved when we rebuilt the site. Try the <a href="{page_file("")}">home page</a>, <a href="{page_file("stream")}">Stream</a> or <a href="{page_file("contact")}">get in touch</a>.</p></div></section>'''


# ---------- registry: every URL on the site ----------
# path -> (page title, render function, extra options)
PAGES = {
    "":               ("", page_home, {}),
    "stream":         ("Stream", page_stream, {"desc": "Showreels and trailers from EGG Post Production & VFX."}),
    "ourwork":        ("Our Work", page_work, {}),
    "picture":        ("Picture", service_page("picture"), {}),
    "sound":          ("Sound", service_page("sound"), {}),
    "vfx":            ("VFX", service_page("vfx"), {}),
    "team":           ("Team", page_team, {}),
    "tax-incentives": ("Tax incentives", page_tax, {"desc": "Ireland's Section 481 film and TV tax credit: up to 40%. How each route works."}),
    "latest":         ("Latest", page_latest, {}),
    "contact":        ("Contact", page_contact, {}),
}
PAGES["contact-test"] = ("Contact form test", page_contact_test, {"noindex": True, "current": "contact"})
LEGAL_PAGES = {"privacy": "Privacy Policy", "cookies": "Cookie Policy", "terms": "Terms of Use", "accessibility": "Accessibility Statement", "legal": "Company information"}
for _slug, _t in LEGAL_PAGES.items():
    PAGES[_slug] = (_t, legal_page(_slug, _t), {"desc": f"{_t} for {S['name']}."})
for _p in C["posts"]:
    PAGES["latest/" + _p["slug"]] = (_p["title"], post_page(_p), {"desc": _p["body"][0][:155], "og": _p["img"] or None, "current": "latest"})


def build():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    for path, (title, fn, opt) in PAGES.items():
        cx = Ctx(path)
        current = opt.get("current", path)
        html = page(cx, title, fn(cx), current=current, desc=opt.get("desc"), dark=opt.get("dark", False), og=opt.get("og"), noindex=opt.get("noindex", False))
        f = os.path.join(OUT, page_file(path))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, "w", encoding="utf-8").write(html)

    src_img = os.path.join(ROOT, "src", "img")
    if os.path.isdir(src_img):
        shutil.copytree(src_img, os.path.join(OUT, "assets", "img"), ignore=shutil.ignore_patterns("README*", ".*"))
    fd = os.path.join(OUT, "assets", "fonts")
    os.makedirs(fd, exist_ok=True)
    for f in os.listdir(FONT_DIR):
        shutil.copy(os.path.join(FONT_DIR, f), fd)
    shutil.copy(os.path.join(ROOT, "src", "apple-touch-icon.png"), os.path.join(OUT, "assets", "apple-touch-icon.png"))

    cx = Ctx("")
    # the 404 page is shown at any address, so its relative links resolve from the site root via <base>
    html404 = page(cx, "Page not found", page_404(cx), noindex=True).replace("<head>", f'<head>\n<base href="{BASE}">', 1)
    open(os.path.join(OUT, "404.html"), "w", encoding="utf-8").write(html404)

    # Redirects from the old Squarespace URLs (Netlify/Cloudflare Pages format)
    red = ["/work /ourwork/ 301", "/cart / 301", "/home / 301"]
    red += [f"/{p['slug']} /latest/{p['slug']}/ 301" for p in C["posts"]]
    red += [f"/{t['slug']} /team/#{t['slug']} 301" for t in C["team"]]
    if NAMED:
        # serve the named files at clean addresses (egg.ie/stream/ shows stream/stream.html)
        red = [f"/{p + '/' if p else ''} /{page_file(p)} 200" for p in PAGES] + red
    open(os.path.join(OUT, "_redirects"), "w").write("\n".join(red) + "\n")

    urls = "".join(f"<url><loc>{S['url']}/{p + '/' if p else ''}</loc></url>" for p, v in PAGES.items() if not v[2].get("noindex"))
    open(os.path.join(OUT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    if DISPLAY:
        open(os.path.join(OUT, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n")
    else:
        open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {S['url']}/sitemap.xml\n")
    if DISPLAY and not NAMED:
        # hosts without _redirects support (GitHub Pages): a small page at each old address that forwards on
        n = 0
        for line in red:
            src, dest, code = line.split()
            if code != "301":
                continue
            folder = os.path.join(OUT, src.strip("/"))
            if os.path.exists(os.path.join(folder, "index.html")):
                continue
            os.makedirs(folder, exist_ok=True)
            rel = "../" * src.strip("/").count("/") + "../" + dest.lstrip("/")
            open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(
                f'''<!DOCTYPE html><html lang="en-IE"><head><meta charset="utf-8"><title>This page has moved</title>
<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={rel}">
<style>body{{background:#000;color:#ddd;font:17px/1.6 Helvetica,Arial,sans-serif;padding:48px}}a{{color:#fff}}</style></head>
<body><p>This page has moved. <a href="{rel}">Continue</a></p></body></html>''')
            n += 1
        print(f"  {n} forwarding pages for old addresses")
    print(f"Built {len(PAGES) + 1} pages into {OUT}{' (local links)' if LOCAL else ''}")
    for w in sorted(set(WARN)):
        print("  TODO before launch:", w)


if __name__ == "__main__":
    build()
