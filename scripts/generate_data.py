"""
Генератор синтетичних даних гравців онлайн-казино.

Кожна функція генерує одну таблицю (dimension або fact) і повертає pandas.DataFrame.
Запуск: `uv run scripts/generate_data.py` — пише CSV у data/ і будує dbt-схему.

Загальна ідея пайплайну (порядок важливий, бо кожен наступний крок
використовує player_id/канали/девайси з попередніх):

  games, devices, acquisition_channels   -> довідники (dimensions), не залежать ні від чого
  players                                -> хто взагалі є, з сегментом (casual/regular/VIP)
  registrations                          -> коли/через який канал/девайс гравець прийшов
  deposits / bets / withdrawals          -> фінансова активність, залежить від сегменту
  sessions                               -> ігрові сесії (для метрик активності/churn)
"""

import numpy as np
import pandas as pd
from faker import Faker

fake = Faker()

# Фіксуємо random seed, щоб дані відтворювались однаково при кожному запуску.
RNG = np.random.default_rng(42)
Faker.seed(42)

N_PLAYERS = 2000
HISTORY_DAYS = 182  # ~6 місяців
END_DATE = pd.Timestamp("2026-07-07")
START_DATE = END_DATE - pd.Timedelta(days=HISTORY_DAYS)

COUNTRIES = ["PL", "DE", "UA", "CZ", "RO", "SK", "GR", "PT", "FI", "NO"]
COUNTRY_CURRENCY = {
    "PL": "PLN", "DE": "EUR", "UA": "UAH", "CZ": "CZK", "RO": "RON",
    "SK": "EUR", "GR": "EUR", "PT": "EUR", "FI": "EUR", "NO": "NOK",
}


def make_games() -> pd.DataFrame:
    """Довідник ігор: слоти складають більшість, тому що в реальних казино
    саме слоти генерують основний об'єм ставок (менші суми, вища частота)."""
    games = [
        ("Book of Ra", "slots"), ("Starburst", "slots"), ("Gonzo's Quest", "slots"),
        ("Sweet Bonanza", "slots"), ("Wolf Gold", "slots"), ("Big Bass Bonanza", "slots"),
        ("Blackjack Classic", "table"), ("European Roulette", "table"),
        ("Texas Hold'em", "table"), ("Live Baccarat", "live"), ("Live Roulette", "live"),
    ]
    return pd.DataFrame(
        [{"game_id": i + 1, "game_name": name, "category": cat} for i, (name, cat) in enumerate(games)]
    )


def make_devices() -> pd.DataFrame:
    """Довідник девайсів. Mobile переважає (типово для iGaming)."""
    devices = [
        ("Android phone", "mobile"), ("iPhone", "mobile"), ("iPad", "tablet"),
        ("Windows desktop", "desktop"), ("Mac desktop", "desktop"),
    ]
    return pd.DataFrame(
        [{"device_id": i + 1, "device_name": name, "device_type": t} for i, (name, t) in enumerate(devices)]
    )


def make_acquisition_channels() -> pd.DataFrame:
    """Канали залучення. quality визначає у наступних кроках, скільки з
    зареєстрованих через канал взагалі зроблять депозит — два канали
    навмисно "сміттєві" (багато реєстрацій, мало конверсії)."""
    channels = [
        (1, "Organic Search", "organic", "high"),
        (2, "Direct", "organic", "high"),
        (3, "Google Ads", "paid", "medium"),
        (4, "Facebook Ads", "paid", "low"),       # сміттєвий: багато кліків, мало конверсії
        (5, "Affiliate - TopCasinoList", "affiliate", "high"),
        (6, "Affiliate - BonusHunters", "affiliate", "medium"),
        (7, "Push Notification Network", "paid", "low"),  # сміттєвий
    ]
    return pd.DataFrame(
        channels, columns=["channel_id", "channel_name", "channel_type", "quality"]
    )


# частка зареєстрованих через канал, яка НАЙКРАЩЕ конвертується в депозит (решта лишається "мертвими" акаунтами)
QUALITY_TO_DEPOSIT_RATE = {"high": 0.85, "medium": 0.55, "low": 0.15}


