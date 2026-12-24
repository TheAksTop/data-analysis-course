-- Идентичная группировка, что и в pandas. Сумма — USD.
-- Пропущенный доход не исключаем: вопрос не про доход.
WITH selected AS (
    SELECT
        source_row,
        CASE
            WHEN loan_amount <= 250000 THEN 1
            WHEN loan_amount <= 500000 THEN 2
            WHEN loan_amount <= 750000 THEN 3
            ELSE 4
        END AS amount_group_id,
        CASE WHEN action_taken = 3 THEN 1 ELSE 0 END AS denied
    FROM decisions
    WHERE activity_year = 2023
      AND county_code = '11001'
      AND action_taken IN (1, 2, 3)
      AND loan_amount > 0
)
SELECT
    amount_group_id,
    COUNT(*) AS n,
    SUM(denied) AS denied,
    100.0 * SUM(denied) / COUNT(*) AS denial_pct
FROM selected
GROUP BY amount_group_id
ORDER BY amount_group_id;
