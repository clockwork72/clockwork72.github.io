"""Build the site into _site/.

- Copies everything in site/ (home page, assets, CV, favicon).
- Turns each writeups/<slug>/index.md into _site/writeups/<slug>/index.html.
- Fills the writeup list on the home page.
- Writes redirects from the old Hugo URLs.
- Makes pages load fast: math rendered at build time (needs node; falls back to
  KaTeX in the browser), CSS minified and inlined, JavaScript minified.

Run:  pip install -r requirements.txt && python build.py
"""
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

import markdown
import rcssmin
import rjsmin
import yaml
from pygments.formatters import HtmlFormatter
from pygments.style import Style
from pygments.styles import get_style_by_name

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "site"
WRITEUPS = ROOT / "writeups"
OUT = ROOT / "_site"
TEMPLATE = (ROOT / "templates" / "writeup.html").read_text(encoding="utf-8")

MATH_CSS = '<link rel="stylesheet" href="/assets/katex/katex.min.css">'
MATH_HEAD = MATH_CSS + """
  <script defer src="/assets/katex/katex.min.js"></script>
  <script defer src="/assets/katex/auto-render.min.js"
    onload="renderMathInElement(document.querySelector('.post'),{delimiters:[{left:'\\\\[',right:'\\\\]',display:true},{left:'\\\\(',right:'\\\\)',display:false}]})"></script>"""

# Old Hugo URLs -> new ones, so existing links keep working.
REDIRECTS = {
    "winter": "/writeups/dicectf-2024-winter/",
    "litcrypto": "/writeups/litctf-2024-crypto/",
    "pathofsurvival": "/writeups/htb-ca-2024-path-of-survival/",
    "minspeed": "/",
    "posts": "/#writeups",
    "tags": "/#writeups",
    "categories": "/#writeups",
    "aboutme": "/",
}


def read_post(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        raise SystemExit(f"{path}: missing front matter")
    meta = yaml.safe_load(m.group(1)) or {}
    body = m.group(2).replace("<!--more-->", "")
    return meta, body


def separate_display_math(md_text):
    """Put blank lines around $$ blocks so they are parsed as display math.

    The old Hugo posts often start a $$ block right after a line of text.
    """
    out, in_math, in_code = [], False, False
    for line in md_text.split("\n"):
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        if in_code:
            out.append(line)
            continue
        if not in_math and s.startswith("$$"):
            out.append("")
            out.append(line)
            if len(s) > 2 and s.endswith("$$"):
                out.append("")
            else:
                in_math = True
            continue
        if in_math and s.endswith("$$"):
            out.append(line)
            out.append("")
            in_math = False
            continue
        out.append(line)
    return "\n".join(out)


def to_date(value):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value)[:10])


LINE_SPAN = re.compile(r'<span id="__span-\d+-\d+">')


def hanging_indent(body):
    """Give each code line its own indent, so a wrapped line continues
    a little to the right of where that line starts."""

    def one(m):
        start = re.sub(r"<[^>]+>", "", body[m.end() : m.end() + 800])
        n = min(len(start) - len(start.lstrip(" \xa0")), 40)
        return f'<span class="line" style="--indent:{n + 2}ch">'

    return LINE_SPAN.sub(one, body)


def render(md_text):
    md = markdown.Markdown(
        extensions=[
            "tables",
            "attr_list",
            "toc",
            "pymdownx.superfences",
            "pymdownx.highlight",
            "pymdownx.arithmatex",
        ],
        extension_configs={
            "toc": {"toc_depth": "2"},
            "pymdownx.highlight": {
                "use_pygments": True,
                "css_class": "highlight",
                "guess_lang": False,
                "line_spans": "__span",
            },
            "pymdownx.arithmatex": {"generic": True},
        },
    )
    body = hanging_indent(md.convert(separate_display_math(md_text)))
    h2s = [t for t in md.toc_tokens if t["level"] == 2]
    toc = ""
    if len(h2s) >= 3:
        items = "".join(f'<li><a href="#{t["id"]}">{t["name"]}</a></li>' for t in h2s)
        toc = f'<nav class="toc" aria-label="Sections"><p>In this writeup</p><ul>{items}</ul></nav>'
    return body, toc


MATH = re.compile(r'<(span|div) class="arithmatex">(.*?)</\1>', re.S)