def make_players(channels: pd.DataFrame) -> pd.DataFrame:
    """Базовий довідник гравців: сегмент (casual/regular/VIP), країна/валюта,
    дата реєстрації (signup_date). Сегмент визначає ВСЮ подальшу поведінку
    гравця (частоту депозитів, розмір ставок, ризик відтоку).
    """
    segments = RNG.choice(
        ["casual", "regular", "VIP"], size=N_PLAYERS, p=[0.70, 0.25, 0.05]
    )
    countries = RNG.choice(COUNTRIES, size=N_PLAYERS)

    # signup_date рівномірно розкидані по всій історії, окрім останніх 3 днів
    # (щоб у щойно зареєстрованих встиг накопичитись хоч якийсь депозит/ставки)
    signup_offsets = RNG.integers(0, HISTORY_DAYS - 3, size=N_PLAYERS)
    signup_dates = [START_DATE + pd.Timedelta(days=int(d)) for d in signup_offsets]

    players = pd.DataFrame({
        "player_id": np.arange(1, N_PLAYERS + 1),
        "signup_date": signup_dates,
        "segment": segments,
        "country": countries,
    })
    players["currency"] = players["country"].map(COUNTRY_CURRENCY)
    return players


def make_registrations(players: pd.DataFrame, channels: pd.DataFrame, devices: pd.DataFrame) -> pd.DataFrame:
    """Подія реєстрації: через який канал і девайс прийшов гравець.
    "Сміттєві" канали (quality=low) отримують непропорційно багато реєстрацій
    відносно свого внеску в депозити — саме так це виглядає у реальних звітах
    маркетингу, коли платний канал накручує трафік, який не платить.
    """
    # ваги каналів: low-quality канали навмисно отримують більшу вагу реєстрацій
    weight_by_quality = {"high": 1.0, "medium": 1.3, "low": 2.2}
    weights = channels["quality"].map(weight_by_quality).to_numpy()
    weights = weights / weights.sum()

    channel_ids = RNG.choice(channels["channel_id"], size=len(players), p=weights)
    device_ids = RNG.choice(devices["device_id"], size=len(players))

    return pd.DataFrame({
        "player_id": players["player_id"],
        "date": players["signup_date"],
        "channel_id": channel_ids,
        "device_id": device_ids,
    })


def _will_deposit(players: pd.DataFrame, registrations: pd.DataFrame, channels: pd.DataFrame) -> np.ndarray:
    """Допоміжна функція: для кожного гравця вирішує, чи він взагалі колись
    зробить депозит. Ймовірність залежить від якості каналу залучення —
    це і є механізм "сміттєвий канал = багато реєстрацій, мало депозитів".
    """
    reg_by_player = registrations.set_index("player_id")
    channel_quality = channels.set_index("channel_id")["quality"]
    quality_per_player = reg_by_player.loc[players["player_id"], "channel_id"].map(channel_quality)
    deposit_prob = quality_per_player.map(QUALITY_TO_DEPOSIT_RATE).to_numpy()
    return RNG.random(len(players)) < deposit_prob


# базові параметри розміру/частоти депозитів по сегменту (валюта умовно "EUR-еквівалент")
SEGMENT_DEPOSIT_PARAMS = {
    "casual": {"mean_amount": 25, "deposits_per_month": 1.5},
    "regular": {"mean_amount": 80, "deposits_per_month": 4},
    "VIP": {"mean_amount": 600, "deposits_per_month": 10},
}
PAYMENT_METHODS = ["card", "bank_transfer", "e-wallet", "crypto"]


def make_deposits(players: pd.DataFrame, registrations: pd.DataFrame, channels: pd.DataFrame) -> pd.DataFrame:
    """Депозити. VIP (5% гравців) роблять набагато більші й частіші депозити,
    тому в грошовому вимірі саме вони дають left ~50%+ виручки, хоча їх мало.
    Гравці з low-quality каналу можуть взагалі не мати жодного депозиту.
    """
    deposits_will_happen = _will_deposit(players, registrations, channels)
    rows = []
    deposit_id = 1

    for _, player in players[deposits_will_happen].iterrows():
        params = SEGMENT_DEPOSIT_PARAMS[player["segment"]]
        active_days = (END_DATE - player["signup_date"]).days
        active_months = max(active_days / 30, 0.1)
        n_deposits = RNG.poisson(params["deposits_per_month"] * active_months)
        n_deposits = max(n_deposits, 1)  # хтось депозитить — мінімум 1 подія

        for _ in range(n_deposits):
            offset = RNG.integers(0, max(active_days, 1))
            date = player["signup_date"] + pd.Timedelta(days=int(offset))
            # log-normal: реалістичний "довгий хвіст" сум (більшість типових, зрідка дуже великі)
            amount = round(float(RNG.lognormal(mean=np.log(params["mean_amount"]), sigma=0.6)), 2)
            rows.append({
                "deposit_id": deposit_id,
                "player_id": player["player_id"],
                "date": date,
                "amount": amount,
                "currency": player["currency"],
                "method": RNG.choice(PAYMENT_METHODS),
            })
            deposit_id += 1

    return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


