# TRB2027Hub: unofficial TRB 2027 Annual Meeting program site

A static site (`site/`) built from `data/TRB_2027_Program.pdf` (TRB program "as of Nov 9, 2026"). Deadline: usable by **Jan 6, 2027** (meeting runs Jan 10-14, 2027).

## Rules (from Prof. Choi)
- **LIVE since 2026-12-18** (Prof. Choi: "go live"): https://umn-choi-lab.github.io/trb2027/. Repo `UMN-Choi-Lab/trb2027` (public), branch `main`. `.github/workflows/pages.yml` deploys `site/` on every push to main, so **a push to main = a public deploy**. Check with `HUB_URL=https://umn-choi-lab.github.io/trb2027/ node scripts/smoke_test.mjs`.
- Never commit `data/TRB_2027_Program.pdf` (gitignored). Only the parsed site data is published.
- The homepage repo (`/home/chois/gitsrcs/choi-seongjin.github.io`) belongs to the Homepage session (`choi-seongjin-github-io-c0`). We asked it to add a link to the hub; never edit that repo from here.
- The full program is **public** (Prof. Choi's decision, 2026-12-18; this replaces the original staticrypt/unlisted plan). Keep these two things:
  - the sticky "unofficial, as of Nov 9; verify times/rooms on the official TRB app" banner, and
  - the footer credit "Program content © Transportation Research Board; unofficial mirror for convenience."
  Risk noted: the program text is TRB's copyright, and a public mirror could get a takedown request.
- Who's-here entries are **self-submitted opt-in only**. Never scrape personal info.
- Socials tab = **Receptions** (formal, hosted by an organization) + **Socials** (casual, interest-based: chess/poker, morning run, CrossFit, Women in Transportation, Latinx in Transportation). `type` field.
- Socials: every item carries `status` = `verified-2027` | `reported` | `unverified`. User submissions appear only after moderation.

## Layout
- `scripts/parse_program.py`: PDF → `build/program.json` (build-time input for the other scripts, never published) + `site/data/program.dat` (same JSON, gzip, mtime=0; the page decodes it with `DecompressionStream`). Not shipping a one-click JSON is deliberate (TRB/NAS terms of use forbid "derivative datasets"). Runs pdftotext itself and asserts at the end that session count = time-line count, the paper-ID set equals the PDF's ID set, and UIDs are unique.
- `scripts/embed.mjs`: transformers.js `Xenova/bge-small-en-v1.5` (q8, CLS pooling) → `site/data/emb.bin` (Float32 sessions×384) and `paper_emb.bin` (Int8×127, papers in flattened program order). The browser loads the **same model** (`EMB_MODEL` in index.html) to embed the query, so the two must stay in sync. Re-run after any re-parse.
- `scripts/atlas_links.py`: joins TRB authors to Transport Atlas (`../transport-atlas-data`) → `site/data/atlas_links.json` (atlas coauthor pairs, plus atlas phantoms who are at TRB). Used by the Phantom collaborators tab, which ranks people in the browser: author vector = mean of paper vectors, not a direct coauthor (2+ hops; changed from 3+ on 2026-12-18 per Prof. Choi), atlas phantoms ⚡ boosted. Known ceiling: matching is by exact name, so common names (e.g. "Yang Li") merge different people. Disambiguating would need affiliations, which the PDF doesn't have.
- `scripts/topic_map.py` (uv venv `build/.venv`: umap-learn, scikit-learn): UMAP of the paper vectors, then KMeans **on the 2D layout** (contiguous colored regions) and TF-IDF labels → `site/data/map.json`. Map tab: dark canvas, additive glow, hue = angle around the center, paper titles at zoom ≥ 5×.
- `scripts/render_map.mjs`: renders the map in 4 states to `build/map_*.png`. **Render and look at these before showing any visual change.**
- `scripts/smoke_test.mjs`: Playwright headless check of every view (needs the local server).
- `site/index.html`: the whole app (vanilla JS, hash routes: home (default landing), map, program, my, my=<uids> share import, lab, paper/<ID>, now, comm, find, meet, socials, who, digest).
- `site/data/lab.json`: lab roster, Minnesota author/keyword lists, per-paper abstract/PDF/code/slides slots, and form config. **Hand-edited.**
- `site/data/socials.json`, `site/data/whoshere.json`: seed lists.

## Rebuild / preview
```
python3 scripts/parse_program.py && node scripts/embed.mjs && python3 scripts/atlas_links.py && build/.venv/bin/python scripts/topic_map.py
python3 -m http.server 30020 -d site     # http://cege-u-tol-gpu-01.cege.umn.edu:30020/
node scripts/smoke_test.mjs
```

## Parser facts (verified 2026-12-18)
- **665 timed entries**: 471 sessions, 73 poster sessions, 106 committee meetings (B0194 TWGs plus `ACF17 | ... Committee` business meetings), 7 TRR editorial (X0049), 6 unnumbered events (Career Fair, Exhibits, ...), 2 special. The "~495" in the brief came from a naive grep that misses headers after page breaks (`\f`) and the committee-code headers.
- **5,468 unique paper IDs** (P27-*, TRBAM-27-*, C27-*) = the PDF's ID set exactly. Missing C27 (115 papers) was found only via the map tooltip on 2026-12-18, so if a new prefix appears, add it to `PID_RE`. 1,073 have poster boards (e.g. `- A465`). P27-21013/14/15 (session 1039) are printed with no authors.
- Page footers can land mid-session, and some headings are orphaned at the bottom of the previous page ("Exhibit Hall Opening Reception"). `header_start()` handles both.
- The PDF has **no rooms and no affiliations**. The Minnesota filter is therefore a heuristic: keyword match plus the `mn_authors` list in lab.json. Extend that list.
- Session UID = `<num or title-slug>_<DD><HHMM>`, stable across re-parses, so stars in localStorage survive.

## Moderation (live: Google Form, 2026-12-18)
- Form: https://forms.gle/gCzSG6DhQeQR8EDH8. Its `formResponse` URL and entry IDs are in `lab.json > forms.social_post`; the in-page form POSTs there with no-cors. The responses sheet has an `approved` checkbox column (L) and an `Approved` tab built with FILTER.
- **Still TODO:** publish the `Approved` tab to the web as CSV and put the URL in `forms.approved_social_csv`. Until then approved items don't appear automatically; copy them into `socials.json` by hand.
- `gateSubmissions()` hides the form whenever `social_post.url` is empty.

### Original proposal
Simplest option that works with static hosting: **Google Form → Google Sheet**.
1. Create the form (fields: name, host, date, start, end, venue, url, note, submitter). Put its `formResponse` URL and `entry.NNN` IDs in `lab.json > forms.social_post`. The in-page form then POSTs there (no-cors).
2. Add an `Approved` sheet tab: `=FILTER(Responses!A:J, Responses!K:K=TRUE)` with a checkbox column K. Publish only that tab to the web as CSV and put the URL in `forms.approved_social_csv`. The page merges it at load. Moderation = ticking the checkbox.
3. Who's-here works the same way: `forms.whoshere` (form link) and `forms.approved_whoshere_csv`.
Until the form exists, the reception form falls back to a prefilled `mailto:` to `forms.moderator_email`, which is empty and needs setting.
