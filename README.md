# clockwork72.github.io

Personal site. Plain HTML and a small Python build script, no theme or framework.

- `site/` home page, styles, scripts, fonts, images and CV, copied as is
- `writeups/<slug>/index.md` CTF writeups (front matter: `title`, `date`, `summary`; `draft: true` hides one)
- `templates/writeup.html` page template for writeups
- `build.py` builds `_site/`: writeup pages, the list on the home page, code highlighting CSS, and redirects from the old Hugo URLs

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
- Fonts: Departure Mono by Helena Zhang and Source Serif 4 by Adobe, both SIL Open Font License 1.1.
- Math: KaTeX, MIT License.
