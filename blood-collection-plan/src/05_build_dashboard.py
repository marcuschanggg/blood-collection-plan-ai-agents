"""Build dashboard/index.html: one file that opens in any browser. Run after 04_drive_plan.py."""
import json
import pathlib

import duckdb
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
forecast = pd.read_csv(ROOT / "forecast/ramadan_2027_forecast.csv")

QUERY = """
    WITH daily AS (
        SELECT date, sum(donations) AS donations FROM donations WHERE blood_type = 'all' GROUP BY date
    ),
    labelled AS (
        SELECT f.year, c.weekday, c.weekday_no,
               CASE WHEN d.date <  f.ramadan_start - 28 THEN d.donations END AS normal,
               CASE WHEN d.date >= f.ramadan_start      THEN d.donations END AS ramadan
        FROM daily d
        JOIN festivals f ON d.date >= f.ramadan_start - 84 AND d.date < f.ramadan_start + 28
        JOIN calendar c ON c.date = d.date
        WHERE f.year BETWEEN 2022 AND 2026
    )
"""
with duckdb.connect(str(ROOT / "data/processed/blood.duckdb"), read_only=True) as con:
    years = con.execute(QUERY + "SELECT year, avg(normal) AS normal, avg(ramadan) AS ramadan FROM labelled GROUP BY year ORDER BY year").df()
    weekdays = con.execute(QUERY + """
        SELECT weekday, avg(normal) AS normal, avg(ramadan) AS ramadan, avg(normal) - avg(ramadan) AS lost
        FROM labelled GROUP BY weekday, weekday_no ORDER BY weekday_no""").df()

years.loc[len(years)] = [2027, forecast.normal_per_day.sum(), forecast.forecast_per_day.sum()]
years["year"] = years.year.astype(int)
regions = forecast.rename(columns={"normal_per_day": "normal", "forecast_per_day": "forecast", "gap_per_day": "gap"})
data = {
    "data_up_to": str(forecast.data_up_to[0]), "status": forecast.status[0],
    "regions": regions[["region", "normal", "forecast", "gap"]].to_dict("records"),
    "years": years.round(1).to_dict("records"), "weekdays": weekdays.round(1).to_dict("records"),
}
page = (ROOT / "src/dashboard_template.html").read_text(encoding="utf-8")
(ROOT / "dashboard").mkdir(exist_ok=True)
rendered = page.replace("/*DATA*/", json.dumps(data))
for output in (ROOT / "dashboard/index.html", ROOT.parent / "index.html"):
    output.write_text(rendered, encoding="utf-8")
print("Saved dashboard/index.html and ../index.html")
