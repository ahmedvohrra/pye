# Pye outbound

The cold email system behind Pye: finding restaurant operators who are a fit
for a self-ordering kiosk, working out what to say to each one, and sending it.

Built and run by Ahmed Vohra. Outreach is **email only**, because Ahmed is in
Pakistan and cannot call US numbers.

## If you only open one thing

**[00-START-HERE.md](00-START-HERE.md)** is the one page. After that:

| You want | Open |
|---|---|
| Where things stand, in numbers | [docs/STATUS.md](docs/STATUS.md) |
| What is open and who is blocking it | [docs/TODO.md](docs/TODO.md) |
| What each email actually says | [docs/pye-sequences.md](docs/pye-sequences.md) |
| Why a particular lead is not being emailed | `master_with_copy.csv`, the `blocked_reason` column |
| The rules this system runs on | [CLAUDE.md](CLAUDE.md) |

## How it works, in one paragraph

Leads come from five sources: our own scraping of restaurant websites, franchise
disclosure documents, OpenStreetMap, the POS vendors' own ordering pages, and
referrals. Each lead is checked against Jègil's targeting rule (3 or more
locations on any POS, or a single location on Shift4 or SpotOn), given a
sequence letter that decides which email it receives, and verified. Everything
lands in one file, `master_with_copy.csv`, one row per contact, with the actual
email that row will get. Anything that cannot be sent carries a plain-English
reason in `blocked_reason`, so that column doubles as the work queue.

## Reading the master

`master_with_copy.csv` is the system. A blank cell is not missing data, it is a
to-do. The fastest way to understand the state of the list is to sort by
`blocked_reason` and read the groups.

`Pye-master.xlsx` is the same data as a workbook if you would rather not open a
CSV with 6,619 rows.

## If you are going to run anything

Read [docs/REBUILDING.md](docs/REBUILDING.md) first, not just this file. Two
things in here will quietly undo live work if you run them in the wrong order:

- **Rebuilding re-blocks people who are already being emailed.** The rebuild
  re-picks one contact per business from scratch and does not know what has
  already been sent. You have to replay the releases afterwards, before running
  prune, or prune will offer to delete leads that are mid-sequence.
- **Never re-run `second_contacts.py` after an upload.** It will silently
  un-release people who are already receiving emails. The uploaded list is a
  record, not something to recompute.

Both have already happened once. REBUILDING.md has the exact commands.

## Spending money

Several steps cost money per row: Apify, Serper, MillionVerifier, Apollo.
Nothing in here spends without being asked for explicitly. Keep it that way.

## What is not in this repo

- `.env`, which holds seven live API keys. [.env.example](.env.example) lists
  the names you need, with no values.
- `build/apify/`, 47MB of raw scraper output. Re-fetchable, and it contains API
  keys scraped off third-party websites.

## A note on the contact data

This repo contains real contact details for 6,619 restaurant operators. It is
private for that reason. Do not fork it to a personal account, do not paste
rows into anything public, and do not add anyone to this repo who does not need
the list.
