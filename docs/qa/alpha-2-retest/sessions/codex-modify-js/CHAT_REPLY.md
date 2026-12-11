Fixed [inventory.js](<uat>/alpha-2-retest/sessions/codex-modify-js/project/inventory.js) to use numeric quantities for location totals and largest-stock selection. The new `--low-stock N` option adds a list of items strictly below `N`, sorted by quantity from lowest to highest.

Verified on `stock.csv`. North had **340** units, South **1,207**, and East **15**. The largest stock was **B200** with **1,200** units.

Running `node inventory.js stock.csv --low-stock 300` listed B201 (7), C300 (15), A101 (90), and A100 (250), in that order. I also verified that `--low-stock 90` excluded A101 at exactly 90 units.