# Quarantine

Data that was produced by a version of the code with a known bug. Kept for
reference, deliberately not read by `build_master.py`.

## review_signal_sample_PRE-FIX_donotuse.csv

120 stores scored on 2026-09-12, before two fixes landed in `review_signal.py`:

1. **No star gate.** Every review was scored, including 5-star ones. The word
   "wait" matched "can't wait to come back", so praise was counted as a wait
   complaint. Audited by hand: several of the 18 hits were positive reviews.
2. **"impolite" missing from the staff vocabulary**, which is the exact word a
   real target store's review used, so that store scored nothing.

The run also hit the end of the free Apify credit partway through ($5.80 against
a $5 limit), after which every call returned 403 and the script recorded those
stores as "no reviews". So 80 of the 120 were never really checked.

Do not use these categories to send anything. Re-run once there is credit.
