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