def prerender_math(body):
    """Turn arithmatex placeholders into KaTeX HTML with node. None if node is missing."""
    found = MATH.findall(body)
    if not found:
        return body
    items = []
    for tag, inner in found:
        tex = html.unescape(inner).strip()
        tex = tex[2:-2] if tex[:2] in ("\\(", "\\[") else tex
        items.append([tex, tag == "div"])
    try:
        res = subprocess.run(
            ["node", str(ROOT / "tools" / "katex-render.js")],
            input=json.dumps(items), capture_output=True, text=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    rendered = iter(json.loads(res.stdout))

    def one(m):
        out = next(rendered)
        return f'<div class="math-display">{out}</div>' if m.group(1) == "div" else out

    return MATH.sub(one, body)


def lazy_images(body):
    return re.sub(r"<img (?![^>]*\bloading=)", '<img loading="lazy" decoding="async" ', body)


# Code colours: GitHub's dark theme at night, its light counterpart in daylight.
DARK_TO_LIGHT = {
    "#e6edf3": "#1f2328", "#f85149": "#cf222e", "#ff7b72": "#cf222e", "#79c0ff": "#0550ae",
    "#f0883e": "#953800", "#ffa657": "#953800", "#d2a8ff": "#8250df", "#7ee787": "#116329",
    "#a5d6ff": "#0a3069", "#8b949e": "#59636e", "#6e7681": "#59636e", "#490202": "#ffebe9",
    "#ffa198": "#82071e", "#0f5323": "#dafbe1", "#56d364": "#116329",
}
CODE_BG = {"night": "#10153a", "day": "#f6f8fc"}


def code_css():
    dark = get_style_by_name("github-dark")
    light = type("GithubLight", (Style,), {
        "styles": {t: re.sub(r"#[0-9a-fA-F]{6}", lambda m: DARK_TO_LIGHT[m.group(0).lower()], v)
                   for t, v in dark.styles.items()},
        "background_color": CODE_BG["day"],
        "highlight_color": "#fff8c5",
    })
    night_sel, day_sel = ':root:not([data-theme="day"]) .highlight', ':root[data-theme="day"] .highlight'
    return (
        HtmlFormatter(style=dark).get_style_defs(night_sel)
        + HtmlFormatter(style=light).get_style_defs(day_sel)
        + f"\n{night_sel} {{ background: {CODE_BG['night']}; }}\n{day_sel} {{ background: {CODE_BG['day']}; }}\n"
        + ".highlight pre { background: transparent; }\n"
    )


def inline_css(out_dir, code_css):
    """Put the (small) stylesheets straight into each page: no extra round trip."""
    src = OUT / "assets"
    main_css = rcssmin.cssmin((src / "fonts.css").read_text(encoding="utf-8") + (src / "style.css").read_text(encoding="utf-8"))
    code_css = rcssmin.cssmin(code_css)
    for page in out_dir.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        new = text.replace('<link rel="stylesheet" href="/assets/style.css">', f"<style>{main_css}</style>")
        new = new.replace('<link rel="stylesheet" href="/assets/code.css">', f"<style>{code_css}</style>")
        if new != text:
            page.write_text(new, encoding="utf-8")
    (src / "fonts.css").unlink()
    (src / "style.css").unlink()


def redirect_page(target):
    t = html.escape(target, quote=True)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<title>Moved</title><link rel="canonical" href="{t}">'
        f'<meta http-equiv="refresh" content="0; url={t}">'
        f'</head><body><p>This page moved to <a href="{t}">{t}</a>.</p></body></html>\n'
    )


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC, OUT)

    css_for_code = code_css()
    math_in_browser = False

    posts = []
    for md_file in sorted(WRITEUPS.glob("*/index.md")):
        meta, md_text = read_post(md_file)
        if meta.get("draft"):
            continue
        slug = md_file.parent.name
        title = str(meta["title"]).replace(" - ", ": ")
        date = to_date(meta["date"])
        summary = str(meta.get("summary") or meta.get("description") or "")
        body, toc = render(md_text)
        body = lazy_images(body)
        math_head = ""
        if "arithmatex" in body:
            done = prerender_math(body)
            if done is None:
                math_in_browser = True
                math_head = MATH_HEAD
            else:
                body, math_head = done, MATH_CSS

        page = TEMPLATE.format(
            title=html.escape(title),
            summary=html.escape(summary, quote=True),
            date_iso=date.isoformat(),
            date_long=date.strftime("%B %Y"),
            toc=toc,
            body=body,
            math_head=math_head,
        )
        dest = OUT / "writeups" / slug
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(page, encoding="utf-8")
        for asset in md_file.parent.iterdir():
            if asset.name != "index.md" and asset.is_file():
                shutil.copy2(asset, dest / asset.name)
        posts.append((date, slug, title, summary))

    posts.sort(reverse=True)
    items = "\n".join(
        f'        <li><time datetime="{d.isoformat()}">{d.strftime("%b %Y")}</time>'
        f'<div><a href="/writeups/{s}/">{html.escape(t)}</a><p>{html.escape(sm)}</p></div></li>'
        for d, s, t, sm in posts
    )
    index = OUT / "index.html"
    index.write_text(
        index.read_text(encoding="utf-8").replace(
            "<!-- WRITEUPS -->", f'<ul class="writeups">\n{items}\n      </ul>'
        ),
        encoding="utf-8",
    )

    for old, new in REDIRECTS.items():
        if new.startswith("/writeups/") and not (OUT / new.lstrip("/") / "index.html").exists():
            new = "/#writeups"
        d = OUT / old
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(redirect_page(new), encoding="utf-8")

    inline_css(OUT, css_for_code)
    js = OUT / "assets" / "sky.js"
    js.write_text(rjsmin.jsmin(js.read_text(encoding="utf-8")), encoding="utf-8")
    # Version the script URL, so a browser never pairs a new page with an old cached script.
    v = hashlib.sha256(js.read_bytes()).hexdigest()[:10]
    for page in OUT.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        if 'src="/assets/sky.js"' in text:
            page.write_text(text.replace('src="/assets/sky.js"', f'src="/assets/sky.js?v={v}"'), encoding="utf-8")
    if not math_in_browser:
        for f in ("katex.min.js", "auto-render.min.js"):
            (OUT / "assets" / "katex" / f).unlink()

    print(f"built {len(posts)} writeups into {OUT}" + (" (math rendered in the browser: node not found)" if math_in_browser else ""))


if __name__ == "__main__":
    main()
