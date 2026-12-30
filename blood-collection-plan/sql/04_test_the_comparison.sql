-- Question: does the answer change if we compare Ramadan with a different period?
-- Why it matters: donation drives just before Ramadan may raise the 'before' figure,
-- and Chinese New Year may lower it.

WITH daily AS (              -- one row per day for the whole country
    SELECT date, sum(donations) AS donations
    FROM donations
    WHERE blood_type = 'all'
    GROUP BY date
),
labelled AS (                -- number each day: 0 = first day of Ramadan, -1 = the day before
    SELECT f.year,
           d.donations,
           c.is_cny_week,
           date_diff('day', f.ramadan_start, d.date) AS day_no
    FROM daily d
    JOIN festivals f
      ON d.date >= f.ramadan_start - 84
     AND d.date <  f.ramadan_start + 28
    JOIN calendar c
      ON d.date = c.date
    WHERE f.year BETWEEN 2022 AND 2026
),
averages AS (                -- one row per year, with each average we need
    SELECT year,
           avg(CASE WHEN day_no >= 0 THEN donations END)                  AS ramadan,
           avg(CASE WHEN day_no BETWEEN -56 AND -1 THEN donations END)    AS before_8wk,
           avg(CASE WHEN day_no BETWEEN -84 AND -29 THEN donations END)   AS before_early,
           avg(CASE WHEN day_no >= 0 AND NOT is_cny_week THEN donations END)               AS ramadan_no_cny,
           avg(CASE WHEN day_no BETWEEN -56 AND -1 AND NOT is_cny_week THEN donations END) AS before_no_cny
    FROM labelled
    GROUP BY year
)
SELECT year,
       round(100 * (ramadan / before_8wk - 1), 1)           AS original_pct,
       round(100 * (ramadan / before_early - 1), 1)         AS skip_last_4wk_pct,
       round(100 * (ramadan_no_cny / before_no_cny - 1), 1) AS no_cny_pct,
       round(before_8wk - ramadan)                          AS original_lost_per_day,
       round(before_early - ramadan)                        AS skip_last_4wk_lost_per_day
FROM averages
ORDER BY year;

-- CONCLUSION
-- Donations fall every Ramadan whichever comparison is used, but the size changes a lot:
--   about 390 fewer a day against the 8 weeks before, but about 214 against days 84 to 29 before.
-- Donations run about 23% higher in the last 4 weeks before Ramadan, possibly because of
-- extra drives, so the original comparison makes the fall look bigger.
-- I use days 84 to 29 as "normal" and report the original as the upper estimate.
-- Leaving out Chinese New Year week changes little in 2022-2025. In 2026 it cuts the fall
-- from 20% to 14%, because the holiday overlapped with the start of Ramadan.
-- The same overlap is expected in 2027.

