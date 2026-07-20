# igaming-player-analytics

Синтетичний датасет гравців онлайн-казино для аналітики LTV/retention/churn.

## Проблема

Онлайн-казино хоче розуміти:
- скільки реально коштує залучення гравця по каналах (частина каналів "сміттєва" —
  дає багато реєстрацій, але майже без депозитів);
- хто дає виручку (VIP — 5% гравців, 70%+ депозитів) і як їх утримати;
- коли і чому гравець відтікає (churn) — після великого програшу чи після
  тривалого періоду без активності — щоб вчасно реагувати (retention-кампанії, бонуси).

## Стек

- Python (uv, pandas, numpy, faker) — генерація синтетичних даних
- DuckDB — сховище (`warehouse/igaming.duckdb`)
- dbt-duckdb — staging-шар, тести якості даних

## Структура

- `data/` — згенеровані CSV (players, acquisition_channels, registrations, deposits, bets, sessions, withdrawals, games, devices)
- `scripts/generate_data.py` — генератор синтетичних даних
- `scripts/load_duckdb.py` — завантажує CSV у DuckDB
- `warehouse/igaming.duckdb` — DuckDB зі завантаженими сирими та staging-таблицями
- `dbt/` — dbt-проєкт (`dbt-duckdb` адаптер)
  - `models/staging/sources.yml` — опис сирих джерел
  - `models/staging/stg_*.sql` — staging-моделі (перейменування, типи, без бізнес-логіки)
  - `models/staging/schema.yml` — тести якості (not_null, unique, accepted_values, relationships)
  - `models/intermediate/` — проміжні агрегації (player x день, player x гра), без бізнес-рішень
  - `models/marts/` — фінальні таблиці для аналітики:
    - `fct_player_ltv` — 1 рядок на гравця: депозити/виведення/net_revenue/GGR/days_active
    - `mart_cohort_retention` — cohort_month x months_since_signup, retention-таблиця
    - `mart_rfm` — Recency/Frequency/Monetary + текстовий сегмент (Champions/Loyal/At Risk/Lost/Other)
  - `tests/` — singular-тести (санітарні перевірки: суми/days_active не від'ємні)
  - `analysis/` — 4 SQL-аналізи (Pareto виручки, retention по каналу, RFM-розподіл, precursors churn)

## Ключові знахідки

- **Pareto виручки**: топ-10% гравців дають **89.7%** net_revenue; VIP-сегмент (5% гравців) — **69%**.
- **Retention по каналу**: organic/high-quality affiliate канали утримують ~82% гравців 5+ активних днів,
  тоді як "сміттєві" paid-канали (Facebook Ads, Push Notifications) — лише ~12%. Дешеві реєстрації
  не конвертуються в цінних гравців.
- **RFM**: сегмент Champions (31.7% гравців) дає 75.3% сумарної виручки.
- **Що передує churn**: гравці, що відтекли, мають в останні 14 днів перед зникненням **не менше**
  ставок/сум, ніж активні гравці за свої останні 14 днів — тобто відтік тут не поступове згасання,
  а різкий вихід одразу після великого програшу (так і закладено в генераторі даних).

## Запуск

```bash
# 1. згенерувати дані і завантажити в DuckDB
uv sync
uv run scripts/generate_data.py
uv run scripts/load_duckdb.py

# 2. прогнати dbt (staging-моделі + тести)
cd dbt
uv run --project .. dbt build --profiles-dir .
```
