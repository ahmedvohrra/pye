# Rebuilding the master, and why you probably should not

## The five steps, in order

```
cd pipeline
python build_master.py   -o ../master.csv
python render_copy.py    ../master.csv          -o ../master_with_copy.csv
python geo_filter.py     ../master_with_copy.csv -o ../master_with_copy.csv
python dedupe_business.py ../master_with_copy.csv -o ../master_with_copy.csv
python icp_rule.py       ../master_with_copy.csv -o ../master_with_copy.csv
```

All five, every time. `build_master` writes `master.csv`, **not**
`master_with_copy.csv`, so the second step is what produces the file
everything else reads. The last three add `country_flag`, `business_dupe`
and `icp_verdict` in place.

Stopping after step two leaves `icp_verdict` missing, and `sendable()`
requires it. Send-ready then reads **0**, which looks like the list has
been destroyed. It has not; three steps are simply missing.

## The rebuild is not idempotent

`dedupe_business` keeps one contact per business and **the choice is not
stable**. Running it again on the same input swaps some of the addresses it
kept for ones it previously held back.

Measured on 2026-10-29: a rebuild dropped 48 addresses that were already
loaded into Instantly and raised 51 that nobody had ever read. Five of the
51 were junk, including `dm@skytabshift.com`, which is the POS vendor's own
inbox.

So a rebuild is never a cheap way to apply a small change. Rebuilding to
suppress five addresses surfaces another fifty that need vetting, and the
addresses it drops keep running their sequences inside Instantly, where
only `prune_instantly.py` can stop them.

## Change a few rows without rebuilding

These write directly onto `master_with_copy.csv` and leave every other row
untouched. Each takes `--go`; without it they only report.

| script | what it applies |
|---|---|
| `apply_suppress.py` | `data/suppress.csv` |
| `release_second.py` | a verified second contact at a business |
| `fix_audit_2026_11_01.py` | one run's audit corrections |

`name_overrides.csv` is read by `build_master`, so a name corrected only in
the master is lost on the next rebuild. Correct it in both.

## Two people must not write this file at once

On 2026-11-02 a rebuild run in one session overwrote targeted fixes made in
another: 57 released second contacts were blocked again, the ChowNow
evidence was erased and a cleaned business name reverted. 29 of those
addresses were already live in Instantly at the time, so the master and the
sending tool disagreed until the fixes were re-applied.

Nothing in the pipeline locks the file. Before rebuilding, check that no
other session is working on it, and afterwards re-run the scripts in the
table above, because every one of them is idempotent and re-applying costs
nothing.

## After any rebuild

```
python launch_check.py          # the whole board
python export_instantly.py      # regenerate the campaign files
python upload_missing.py        # report, then --apply
python prune_instantly.py       # report, then --go
```

`upload_missing` inserts only what Instantly lacks, so it cannot duplicate
anyone. `prune_instantly` removes the leads the master no longer wants;
leaving it out is what lets a suppressed contact keep receiving touch 3 and
touch 4.

Two `launch_check` failures are the check being out of date rather than a
fault: it still expects Tue-Thu when the campaigns send Mon-Thu, and it
still asserts "nothing is live yet" from before the 2026-10-13 launch.

## After every rebuild: replay the second-contact releases

`dedupe_business` re-picks one contact per business from scratch. It knows
nothing about what has already been sent, so every rebuild puts
`one contact per business` back on second contacts that were released and
uploaded days ago. On 2026-11-03 that left 84 addresses live in Instantly and
blocked in the master at the same time, and `prune_instantly` offered to delete
all 84 because prune believes the master.

Replay both releases after a rebuild, before running prune:

    python release_second.py --go                              # the verify slices
    python release_from_list.py build/second-contacts-ready.csv --go

Do **not** re-run `second_contacts.py` to rebuild that list first. It decides
who is releasable by asking Instantly whether every peer at the business has
finished four touches, and once the second contact is itself uploaded it
becomes a peer that has not finished. The business stops qualifying and the
script reports far fewer ready rows than it did the first time, silently
un-releasing people who are already being mailed. The list is a record of what
was uploaded, not a thing to recompute.
