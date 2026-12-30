"""Turn the forecast into a drive plan: where, when and how many. Run after the forecast notebook."""
import math
import pathlib

import duckdb
import matplotlib.pyplot as plt
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAMADAN_DAYS = 28
PLAN_SIZES = [10, 20, 30]
# Donations per drive, from the National Blood Centre organiser guideline (January 2025):
# 30 = minimum for a donation bus, 50 and 100 = target range for a mobile drive
DRIVE_SIZES = {"low": 30, "middle": 50, "high": 100}


def share_out(gaps, drives):
    """Share whole drives in proportion to each gap. Leftover drives go to the largest remainders."""
    gaps = gaps.clip(lower=0)               # a region expected to rise gets none
    exact = drives * gaps / gaps.sum()
    whole = exact.apply(math.floor)
    order = (exact - whole).sort_values(ascending=False, kind="stable").index
    whole[order[: drives - whole.sum()]] += 1
    return whole.astype(int)


forecast = pd.read_csv(ROOT / "forecast/ramadan_2027_forecast.csv").set_index("region")
plan = forecast[["gap_per_day"]].copy()
plan["gap_28_days"] = (plan.gap_per_day * RAMADAN_DAYS).round().astype(int)
for size in PLAN_SIZES:
    plan[f"drives_{size}"] = share_out(plan.gap_per_day, size)

# Does the split change if a different forecast is used? Try the two halves of the chosen method.
with duckdb.connect(str(ROOT / "data/processed/blood.duckdb"), read_only=True) as con:
    history = con.execute("""
        WITH daily AS (
            SELECT date, region, sum(donations) AS donations
            FROM donations WHERE blood_type = 'all' GROUP BY ALL
        )
        SELECT f.year, d.region,
               avg(CASE WHEN d.date <  f.ramadan_start - 28 THEN donations END) AS normal,
               avg(CASE WHEN d.date >= f.ramadan_start      THEN donations END) AS actual
        FROM daily d JOIN festivals f
          ON d.date >= f.ramadan_start - 84 AND d.date < f.ramadan_start + 28
        WHERE f.year BETWEEN 2022 AND 2026
        GROUP BY ALL
    """).df()
history["ratio"] = history.actual / history.normal
normal = forecast.normal_per_day
simple = normal * (1 - history.groupby("region").ratio.mean())
last = normal - history[history.year == 2026].set_index("region").actual
plan["drives_20_simple_rule"] = share_out(simple.reindex(plan.index), 20)
plan["drives_20_last_ramadan"] = share_out(last.reindex(plan.index), 20)
plan.to_csv(ROOT / "plan/drive_plan_by_region.csv")

total_gap = RAMADAN_DAYS * forecast.gap_per_day.sum()
coverage = pd.DataFrame([
    {"drive_size": name, "donations_per_drive": size, "drives": drives,
     "donations": drives * size, "share_of_gap_pct": round(100 * drives * size / total_gap, 1),
     "drives_to_close_gap": math.ceil(total_gap / size)}
    for name, size in DRIVE_SIZES.items() for drives in PLAN_SIZES
])
coverage.to_csv(ROOT / "plan/gap_coverage.csv", index=False)

# --- Chart: the 20-drive split ---
BLUE, INK, MUTED = "#257de0", "#191919", "#666666"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
                     "text.color": INK, "xtick.color": MUTED, "ytick.color": INK})
bars = plan[plan.drives_20 > 0].drives_20[::-1]
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.barh(bars.index, bars, height=0.55, color=BLUE)
for region, value in bars.items():
    ax.annotate(str(value), (value, region), xytext=(6, 0), textcoords="offset points", va="center")
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
ax.set_xticks([])
fig.suptitle(f"{bars.iloc[-1]} of 20 extra drives should go to {bars.index[-1]}", x=0.02, ha="left", fontweight="bold")
fig.text(0.02, 0.885, "Extra drives by region, shared in proportion to the forecast gap. Provisional.", color=MUTED)
fig.tight_layout(rect=(0, 0, 1, 0.9))
fig.savefig(ROOT / "plan/drives_by_region.png", dpi=160, facecolor="white")

print(f"Gap over {RAMADAN_DAYS} days: {total_gap:,.0f} donations\n")
print(plan.to_string(), "\n")
print(coverage.to_string(index=False))
