# demo/data.js schema (contract between the data script and the page)

`demo/data.js` is generated; it contains one statement: `window.DEMO_DATA = { ... };`
(a JS file, not JSON, so the page also works when opened from disk via file://).

```
{
  "generated_by": "python -m overnight_hrv.demo",   // command that produced it
  "synthetic": true,                                 // all data is simulated
  "params": { "window_days": 28, "min_baseline_nights": 7, "normal_range_width_sd": 1.0 },
  "scenarios": [                                     // page order; the first is the default
    {
      "id": "spec-example",                 // kebab-case, stable
      "title": "The worked example from the spec", // short, English
      "description": "...",                 // 1–2 sentences, English, says what was simulated
      "params": { "window_days": 28, "min_baseline_nights": 7, "normal_range_width_sd": 1.0 },
                                            // params this scenario ran with; differs from the
                                            // top-level defaults only in "spec-example" (min 4)
      "focus_date": "2027-03-06",          // night the page selects first; always one of "nights"
      "nights": [
        {
          "date": "2027-03-01",
          "rmssd_millis": 48.2 | null,                 // null = not measured
          "status": "BASELINE_LEARNING",               // BaselineStatus name
          "baseline_night_count": 0,
          "typical_millis": 48.21 | null,
          "lower_millis": 40.59 | null,
          "upper_millis": 57.26 | null,
          "relative_deviation": -0.27 | null,
          "reason": "STILL_LEARNING",                  // ExplanationReason name
          "compared_with_date": "2027-03-05" | null,
          "previous_status": "BELOW_NORMAL" | null,
          "status_on_previous_baseline": "WITHIN_NORMAL" | null
        }
      ]
    }
  ]
}
```
Numbers are rounded to 2 decimals for display only; the algorithms run on unrounded inputs.
