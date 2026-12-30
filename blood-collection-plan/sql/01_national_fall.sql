-- WORKED EXAMPLE
-- Question: how far do national donations fall in Ramadan each year?
-- Method:   first 28 days of Ramadan compared with the 56 days before it.
--           Both are whole weeks, so each weekday counts equally. This matters
--           because Sundays collect far more than Mondays.

WITH daily AS (              -- one row per day for the whole country
    SELECT date, sum(donations) AS donations
    FROM donations
    WHERE blood_type = 'all'  -- 'all' is already the total, so never add it to a, b, ab and o
    GROUP BY date
),
labelled AS (                -- label each day as 'before' or 'ramadan'
    SELECT f.year,
           d.donations,
           CASE WHEN d.date < f.ramadan_start THEN 'before' ELSE 'ramadan' END AS period
    FROM daily d
    JOIN festivals f
      ON d.date >= f.ramadan_start - 56
     AND d.date <  f.ramadan_start + 28
    WHERE f.year BETWEEN 2022 AND 2026   -- leaves out the COVID-19 years
)
SELECT year,
       -- CASE keeps only the matching days; avg() ignores the rest because they are NULL
       round(avg(CASE WHEN period = 'before'  THEN donations END)) AS before_per_day,
       round(avg(CASE WHEN period = 'ramadan' THEN donations END)) AS ramadan_per_day,
       round(100 * (avg(CASE WHEN period = 'ramadan' THEN donations END)
                  / avg(CASE WHEN period = 'before'  THEN donations END) - 1), 1) AS change_pct
FROM labelled
GROUP BY year
ORDER BY year;
