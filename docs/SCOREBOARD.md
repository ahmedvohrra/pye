# Jègil's campaign scoreboard

Live page: https://claude.ai/artifact/P3Gjz3srCaN8sutbqTrrcz (a claude.ai Data
artifact, private until shared from its Share menu).

It reads four CSVs attached to the artifact. To refresh, ask Claude
"refresh the scoreboard", or do it by hand:

```bash
python pipeline/dashboard_data.py -o build/metrics.json   # one read-only Instantly call
python pipeline/scoreboard_data.py                       # writes build/scoreboard/*.csv
```

Then upload each CSV to the artifact as an asset and point the matching
dataset (`totals`, `campaigns`, `sources`, `countries`) at the new `/_blob/`
url with a fresh `updated.at`.

UK and Canada counts are typed into `COUNTRY_EXTRA` in
`pipeline/scoreboard_data.py` until those leads live in the master. Update them
from the UK and Canada extraction sessions before each refresh.

Meetings are counted from `data/replies.csv` rows whose text starts
`MEETING BOOKED`, because people often book from a different address than the
one we mailed (Jasraj Deol booked from a personal Gmail).
