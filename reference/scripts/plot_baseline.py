"""Draw the README figure: 60 synthetic nights against the personal baseline.

Run from the reference/ directory after ``pip install -e ".[plot]"``:

    python scripts/plot_baseline.py
"""

from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render to a file, no window

import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from overnight_hrv import BaselineStatus, NightlyRmssd, assess_baseline  # noqa: E402
from overnight_hrv.synthetic import nightly_rmssd_series  # noqa: E402

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "images" / "baseline-example.png"

# Colours from a validated, colour-blind-safe chart palette.
SERIES = "#257de0"
RANGE_FILL = "#cce3fd"
TYPICAL = "#1b64be"
BELOW = "#f18a59"
INK = "#191919"
SECONDARY_INK = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
LEARNING_FILL = "#f4f4f4"

NIGHT_COUNT = 60
FIRST_NIGHT = date(2026, 3, 1)
SICK_NIGHTS = range(44, 49)  # five nights 30 % lower, as during an illness
MISSING_NIGHTS = {12, 27, 38, 53}  # watch not worn, or RMSSD withheld


def synthetic_history() -> list[NightlyRmssd]:
    values = nightly_rmssd_series(NIGHT_COUNT, typical_millis=48.0, log_sd=0.07, seed=12)
    values[list(SICK_NIGHTS)] *= 0.7
    return [
        NightlyRmssd(
            FIRST_NIGHT + timedelta(days=i),
            None if i in MISSING_NIGHTS else round(float(v), 1),
        )
        for i, v in enumerate(values)
    ]


def main() -> None:
    assessments = assess_baseline(synthetic_history())
    dates = [a.date for a in assessments]
    rmssd = np.array([np.nan if a.rmssd_millis is None else a.rmssd_millis for a in assessments])
    lower = np.array([np.nan if a.lower_millis is None else a.lower_millis for a in assessments])
    upper = np.array([np.nan if a.upper_millis is None else a.upper_millis for a in assessments])
    typical = np.array(
        [np.nan if a.typical_millis is None else a.typical_millis for a in assessments]
    )
    below = [a.status is BaselineStatus.BELOW_NORMAL for a in assessments]
    learning_end = next(
        a.date for a in assessments if a.status is not BaselineStatus.BASELINE_LEARNING
    )

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=150)

    half_day = timedelta(hours=12)
    ax.axvspan(dates[0] - half_day, learning_end - half_day, color=LEARNING_FILL, lw=0)
    ax.text(
        dates[0] - timedelta(hours=6),
        66,
        "Learning your\nbaseline\n(7 nights)",
        ha="left",
        color=SECONDARY_INK,
        fontsize=8.5,
    )

    ax.fill_between(
        dates, lower, upper, step="mid", color=RANGE_FILL, lw=0, label="Your normal range"
    )
    ax.step(dates, typical, where="mid", color=TYPICAL, lw=1, ls=(0, (4, 3)), label="Typical")
    ax.plot(dates, rmssd, color=SERIES, lw=2, marker="o", ms=4, label="Overnight RMSSD")
    ax.plot(
        [d for d, b in zip(dates, below, strict=True) if b],
        rmssd[below],
        ls="none",
        marker="v",
        ms=9,
        color=BELOW,
        markeredgecolor="white",
        markeredgewidth=1.5,
        label="Below your normal",
    )

    sick_start = dates[SICK_NIGHTS.start]
    ax.annotate(
        "5 nights ~30 % lower\n(as during an illness)",
        xy=(sick_start + timedelta(days=2), np.nanmin(rmssd[list(SICK_NIGHTS)])),
        xytext=(sick_start - timedelta(days=15), 27),
        color=INK,
        fontsize=8.5,
        arrowprops={"arrowstyle": "-", "color": SECONDARY_INK, "lw": 0.8},
    )
    missing_date = dates[sorted(MISSING_NIGHTS)[1]]
    ax.annotate(
        "gap: night not measured",
        xy=(missing_date, 49),
        xytext=(missing_date - timedelta(days=4), 66),
        color=SECONDARY_INK,
        fontsize=8.5,
        arrowprops={"arrowstyle": "-", "color": SECONDARY_INK, "lw": 0.8},
    )

    ax.set_title(
        "Was last night normal for you?",
        loc="left",
        color=INK,
        fontsize=13,
        fontweight="bold",
        pad=22,
    )
    ax.text(
        0,
        1.02,
        "Synthetic data: 60 simulated nights, analysed by the library's baseline algorithm",
        transform=ax.transAxes,
        color=SECONDARY_INK,
        fontsize=9,
    )
    ax.set_ylabel("RMSSD (ms)", color=SECONDARY_INK)
    ax.set_ylim(20, 72)
    ax.set_xlim(dates[0] - half_day, dates[-1] + half_day)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.SU))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=SECONDARY_INK, length=0)
    ax.legend(loc="upper left", ncols=4, frameon=False, fontsize=8.5, bbox_to_anchor=(0, -0.08))

    fig.tight_layout()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, facecolor="white")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
