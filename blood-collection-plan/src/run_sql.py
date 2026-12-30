"""Run a SQL file and print the result.  Example: python src/run_sql.py sql/01_national_fall.sql"""
import pathlib
import sys

import duckdb

if len(sys.argv) != 2:
    raise SystemExit(__doc__)
DB = pathlib.Path(__file__).resolve().parents[1] / "data" / "processed" / "blood.duckdb"
sql = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
with duckdb.connect(str(DB), read_only=True) as con:
    result = con.execute(sql)
    if result is None or result.description is None:
        raise SystemExit("This file has no query in it yet.")
    print(result.df().to_string(index=False))
