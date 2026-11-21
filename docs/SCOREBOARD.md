# Jègil's campaign scoreboard

Two copies of the same page:

- **Vercel (for Jègil):** https://pye-scoreboard.vercel.app, open to anyone with the link for now (Ahmed, 2026-11-12). It can be put behind a username
  and password (`site/middleware.js`, Basic auth): set
  `SCOREBOARD_USER` and `SCOREBOARD_PASSWORD` in the Vercel project
  `ahmed-vohras-projects/pye-scoreboard` and redeploy.
  The interested-leads table (names, phones) is not on this copy.
- **claude.ai artifact:** https://claude.ai/artifact/P3Gjz3srCaN8sutbqTrrcz,
  private until shared from its Share menu.

## Refresh

```bash
python pipeline/dashboard_data.py -o build/metrics.json   # one read-only Instantly call
python pipeline/scoreboard_data.py                       # writes build/scoreboard/*.csv
python pipeline/scoreboard_site.py                       # writes site/public/index.html
cd site && vercel deploy --prod --yes                    # publishes to Vercel
```

For the artifact, or just ask Claude "refresh the scoreboard": upload each CSV
as an asset and point the matching dataset (`totals`, `leads`, `segments`,
`breakdown`) at the new `/_blob/` url with a fresh `updated.at`.

## Where the numbers come from

Interested and meetings come from `docs/drafts/interested-leads.csv`, the
hand-kept list of everyone who replied with interest. Keep it current, because
`data/replies.csv` lags. A meeting is a row whose Priority says "Meeting
booked". People often book from a different address than the one we mailed
(Jasraj Deol booked from a personal Gmail), which is why this is kept by hand.

Canada counts and "new this week" are typed at the top of
`pipeline/scoreboard_data.py`; update them before each refresh.
