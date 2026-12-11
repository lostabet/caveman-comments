Both bugs are fixed and `--low-stock N` works. I ran it on `stock.csv` and the output is correct.

**What was wrong:** the quantity column was read as text and never turned into a number. So the totals glued the digits together instead of adding them (North came out as `"0250" + "90"`). And the largest-item check compared text, where `"90"` beats `"1200"` because `9 > 1`. `parseCsv` now converts the quantity to a number. If a quantity is empty or not a number, the tool prints which line is bad and exits with code 2, so a bad row can't quietly throw off the totals.

**Output on `stock.csv`:**
```
$ node inventory.js --low-stock 100 stock.csv
North: 340
South: 1207
East: 15
Largest stock: B200 (1200)
Low stock (< 100):
  B201 Spring (7)
  C300 Hinge (15)
  A101 Nut M6 (90)
```
The per-location totals and B200 as the largest item match the CSV.

**How `--low-stock` behaves:**
- It can go before or after the file, and `--low-stock=N` also works.
- "Below N" means strictly less than N, so an item with exactly N isn't listed.
- Items with the same quantity are sorted by SKU, so the order is the same every run.
- The low-stock list is printed after the normal summary rather than replacing it. If nothing is below N, it prints `(none)`.
- A missing or non-numeric N, an unknown option, or no file prints a usage message and exits with code 2.

I also rewrote the comments in `inventory.js` in the caveman style that this project's comment skill requires.

One limit I left alone: the CSV parser just splits on commas, so a quoted item name containing a comma would break that row.