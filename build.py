"""Build the site into _site/.

- Copies everything in site/ (home page, assets, CV, favicon).
- Turns each writeups/<slug>/index.md into _site/writeups/<slug>/index.html.
- Fills the writeup list on the home page.
- Writes redirects from the old Hugo URLs.

Run:  pip install -r requirements.txt && python build.py
"""
import datetime as dt
import html
import re
import shutil
from pathlib import Path

import markdown
import yaml
from pygments.formatters import HtmlFormatter

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "site"
WRITEUPS = ROOT / "writeups"
OUT = ROOT / "_site"
TEMPLATE = (ROOT / "templates" / "writeup.html").read_text(encoding="utf-8")

MATH_HEAD = """<link rel="stylesheet" href="/assets/katex/katex.min.css">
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

    formatter = HtmlFormatter(style="github-dark")
    (OUT / "assets" / "code.css").write_text(
        formatter.get_style_defs(".highlight") + "\n.highlight { background: #10153a; }\n.highlight pre { background: transparent; }\n",
        encoding="utf-8",
    )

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

        page = TEMPLATE.format(
            title=html.escape(title),
            summary=html.escape(summary, quote=True),
            date_iso=date.isoformat(),
            date_long=date.strftime("%B %Y"),
            toc=toc,
            body=body,
            math_head=MATH_HEAD if "arithmatex" in body else "",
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
        d = OUT / old
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(redirect_page(new), encoding="utf-8")

    print(f"built {len(posts)} writeups into {OUT}")


if __name__ == "__main__":
    main()
