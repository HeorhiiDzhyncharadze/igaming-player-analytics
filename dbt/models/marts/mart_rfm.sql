-- Грануляція: 1 рядок на гравця. RFM-сегментація:
--   Recency  = днів з останньої ставки до "сьогодні"
--   Frequency = days_active (скільки різних днів гравець був активний)
--   Monetary  = net_revenue (deposits - withdrawals)
--
-- "Сьогодні" тут = максимальна дата ставки в датасеті (reference_date), бо дані
-- історичні й синтетичні — реального "зараз" немає, беремо останню відому точку.
--
-- Гравці без жодної ставки (last_bet_date is null — тільки зареєструвались,
-- депозиту/ставок не було) отримують recency = sentinel (свідомо більший за
-- будь-яке реальне значення), щоб NTILE стабільно поклав їх у гіршу (найменш
-- недавню) чверть — без null'ів, які інакше плутають сортування.
--
-- R/F/M рахуємо через NTILE(5): ділимо гравців на 5 рівних груп за кожною
-- метрикою. Для R інвертуємо напрямок (6 - ntile), бо менший recency_days
-- (грав недавно) має давати вищий, "кращий" r_score.
--
-- Пороги сегментів (моє рішення, не є галузевим стандартом):
--   Champions — недавно грав (r>=4), часто (f>=4), багато приніс (m>=4)
--   Loyal     — часто грає (f>=4) і ще відносно недавно (r>=3), незалежно від суми —
--               це "костяк" бази, навіть якщо не найбагатші
--   At Risk   — давно не грав (r<=2), але раніше був цінним чи активним (f>=3 або m>=3) —
--               кандидат на retention-кампанію, бо є що втрачати
--   Lost      — давно не грав і був малоцінним/малоактивним (r<=2, f<=2, m<=2)
--   Other     — всі проміжні випадки, які не підпадають під жодне чітке правило

with reference_date as (
    select max(bet_date) as ref_date
    from {{ ref('stg_bets') }}
),

max_possible_recency as (
    select date_diff('day', min(p.signup_date), max(r.ref_date)) + 1 as sentinel_days
    from {{ ref('stg_players') }} p
    cross join reference_date r
),

player_metrics as (
    select
        l.player_id,
        l.days_active as frequency,
        l.net_revenue as monetary,
        case
            when l.last_bet_date is null then m.sentinel_days
            else date_diff('day', l.last_bet_date, r.ref_date)
        end as recency_days
    from {{ ref('fct_player_ltv') }} l
    cross join reference_date r
    cross join max_possible_recency m
),

scored as (
    select
        player_id,
        recency_days,
        frequency,
        monetary,
        6 - ntile(5) over (order by recency_days asc) as r_score,
        ntile(5) over (order by frequency asc) as f_score,
        ntile(5) over (order by monetary asc) as m_score
    from player_metrics
)

select
    player_id,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    case
        when r_score >= 4 and f_score >= 4 and m_score >= 4 then 'Champions'
        when f_score >= 4 and r_score >= 3 then 'Loyal'
        when r_score <= 2 and (f_score >= 3 or m_score >= 3) then 'At Risk'
        when r_score <= 2 and f_score <= 2 and m_score <= 2 then 'Lost'
        else 'Other'
    end as rfm_segment
from scored
