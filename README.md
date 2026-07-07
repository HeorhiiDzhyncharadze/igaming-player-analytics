# igaming-player-analytics

Синтетичний датасет гравців онлайн-казино для аналітики (acquisition → deposits → bets → retention/churn).

## Структура

- `data/` — згенеровані CSV (players, acquisition_channels, registrations, deposits, bets, sessions, withdrawals, games, devices)
- `scripts/generate_data.py` — генератор синтетичних даних
- `warehouse/igaming.duckdb` — DuckDB зі завантаженими таблицями
- `dbt/` — заготовка під dbt-моделі (поки порожня)

## Запуск

```bash
uv sync
uv run scripts/generate_data.py
```
