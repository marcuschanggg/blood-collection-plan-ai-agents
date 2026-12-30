"""Download the official state-level blood donation data and record when it was taken."""
import datetime as dt
import json
import pathlib
import urllib.request

URL = "https://storage.data.gov.my/healthcare/blood_donations_state.csv"
RAW = pathlib.Path(__file__).resolve().parents[1] / "data" / "raw"

target = RAW / "blood_donations_state.csv"
temp = target.with_suffix(".tmp")
RAW.mkdir(parents=True, exist_ok=True)

# Download to a temporary file first, so a failed download never damages good data.
with urllib.request.urlopen(URL, timeout=60) as response:
    temp.write_bytes(response.read())
header = temp.open(encoding="utf-8").readline().strip()
if header != "date,state,blood_type,donations":
    raise SystemExit(f"Unexpected columns: {header}")
temp.replace(target)

info = {"url": URL, "downloaded_at": dt.datetime.now().isoformat(timespec="seconds")}
(RAW / "download_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
print(f"Saved {target.name} ({target.stat().st_size / 1e6:.1f} MB)")
