# clockwork72.github.io

Personal site. Plain HTML and a small Python build script, no theme or framework.

- `site/` home page, styles, scripts, fonts, images and CV, copied as is
- `writeups/<slug>/index.md` CTF writeups (front matter: `title`, `date`, `summary`; `draft: true` hides one)
- `templates/writeup.html` page template for writeups
- `build.py` builds `_site/`: writeup pages, code highlighting, redirects from the old Hugo URLs; it inlines and minifies the CSS, minifies the JavaScript, and renders math to HTML with `tools/katex-render.js` (needs node; without it, math is rendered in the browser)

Run locally:

```sh
pip install -r requirements.txt
python build.py
python -m http.server -d _site 8000
```

Pushing to `main` builds and deploys the site with GitHub Actions (`.github/workflows/pages.yml`).

## Credits

- Star positions: Yale Bright Star Catalog, 5th revised edition (Hoffleit & Warren), from the Harvard TDC copy.
- Necklace Nebula image: NASA, ESA and the Hubble Heritage Team (STScI/AURA).
- The site hosts Latin subsets of [Acari Sans Medium](https://fontsource.org/fonts/acari-sans) for headings and Adobe's Source Serif 4 (renamed Clockwork Serif) for body text. Both use the SIL Open Font License 1.1.
- Math: KaTeX, MIT License.
