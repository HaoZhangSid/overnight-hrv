# Interactive demo

`index.html` shows what the library answers for a few simulated people: each night's RMSSD,
the personal normal range, and, for any night you select, why its status is what it is. A night
can turn "within normal" because the range drifted to meet it, not because the person recovered.
Selecting a night rings the night it was compared with and draws that night's range over it, so
such a case can be seen, not only read.

All data is synthetic. It is computed by the Python reference implementation, not drawn by hand.

## Open it

Open `demo/index.html` in a browser. It is one file with no dependencies and no network access;
it works from disk (`file://`) and on GitHub Pages. Hover or tap a night to read it. With the
keyboard, focus the chart, move with ← and →, and press Enter to select a night. "Show as table"
lists every value.

## Regenerate the data

`data.js` is generated; do not edit it. From the repository root:

```
cd reference && pip install -e ".[dev]" && python -m overnight_hrv.demo
```

This writes `demo/data.js` in the format described in [`SCHEMA.md`](SCHEMA.md). The scenarios are
defined in [`reference/src/overnight_hrv/demo.py`](../reference/src/overnight_hrv/demo.py).
