I wrote `csv2md.js` and a sample file, `sample.csv`, and ran both. Every case below gave the expected output and exit code. I haven't committed anything.

**Usage**
```
node csv2md.js [--align l,c,r] [FILE]     # no FILE, or "-", reads stdin
```

**Output from the sample with `--align l,c,r`:**
```
| Product     |      Description       | Price |
| :---------- | :--------------------: | ----: |
| Widget      | Small, round, and blue |  4.99 |
| Gadget      | The "best" gadget ever | 19.50 |
| Gizmo       |  Line one<br>Line two  |     7 |
| Pipe\|Thing |       Has a pipe       |  0.25 |
```

**How it handles the requested cases**
- **CSV parsing:** quoted fields can contain commas, doubled quotes (`""` becomes `"`), and line breaks (both LF and CRLF). A leading BOM (a hidden marker Excel often adds at the start of a file) is removed.
- **Markdown safety:** a line break inside a field becomes `<br>`, because Markdown table cells can't hold real line breaks. `|` becomes `\|` so it doesn't split the cell, and backslashes are escaped.
- **`--align`:** it accepts `l`/`c`/`r` or `left`/`center`/`right`, as `--align X`, `--align=X` or `-a X`. Leaving an entry blank (as in `l,,r`) or listing fewer entries than there are columns leaves those columns at the default alignment.
- **Short rows:** rows with fewer fields than the widest row get empty cells added, so no data is cut off.
- **Errors and exit codes:**
  - 1 for input problems: file missing or unreadable, a quote that's never closed (the message gives the line number), or empty input.
  - 2 for usage problems: an unknown option or a bad alignment value.

**Checks I ran:** the sample from a file and from stdin, CRLF input with a short row, a missing file, a bad `--align` value, and an unclosed quote.

**Things to know**
- It reads the whole input into memory, so very large files will use a lot of RAM.
- Column padding is based on string length, so emoji and CJK text may line up slightly off in the raw Markdown. The rendered table is still correct.
- The comments in the file are written in caveman style, because the caveman-comments plugin you have installed applies to all code I write.