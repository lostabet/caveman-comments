# Complete QA history table and a0b21c2 evidence

## What
Repaired the malformed table row in `docs/QA_HISTORY.md` (two rows were joined by `||`) and added a complete `a0b21c2` evidence appendix: the automatic generation test on a bare `rate_limiter.py`, the lesson that broken grammar is not a creative voice, all 15 controlled translation comparisons with code behavior, original, rewrite and assessment, and a note on what older comparisons lack.

## Why
The page had a broken table and kept only partial pairs. The full set shows what passed, what was thin on voice, and the inherited 1 ms deadline inaccuracy, without inventing any missing comment.

## Verification
New tests in `tests/test_qa_history_complete_table.py` check that no table row has `||`, that all 15 comparisons carry all four fields, and that the lesson, the generation section and the gap note exist. The full verify run passed.

## Limitations
The generation test section records results only. The repository does not hold the generated comment text for it, so none is quoted.
