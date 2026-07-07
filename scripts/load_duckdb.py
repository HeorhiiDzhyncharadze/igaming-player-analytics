"""Завантажує всі CSV з data/ у warehouse/igaming.duckdb (одна таблиця = один CSV)."""

import pathlib
import duckdb

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DB_PATH = ROOT / "warehouse" / "igaming.duckdb"


def main():
    DB_PATH.parent.mkdir(exist_ok=True)
    con = duckdb.connect(str(DB_PATH))

    for csv_file in sorted(DATA_DIR.glob("*.csv")):
        table_name = csv_file.stem
        con.execute(
            f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM read_csv_auto(?)",
            [str(csv_file)],
        )
        count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        print(f"  {table_name}: {count} рядків завантажено")

    con.close()
    print(f"\nГотово -> {DB_PATH}")


if __name__ == "__main__":
    main()
