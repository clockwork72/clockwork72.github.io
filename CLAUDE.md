# Rules for this repo

- `main` is live: every push deploys. Work on `agent/research-site`, then fast-forward `main` and push after checking the build (the owner asked for every change to go live without asking).
- Check changes with `python build.py` and a local preview before pushing.
- The CV in `site/cv/` is public: no phone number, no private details. Only content the owner approved goes on the site.
- No analytics or new third-party scripts. The Spotify embed is the only one, on purpose.
- Keep the owner's own wording in the intro text; fix typos only.
- Commits: no Claude co-author or "Generated with" lines.
- Update `STATUS.md` before stopping.