# середня ставка й приблизна кількість ставок/день по сегменту
SEGMENT_BET_PARAMS = {
    "casual": {"mean_bet": 3, "bets_per_active_day": 8},
    "regular": {"mean_bet": 10, "bets_per_active_day": 20},
    "VIP": {"mean_bet": 60, "bets_per_active_day": 40},
}
HOUSE_EDGE = 0.05  # середня перевага казино -> RTP гравця ~95%
# payout на виграші ~ stake * lognormal(mean=log(1.9), sigma=0.4), середній множник
# E[X] = 1.9 * exp(0.5 * sigma^2) ≈ 2.058. Щоб середній RTP (win_prob * середній множник)
# вийшов на цільові ~95%, ймовірність виграшу має бути ~0.46, а не 95% (стара формула
# плутала "частоту виграшів" з RTP і давала гравцям 95% win rate — казино йшло в мінус).
WIN_PROB = (1 - HOUSE_EDGE) / (1.9 * np.exp(0.5 * 0.4 ** 2))


def make_bets_and_sessions(players: pd.DataFrame, deposits: pd.DataFrame, games: pd.DataFrame, devices: pd.DataFrame):
    """Головна функція активності: ставки + сесії + природний відтік (churn).

    Логіка активних днів гравця, день за днем, поки не спрацює одна з умов відтоку:
      - після великого одиничного програшу (>30% від типового депозиту сегменту) —
        підвищена ймовірність, що гравець просто перестає повертатись;
      - після 14+ днів без активності ймовірність повернутись різко падає
        (реалістичний "мертвий" акаунт).

    Це дає природний розподіл: частина гравців активна майже всю історію,
    частина зникає рано — так і виглядає churn у реальних даних.
    """
    bet_rows, session_rows = [], []
    bet_id = session_id = 1

    depositors = set(deposits["player_id"].unique())
    night_owl_mask = RNG.random(len(players)) < 0.3  # ~30% гравців - "нічна" когорта

    for idx, player in players.iterrows():
        if player["player_id"] not in depositors:
            continue  # без депозиту немає й ставок

        params = SEGMENT_BET_PARAMS[player["segment"]]
        is_night_owl = night_owl_mask[idx]
        current_day = player["signup_date"]
        days_since_last_active = 0
        churned = False

        while current_day <= END_DATE and not churned:
            # шанс бути активним сьогодні падає, чим довше гравець уже мовчить
            base_activity_p = 0.5 if days_since_last_active < 3 else 0.5 * (0.85 ** days_since_last_active)
            if RNG.random() > base_activity_p:
                current_day += pd.Timedelta(days=1)
                days_since_last_active += 1
                if days_since_last_active >= 14:
                    churned = True  # 14+ днів мовчання -> вважаємо гравця відтеклим
                continue

            days_since_last_active = 0
            hour = int(RNG.normal(23, 3)) % 24 if is_night_owl else int(RNG.normal(15, 4)) % 24
            session_start = current_day + pd.Timedelta(hours=hour, minutes=int(RNG.integers(0, 60)))
            session_length_min = max(int(RNG.exponential(20)), 3)
            session_end = session_start + pd.Timedelta(minutes=session_length_min)
            device_id = RNG.choice(devices["device_id"])
            game_id = RNG.choice(games["game_id"])

            session_rows.append({
                "session_id": session_id,
                "player_id": player["player_id"],
                "start_time": session_start,
                "end_time": session_end,
                "device_id": device_id,
                "game_id": game_id,
            })
            session_id += 1

            n_bets_today = max(RNG.poisson(params["bets_per_active_day"]), 1)
            day_had_big_loss = False

            for _ in range(n_bets_today):
                stake = round(float(RNG.lognormal(mean=np.log(params["mean_bet"]), sigma=0.5)), 2)
                is_win = RNG.random() < WIN_PROB
                payout = round(stake * float(RNG.lognormal(mean=np.log(1.9), sigma=0.4)), 2) if is_win else 0.0

                bet_rows.append({
                    "bet_id": bet_id,
                    "player_id": player["player_id"],
                    "date": session_start,
                    "game_id": game_id,
                    "stake": stake,
                    "result": "win" if is_win else "loss",
                    "payout": payout,
                })
                bet_id += 1

                if not is_win and stake > SEGMENT_DEPOSIT_PARAMS[player["segment"]]["mean_amount"] * 0.3:
                    day_had_big_loss = True

            # відтік після великого програшу: різко вища ймовірність зникнути
            if day_had_big_loss and RNG.random() < 0.15:
                churned = True

            current_day += pd.Timedelta(days=1)

    return pd.DataFrame(bet_rows), pd.DataFrame(session_rows)


