#!/usr/bin/env python3
"""
ETL Pipeline: Load Data/*.dat TSV files into MySQL.

Usage:
    python etl_to_mysql.py
    python etl_to_mysql.py --reset    # Drop and recreate tables
"""
import argparse
import csv
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

# Ensure project root on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.models import HostDetail, ModDetail, DiskTsar, PrefTsar, Base

DATA_DIR = Path(__file__).resolve().parent.parent / "Data"
# Fallback: if Data/ is not inside the project, look for it one level up (../Data)
if not DATA_DIR.exists():
    DATA_DIR = Path(__file__).resolve().parent.parent.parent / "Data"

DDL = {
    "host_detail": """
        CREATE TABLE IF NOT EXISTS host_detail (
            hostid VARCHAR(32) PRIMARY KEY,
            hostname VARCHAR(128) NOT NULL,
            owner VARCHAR(64) NOT NULL,
            model VARCHAR(64) NOT NULL,
            location1 VARCHAR(64) NOT NULL,
            location2 VARCHAR(64) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "mod_detail": """
        CREATE TABLE IF NOT EXISTS mod_detail (
            `mod` VARCHAR(32) PRIMARY KEY,
            `type` VARCHAR(16) NOT NULL,
            `desc` VARCHAR(128) NOT NULL,
            unit VARCHAR(32) NOT NULL,
            tag VARCHAR(64) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "disk_tsar": """
        CREATE TABLE IF NOT EXISTS disk_tsar (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            ts BIGINT NOT NULL,
            hostid VARCHAR(32) NOT NULL,
            `type` VARCHAR(16) NOT NULL,
            `mod` VARCHAR(32) NOT NULL,
            value DOUBLE NOT NULL,
            tag VARCHAR(64) NOT NULL,
            dt DATETIME GENERATED ALWAYS AS (FROM_UNIXTIME(ts/1000)) STORED,
            INDEX idx_disk_host_ts (hostid, ts),
            INDEX idx_disk_ts (ts),
            INDEX idx_disk_mod (`mod`),
            INDEX idx_disk_tag (tag)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "pref_tsar": """
        CREATE TABLE IF NOT EXISTS pref_tsar (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            ts BIGINT NOT NULL,
            hostid VARCHAR(32) NOT NULL,
            `type` VARCHAR(16) NOT NULL,
            `mod` VARCHAR(32) NOT NULL,
            value DOUBLE NOT NULL,
            tag VARCHAR(64) NOT NULL,
            dt DATETIME GENERATED ALWAYS AS (FROM_UNIXTIME(ts/1000)) STORED,
            INDEX idx_pref_host_ts (hostid, ts),
            INDEX idx_pref_ts (ts),
            INDEX idx_pref_mod (`mod`),
            INDEX idx_pref_tag (tag)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
}


def get_engine():
    load_dotenv()
    url = os.getenv("DATABASE_URL", "mysql+pymysql://dcuser:dcpass@localhost:3306/dc_monitor")
    return create_engine(url, pool_pre_ping=True, future=True)


def reset_tables(engine):
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for tbl in ["pref_tsar", "disk_tsar", "mod_detail", "host_detail"]:
            conn.execute(text(f"TRUNCATE TABLE {tbl}"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))


def ensure_tables(engine):
    with engine.begin() as conn:
        for ddl in DDL.values():
            conn.execute(text(ddl))


def load_tsv(path: Path):
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        return list(reader)


def load_hosts(engine):
    rows = load_tsv(DATA_DIR / "host_detail.dat")
    with Session(engine) as session:
        for r in rows:
            session.merge(HostDetail(
                hostid=r["hostid"],
                hostname=r["hostname"],
                owner=r["owner"],
                model=r["model"],
                location1=r["location1"],
                location2=r["location2"],
            ))
        session.commit()
    print(f"Loaded host_detail: {len(rows)} rows")


def load_mods(engine):
    rows = load_tsv(DATA_DIR / "mod_detail.dat")
    with Session(engine) as session:
        for r in rows:
            session.merge(ModDetail(
                mod=r["mod"],
                type_=r["type"],
                desc=r["desc"],
                unit=r["unit"],
                tag=r["tag"],
            ))
        session.commit()
    print(f"Loaded mod_detail: {len(rows)} rows")


def load_facts(engine, filename, model, label):
    rows = load_tsv(DATA_DIR / filename)
    print(f"Loaded {label}: {len(rows)} rows, inserting...")
    batch = []
    with Session(engine) as session:
        for r in rows:
            batch.append(model(
                ts=int(r["ts"]),
                hostid=r["hostid"],
                type_=r["type"],
                mod=r["mod"],
                value=float(r["value"]),
                tag=r["tag"],
            ))
            if len(batch) >= 10000:
                session.add_all(batch)
                session.commit()
                batch = []
        if batch:
            session.add_all(batch)
            session.commit()
    print(f"Inserted {label}: {len(rows)} rows")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Truncate tables before loading")
    args = parser.parse_args()

    engine = get_engine()
    ensure_tables(engine)

    if args.reset:
        print("Resetting tables...")
        reset_tables(engine)

    load_hosts(engine)
    load_mods(engine)
    load_facts(engine, "disk_tsar.dat", DiskTsar, "disk_tsar")
    load_facts(engine, "pref_tsar.dat", PrefTsar, "pref_tsar")
    print("ETL complete.")


if __name__ == "__main__":
    main()
