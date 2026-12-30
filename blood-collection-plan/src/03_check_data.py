"""Check the database for gaps and errors. Exits with an error if a check fails."""
import pathlib

import duckdb

DB = pathlib.Path(__file__).resolve().parents[1] / "data" / "processed" / "blood.duckdb"
con = duckdb.connect(str(DB), read_only=True)

# Each query counts problems, so 0 is a pass.
CHECKS = {
    "Missing values": "SELECT count(*) FROM donations WHERE date IS NULL OR state IS NULL OR blood_type IS NULL OR donations IS NULL",
    "Negative donations": "SELECT count(*) FROM donations WHERE donations < 0",
    "Repeated rows": "SELECT count(*) FROM (SELECT 1 FROM donations GROUP BY date, state, blood_type HAVING count(*) > 1)",
    "Missing date/state/blood type rows": """
        SELECT (SELECT max(date) - min(date) + 1 FROM donations)
             * (SELECT count(DISTINCT state) FROM donations)
             * (SELECT count(DISTINCT blood_type) FROM donations)
             - (SELECT count(*) FROM donations)""",
    "Unexpected number of states (should be 13)": "SELECT abs(count(DISTINCT state) - 13) FROM donations",
    "Festivals out of order": "SELECT count(*) FROM festivals WHERE raya_start - ramadan_start NOT BETWEEN 29 AND 30",
}
failed = 0
for name, sql in CHECKS.items():
    problems = con.execute(sql).fetchone()[0]
    failed += problems != 0
    print(f"{'PASS' if problems == 0 else 'FAIL'}  {name}: {problems}")

print("\nThings to know (not errors)")
first, last = con.execute("SELECT min(date), max(date) FROM donations").fetchone()
print(f"- Data runs from {first} to {last}")
gap_rows, gap_size, total = con.execute(
    """
    WITH d AS (
        SELECT sum(donations) FILTER (blood_type = 'all') AS all_types,
               sum(donations) FILTER (blood_type <> 'all') AS by_type
        FROM donations WHERE date >= '2022-01-01' GROUP BY date, state)
    SELECT count(*) FILTER (all_types <> by_type), sum(abs(all_types - by_type)), sum(all_types) FROM d
    """
).fetchone()
print(f"- Blood types do not add up to the total on {gap_rows} state-days since 2022 ({gap_size / total:.2%} of donations)")
print("- Days with zero donations since 2022, by state:")
print(con.execute(
    """SELECT state, count(*) AS zero_days FROM donations
       WHERE blood_type = 'all' AND donations = 0 AND date >= '2022-01-01'
       GROUP BY state ORDER BY zero_days DESC"""
).df().to_string(index=False))
print("- Lowest national days since 2022:")
print(con.execute(
    """SELECT date, sum(donations)::INT AS donations FROM donations
       WHERE blood_type = 'all' AND date >= '2022-01-01' GROUP BY date ORDER BY donations LIMIT 8"""
).df().to_string(index=False))
raise SystemExit(1 if failed else 0)