def make_withdrawals(players: pd.DataFrame, deposits: pd.DataFrame, bets: pd.DataFrame) -> pd.DataFrame:
    """Виведення коштів. Обмежені приблизним балансом гравця
    (депозити - програші + виграші), щоб не вивести більше, ніж є —
    інакше дані виглядали б нереалістично.
    """
    rows = []
    withdrawal_id = 1

    deposit_sum = deposits.groupby("player_id")["amount"].sum()
    bet_stats = bets.groupby("player_id").apply(
        lambda g: g.loc[g["result"] == "win", "payout"].sum() - g["stake"].sum(), include_groups=False
    )

    for player_id in deposit_sum.index:
        balance = deposit_sum.get(player_id, 0) + bet_stats.get(player_id, 0)
        if balance <= 10:
            continue  # немає що виводити

        segment = players.loc[players["player_id"] == player_id, "segment"].iloc[0]
        currency = players.loc[players["player_id"] == player_id, "currency"].iloc[0]
        # не всі гравці з позитивним балансом виводять кошти (частина продовжує грати далі)
        withdraw_prob = {"casual": 0.3, "regular": 0.45, "VIP": 0.7}[segment]
        if RNG.random() > withdraw_prob:
            continue

        n_withdrawals = RNG.integers(1, 4)
        remaining = balance * RNG.uniform(0.3, 0.9)  # виводить не весь баланс

        for _ in range(n_withdrawals):
            if remaining <= 5:
                break
            amount = round(remaining / n_withdrawals, 2)
            player_signup = players.loc[players["player_id"] == player_id, "signup_date"].iloc[0]
            offset = RNG.integers(1, max((END_DATE - player_signup).days, 2))
            date = player_signup + pd.Timedelta(days=int(offset))

            rows.append({
                "withdrawal_id": withdrawal_id,
                "player_id": player_id,
                "date": date,
                "amount": amount,
                "currency": currency,
            })
            withdrawal_id += 1

    return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


def main():
    import pathlib
    data_dir = pathlib.Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(exist_ok=True)

    print("Генерую довідники (games, devices, acquisition_channels)...")
    games = make_games()
    devices = make_devices()
    channels = make_acquisition_channels()

    print("Генерую players...")
    players = make_players(channels)

    print("Генерую registrations...")
    registrations = make_registrations(players, channels, devices)

    print("Генерую deposits...")
    deposits = make_deposits(players, registrations, channels)

    print("Генерую bets і sessions (це найдовше)...")
    bets, sessions = make_bets_and_sessions(players, deposits, games, devices)

    print("Генерую withdrawals...")
    withdrawals = make_withdrawals(players, deposits, bets)

    tables = {
        "games": games,
        "devices": devices,
        "acquisition_channels": channels,
        "players": players,
        "registrations": registrations,
        "deposits": deposits,
        "bets": bets,
        "sessions": sessions,
        "withdrawals": withdrawals,
    }
    for name, df in tables.items():
        df.to_csv(data_dir / f"{name}.csv", index=False)
        print(f"  {name}: {len(df)} рядків -> data/{name}.csv")

    # швидка перевірка реалізму: чи VIP справді дають ~50%+ виручки
    revenue_by_segment = deposits.merge(players[["player_id", "segment"]], on="player_id")
    revenue_share = revenue_by_segment.groupby("segment")["amount"].sum()
    revenue_share = (revenue_share / revenue_share.sum() * 100).round(1)
    print("\nЧастка виручки (депозитів) по сегменту, %:")
    print(revenue_share)


if __name__ == "__main__":
    main()
