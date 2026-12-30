# Ramadan 2027 Blood Collection Plan

**Question:** where and when should extra blood donation drives run to close the expected Ramadan 2027 gap in Malaysia?

**Answer so far:** start with Klang Valley (about 13 of every 20 extra drives), on Tuesday to Thursday evenings. 20 drives would cover only about 16% of the gap, and closing it would take about 126.

- [One-page recommendation](RECOMMENDATION.md)
- [Open the dashboard with a drive planner](https://marcuschanggg.github.io/blood-collection-plan-ai-agents/)
- [How AI was used](HOW_AI_WAS_USED.md)

**Status:** the forecast is provisional and will be finalised on 11 January 2027, before Ramadan starts (8 February 2027, tentative).

## Provisional forecast

![National forecast](forecast/national_forecast.png)

- Donations are expected to fall about **14%**, from 1,602 to 1,378 a day (range 1,289 to 1,420).
- Klang Valley accounts for about 65% of the expected gap.
- 11 methods were tested on Ramadan 2024, 2025 and 2026. The most accurate by region averages two simple methods: last Ramadan's figure, and the normal level reduced by the average past fall. Its error was 6.7% by region and 2.5% nationally.
- By region, it beat ridge regression, random forest, gradient boosting and ARIMA, although the lead over the next simple method was small. For the national total, some other methods were more accurate (best 1.6%).

Full method and tests: [notebooks/01_forecast.ipynb](notebooks/01_forecast.ipynb)

## Run it

Requires Python 3.12. In PowerShell, from this folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

.venv\Scripts\python src\01_download.py
.venv\Scripts\python src\02_build_database.py
.venv\Scripts\python src\03_check_data.py
.venv\Scripts\python src\run_sql.py sql\01_national_fall.sql
```

Then open `notebooks/01_forecast.ipynb`, choose the project's `.venv` as the kernel and select **Run All**. Finally, build the drive plan and dashboard:

```powershell
.venv\Scripts\python src\04_drive_plan.py
.venv\Scripts\python src\05_build_dashboard.py
```

To update everything, start again from the download script. The download always fetches the latest data, so your numbers may differ slightly from the ones shown here.

## The database

`data/processed/blood.duckdb` has three tables:

| Table | One row per | Main columns |
|---|---|---|
| `donations` | date, state and blood type | `date`, `state`, `region`, `blood_type`, `donations` |
| `calendar` | date, 2015-2027 | `weekday`, `weekday_no`, `is_public_holiday`, `is_ramadan`, `is_raya_week`, `is_cny_week`, `is_covid` |
| `festivals` | year, 2015-2027 | `cny_start`, `ramadan_start`, `raya_start` |

- `blood_type = 'all'` is already the total. Never add it to the separate blood types.
- `region` combines Selangor and Kuala Lumpur (which includes Putrajaya) into Klang Valley, as the publisher advises.
- `is_public_holiday` covers national holidays only, not state ones.

## Limits

- The data counts donations, not blood stock, so it cannot show a shortage.
- It counts donations recorded at 22 main sites, which cover about 80% of the national total. Perlis and Labuan are not included.
- 2027 festival dates are expected dates until officially confirmed.

## Sources

- Donations: [Daily Blood Donations by Blood Group & State](https://data.gov.my/data-catalogue/blood_donations_state), National Blood Centre and Ministry of Health Malaysia, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Drive sizes and booking notice: National Blood Centre, [organiser guideline](https://pdn.gov.my/v2/images/penganjur_kempen/GARIS_PANDUAN_PENGANJURAN_KEMPEN_DERMA_DARAH_Jan_2025.pdf), dated January 2025 in its file name (in Malay)
- Festival and holiday dates: Python [`holidays`](https://pypi.org/project/holidays/) package
