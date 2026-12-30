-- Question: which regions lose the most donations in Ramadan?

WITH daily AS (
    SELECT date, region, sum(donations) AS donations
    FROM donations
    WHERE blood_type = 'all'
    GROUP BY date, region
),
labelled AS (
    SELECT f.year,
           d.region,
           d.donations,
           CASE WHEN d.date <  f.ramadan_start - 28 THEN 'before'
                WHEN d.date >= f.ramadan_start      THEN 'ramadan'
                ELSE 'skipped' END AS period   -- last 4 weeks before Ramadan run high (see 04)
    FROM daily d
    JOIN festivals f
      ON d.date >= f.ramadan_start - 84
     AND d.date <  f.ramadan_start + 28
    WHERE f.year BETWEEN 2022 AND 2026
)
SELECT region,
       round(avg(CASE WHEN period = 'before'  THEN donations END)) AS before_per_day,
       round(avg(CASE WHEN period = 'ramadan' THEN donations END)) AS ramadan_per_day,
       round(100 * (avg(CASE WHEN period = 'ramadan' THEN donations END)
                  / avg(CASE WHEN period = 'before'  THEN donations END) - 1), 1) AS change_pct,
       round(avg(CASE WHEN period = 'before'  THEN donations END)
           - avg(CASE WHEN period = 'ramadan' THEN donations END), 1) AS lost_per_day
FROM labelled
GROUP BY region
ORDER BY lost_per_day DESC;

-- WHAT THIS SHOWS
--
-- Klang Valley loses the most: about 120 donations a day, 56% of the national fall.
-- Johor, Kedah, Pulau Pinang and Negeri Sembilan lose 11 to 18 a day each.
-- Kedah (-28%) and Negeri Sembilan (-25%) have the steepest percentage falls.
--
-- These are 2022-2026 averages. The drive plan uses the 2027 forecast instead:
-- see src/04_drive_plan.py and RECOMMENDATION.md.
--
-- Limits: this shows donations, not hospital demand. Smaller regions vary a lot by
-- year: Johor rose 5% in 2026.
