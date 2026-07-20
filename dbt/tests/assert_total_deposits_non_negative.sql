-- Санітарна перевірка: сума депозитів не може бути від'ємною. Тест PASS, якщо запит повертає 0 рядків.
select *
from {{ ref('fct_player_ltv') }}
where total_deposits < 0
