# Status

Live: https://clockwork72.github.io (GitHub Pages, deployed by Actions from `main`).

## Current state (2026-12-15)

- Hugo/LoveIt site replaced by a custom static site (`build.py`).
- Night sky: real stars above Rabat at the current time (Yale BSC, mag <= 6), Milky Way band, twinkling; light/dark toggle (dark by default).
- Home: intro, research (PoPETs 2027 paper), CTF results, writeups list, Necklace Nebula figure, research playlist (Spotify embed), "Gem" (Frieren poster), Postcards (4 approved collages from ~/Photomap-Instagram/Approved: Bali, Windows, Genoa at dusk, Milan trattoria; frameless, equal-height rows, no motion).
- Three writeups live; LeetCode post kept as a draft.
- Old URLs (`/winter/`, `/litcrypto/`, `/pathofsurvival/`, `/posts/`, ...) redirect to the new pages.

## Speed (2026-12-15)

- Light mode is the default; the star catalog (40 KB) and sky animation load only when someone switches to night.
- Home page first load in daylight: about 70 KB in 6 requests (HTML with inlined CSS, 3 subset fonts, AVIF nebula, sky.js). Spotify player loads only when scrolled near.
- Math is rendered at build time (no KaTeX JavaScript on pages). Writeup screenshot is AVIF/WebP (1.6 MB PNG removed).

## Next steps

- Add the PoPETs DOI/link when the paper is out.
- Maybe: draw bright planets in the sky.
