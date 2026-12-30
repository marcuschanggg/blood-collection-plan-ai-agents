"""Build data/processed/blood.duckdb with three tables: donations, calendar, festivals."""
import pathlib

import duckdb
import holidays
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "blood_donations_state.csv"
DB = ROOT / "data" / "processed" / "blood.duckdb"
YEARS = range(2015, 2028)

# --- Festival dates: one row per year -------------------------------------
# Johor (01) is used because it lists the start of Ramadan as a holiday.
johor = holidays.country_holidays("MY", subdiv="01", years=YEARS, language="en_US")


def first_date(year, name):
    """First date in a year whose holiday name is exactly `name`."""
    for day, label in sorted(johor.items()):
        if day.year == year and name in label.split("; "):
            return day
    raise ValueError(f"{name} not found for {year}")


festivals = pd.DataFrame(
    {
        "year": y,
        "cny_start": first_date(y, "Chinese New Year"),
        "ramadan_start": first_date(y, "Beginning of Ramadan"),
        "raya_start": first_date(y, "Eid al-Fitr"),
    }
    for y in YEARS
)
for col in ["cny_start", "ramadan_start", "raya_start"]:
    festivals[col] = pd.to_datetime(festivals[col])

# --- Calendar: one row per day --------------------------------------------
calendar = pd.DataFrame({"date": pd.date_range("2015-01-01", "2027-12-31")})
calendar["year"] = calendar.date.dt.year
calendar["weekday"] = calendar.date.dt.day_name()
calendar["weekday_no"] = calendar.date.dt.dayofweek + 1  # Monday = 1
national = holidays.country_holidays("MY", years=YEARS, language="en_US")
calendar["is_public_holiday"] = calendar.date.dt.date.map(lambda d: d in national)
calendar = calendar.merge(festivals, on="year")
calendar["is_ramadan"] = (calendar.date >= calendar.ramadan_start) & (calendar.date < calendar.raya_start)
for name in ["raya", "cny"]:
    days = (calendar.date - calendar[f"{name}_start"]).dt.days
    calendar[f"is_{name}_week"] = days.between(0, 6)
# Same COVID-19 period that Bila Derma excludes, so results can be compared.
calendar["is_covid"] = calendar.date.between("2020-03-16", "2021-10-31")
calendar = calendar.drop(columns=["cny_start", "ramadan_start", "raya_start"])

# --- Load everything into DuckDB ------------------------------------------
DB.parent.mkdir(parents=True, exist_ok=True)
with duckdb.connect(str(DB)) as con:
    con.execute("CREATE OR REPLACE TABLE festivals AS SELECT * REPLACE (cny_start::DATE AS cny_start, ramadan_start::DATE AS ramadan_start, raya_start::DATE AS raya_start) FROM festivals")
    con.execute("CREATE OR REPLACE TABLE calendar AS SELECT * REPLACE (date::DATE AS date) FROM calendar")
    # The publisher advises treating the Klang Valley as one area, because Kuala
    # Lumpur's figures include Putrajaya and mobile drives around Selangor.
    con.execute(
        """
        CREATE OR REPLACE TABLE donations AS
        SELECT date::DATE AS date,
               state,
               CASE WHEN state IN ('Selangor', 'W.P. Kuala Lumpur')
                    THEN 'Klang Valley' ELSE state END AS region,
               blood_type,
               donations::INTEGER AS donations
        FROM read_csv(?, header = true)
        """,
        [str(RAW)],
    )
    for table in ["donations", "calendar", "festivals"]:
        print(table, con.execute(f"SELECT count(*) FROM {table}").fetchone()[0], "rows")
