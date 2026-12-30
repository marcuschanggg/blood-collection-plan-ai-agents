-- Question: on which weekdays does the Ramadan fall hit hardest?
WITH daily AS (              -- one row per day for the whole country
    SELECT date, sum(donations) AS donations
    FROM donations
    WHERE blood_type = 'all'  -- 'all' is already the total, so never add it to a, b, ab and o
    GROUP BY date
),
labelled AS (                -- label each day as 'before' or 'ramadan'
    SELECT f.year,
           d.donations,
           c.weekday,
           c.weekday_no,
           CASE WHEN d.date <  f.ramadan_start - 28 THEN 'before'
                WHEN d.date >= f.ramadan_start      THEN 'ramadan'
                ELSE 'skipped' END AS period   -- last 4 weeks before Ramadan run high (see 04)
    FROM daily d
    JOIN festivals f
      ON d.date >= f.ramadan_start - 84
     AND d.date <  f.ramadan_start + 28
    JOIN calendar c
      ON d.date = c.date
    WHERE f.year BETWEEN 2022 AND 2026   -- leaves out the COVID-19 years
)
SELECT weekday,
       round(avg(CASE WHEN period = 'before'  THEN donations END)) AS before_per_day,
       round(avg(CASE WHEN period = 'ramadan' THEN donations END)) AS ramadan_per_day,
       round(100 * (avg(CASE WHEN period = 'ramadan'        THEN donations END)
                  / avg(CASE WHEN period = 'before'  THEN donations END) - 1), 1) AS change_pct,
       round(avg(CASE WHEN period = 'before'  THEN donations END)
           - avg(CASE WHEN period = 'ramadan' THEN donations END), 1) AS lost_per_day
FROM labelled
GROUP BY weekday, weekday_no
ORDER BY weekday_no;

-- RECOMMENDATION: which days should get extra drives
--
-- Tuesday to Thursday evenings.
--   These days make up 71% of the loss on days that fall, and Thursday falls the most (-33%).
--   I assume fasting makes daytime donation harder, so these drives would run after the
--   breaking of fast.
--
-- Saturday: promote drives that are already booked.
--   Saturday loses about 261 donations a day but still collects about 1,600. New weekend
--   drives need three months' notice, so it is too late to add them for Ramadan 2027.
--
-- No extra drives: Sunday and Friday, which do not fall, and Monday, which loses less
--   than the other days that fall.
--
-- Limits: the data shows when donations fall, not why. It does not show the time of day
-- or turnout per drive. Kedah, Kelantan and Terengganu have a Friday-Saturday weekend,
-- so their best days may differ from the national pattern.
