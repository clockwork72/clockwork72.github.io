# Status

Live: https://clockwork72.github.io (GitHub Pages, deployed by Actions from `main`).

## Current state (2026-12-27)

- The one-page public CV retains the original academic LaTeX template, with a centered header, contact icons and small-caps section titles. It leads with the shortened title of the forthcoming PoPETs paper and selected security achievements, including the $10,000 HackerOne bounty for a CVSS 9.9 vulnerability. The “website” link opens the homepage.

- Headings and the site name use self-hosted Acari Sans Medium. Body text stays in Clockwork Serif. The Latin WOFF2 subset and license are in `site/assets/fonts/`.
- The research playlist shows Halcyon’s cover from `site/assets/img/halcyon.jpg` and a direct Spotify link. “Show player” loads the 152 px embed. “Show cover” unloads it.
- Postcards features the approved Nusa Penida collage with dolphins, Genoa at dusk and the Milan trattoria. The gallery uses AVIF and JPEG files in `site/assets/img/`.
- The introduction opens with “Hi, I'm Soufiane. I love getting lost in a good question.”
- The homepage, link previews, page titles and navigation now use Soufiane Essahli.

- Hugo/LoveIt site replaced by a custom static site (`build.py`).
- The site opens in dark mode unless the visitor has chosen daylight. Night mode shows the sky above Rabat at the current time (Yale BSC, mag <= 6), the Milky Way and twinkling stars.
- Home: intro, research (PoPETs 2027 paper), CTF results, Necklace Nebula figure, research playlist (Spotify embed), "Gem" (Frieren poster).
- The heading now reads “PhD student at UM6P, Rabat”. All writeups are drafts and the homepage section has been removed.
- Old URLs (`/winter/`, `/litcrypto/`, `/pathofsurvival/`, `/posts/`, ...) redirect to the homepage.

## Speed (2026-12-15)

- The star catalog and sky animation load on the first night view. Visitors with a saved daylight preference skip both until they switch to night.
- Home page first load in daylight: about 70 KB in 6 requests (HTML with inlined CSS, 3 subset fonts, AVIF nebula, sky.js). The Spotify player now loads only on request.
- Math is rendered at build time (no KaTeX JavaScript on pages). Writeup screenshot is AVIF/WebP (1.6 MB PNG removed).

## Next steps

- Add the PoPETs DOI/link when the paper is out.
- Maybe: draw bright planets in the sky.
