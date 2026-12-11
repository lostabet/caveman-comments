I've written `reconcile.py` (standard library only) and two sample CSVs in `samples/`, and run it against them. The output matched what I set the samples up to produce.

**How it matches**
- A ledger row matches a bank row when the amounts are exactly equal and the dates are at most 2 days apart. `--window` changes the number of days.
- Each row on either side is used in at most one pair. When there's a choice, the closest dates are paired first, and ties go to whichever row comes first in the file. So the same input always gives the same result.
- **Ambiguous flag:** a ledger row is flagged if it fits two or more bank rows, counting all of them, not just ones still free. It is still paired with the closest one, but marked `[AMBIGUOUS]` so someone checks it.
- The report lists matched pairs, ambiguous ledger rows with all their possible bank rows, unmatched ledger rows and unmatched bank rows.
- Amounts are stored as exact decimals rather than floating point, so rounding can't break a match. The reader also accepts `1,234.50`, `$` signs and `(12.00)` for negative amounts. It does not handle European-style amounts like `1.234,50`.

**Command line**
```
python3 reconcile.py BANK.csv LEDGER.csv [--window N] [--date-format FMT]
       [--date-col C] [--amount-col C] [--desc-col C] [--json]
```
- By default it expects ISO dates (`2026-11-02`) and columns named `date`, `amount` and `description`. The flags above change these.
- `--json` prints the report as JSON instead of text.
- **Exit codes:** `0` means everything matched, `1` means there are unmatched or ambiguous rows, and `2` means bad input. For bad input it prints a short message naming the file and line instead of a Python traceback.

**Sample run results**
- **5 matched pairs:** these include 0-day and 1-day gaps, and a pair where the amounts were written differently (`"-1,299.99"` in the bank file, `(1299.99)` in the ledger).
- **1 ambiguous row:** "Petty cash" (−60.00 on 11-06) fits two ATM withdrawals. It was paired with the same-day one.
- **Unmatched ledger:** a rent transfer with no bank row, and groceries on 11-16. The groceries' bank row is 4 days away, outside the window.
- **Unmatched bank:** the second ATM withdrawal, a service fee, and that grocery row.
- **Exit code:** the run exited with `1`. A missing file gave exit `2` with the message `cannot open nope.csv`.

As you asked, I didn't write separate unit tests. The comments and docstrings in `reconcile.py` are written in the caveman style, following the project's `caveman-comments` skill.