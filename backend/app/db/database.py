"""SQLite veritabanı bağlantısı, şema kurulumu ve demo başlangıç verileri."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from app.core.config import DB_PATH
from app.db.basins_30 import load_all_districts
from app.db.seed_data import (
    INITIAL_SAVED_WATER_M3,
    SEED_PENDING_PLANS,
    SEED_PRODUCTS,
    SEED_REGIONS,
    SEED_RULES,
    SEED_USERS,
)

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('farmer', 'planner', 'admin')),
    region_id TEXT,
    cks_number TEXT,
    cks_document_name TEXT,
    cks_document_data TEXT,
    verification_status TEXT NOT NULL DEFAULT 'verified' CHECK (verification_status IN ('pending', 'verified', 'rejected')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS regions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    short_name TEXT NOT NULL,
    climate_type TEXT NOT NULL,
    annual_water_budget_m3 REAL NOT NULL,
    used_water_m3 REAL NOT NULL DEFAULT 0,
    avg_altitude INTEGER NOT NULL,
    avg_summer_temp REAL NOT NULL,
    lon REAL NOT NULL,
    lat REAL NOT NULL,
    focus TEXT NOT NULL,
    livestock INTEGER NOT NULL DEFAULT 0,
    cash_restricted INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    icon TEXT NOT NULL,
    category TEXT NOT NULL,
    infra TEXT NOT NULL,
    family TEXT NOT NULL,
    water_need_per_decare_m3 REAL NOT NULL,
    drought_tolerant INTEGER NOT NULL DEFAULT 0,
    min_temp REAL NOT NULL,
    max_temp REAL NOT NULL,
    yield_kg_per_decare REAL NOT NULL,
    base_price_tl_per_kg REAL NOT NULL,
    cost_tl_per_decare REAL NOT NULL,
    basin_subsidy_tl_per_decare REAL NOT NULL DEFAULT 0,
    plant_months TEXT NOT NULL,
    harvest_months TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS region_product_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    region_id TEXT NOT NULL REFERENCES regions(id) ON DELETE CASCADE,
    product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    is_primary_hub INTEGER NOT NULL DEFAULT 0,
    max_quota_decare REAL NOT NULL,
    current_planned_decare REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active',
    UNIQUE(region_id, product_id)
);

CREATE TABLE IF NOT EXISTS crisis_flags (
    product_id TEXT PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
    active INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS production_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    farmer_name TEXT NOT NULL,
    region_id TEXT NOT NULL REFERENCES regions(id),
    product_id TEXT NOT NULL REFERENCES products(id),
    prev_product_id TEXT,
    area_decare REAL NOT NULL,
    season_year INTEGER NOT NULL,
    calculated_water_m3 REAL NOT NULL,
    saved_water_m3 REAL NOT NULL DEFAULT 0,
    estimated_net_profit_tl REAL NOT NULL DEFAULT 0,
    price_shock_pct REAL NOT NULL DEFAULT 0,
    approval_status TEXT NOT NULL,
    reviewer_note TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS districts (
    id TEXT PRIMARY KEY,
    region_id TEXT NOT NULL REFERENCES regions(id) ON DELETE CASCADE,
    province_id INTEGER NOT NULL,
    province_name TEXT NOT NULL,
    name TEXT NOT NULL,
    area_km2 INTEGER NOT NULL DEFAULT 0,
    population INTEGER NOT NULL DEFAULT 0,
    altitude INTEGER NOT NULL DEFAULT 0,
    is_coastal INTEGER NOT NULL DEFAULT 0,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    primary_crops TEXT NOT NULL DEFAULT '[]'
);

CREATE INDEX IF NOT EXISTS idx_districts_region ON districts(region_id);
CREATE INDEX IF NOT EXISTS idx_districts_province ON districts(province_id);
CREATE INDEX IF NOT EXISTS idx_districts_name ON districts(name);

CREATE TABLE IF NOT EXISTS app_metrics (
    key TEXT PRIMARY KEY,
    val REAL NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def seed_all(conn: sqlite3.Connection) -> None:
    conn.executemany(
        """INSERT OR IGNORE INTO users
           (id, username, full_name, email, password_hash, role, region_id,
            cks_number, cks_document_name, verification_status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        SEED_USERS,
    )
    conn.executemany(
        """INSERT OR IGNORE INTO regions
           (id, name, short_name, climate_type, annual_water_budget_m3, used_water_m3,
            avg_altitude, avg_summer_temp, lon, lat, focus, livestock, cash_restricted)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        SEED_REGIONS,
    )
    conn.executemany(
        """INSERT OR IGNORE INTO products
           (id, name, icon, category, infra, family, water_need_per_decare_m3, drought_tolerant,
            min_temp, max_temp, yield_kg_per_decare, base_price_tl_per_kg, cost_tl_per_decare,
            basin_subsidy_tl_per_decare, plant_months, harvest_months)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        SEED_PRODUCTS,
    )
    conn.executemany(
        """INSERT OR IGNORE INTO region_product_rules
           (region_id, product_id, is_primary_hub, max_quota_decare, current_planned_decare)
           VALUES (?, ?, ?, ?, ?)""",
        SEED_RULES,
    )
    conn.executemany(
        """INSERT OR IGNORE INTO districts
           (id, region_id, province_id, province_name, name, area_km2, population,
            altitude, is_coastal, lat, lon, primary_crops)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        load_all_districts(),
    )
    conn.execute(
        "INSERT OR IGNORE INTO app_metrics (key, val) VALUES ('saved_water_m3', ?)",
        (INITIAL_SAVED_WATER_M3,),
    )
    existing_plans = conn.execute("SELECT COUNT(*) FROM production_plans").fetchone()[0]
    if existing_plans == 0:
        conn.executemany(
            """INSERT INTO production_plans
               (user_id, farmer_name, region_id, product_id, prev_product_id, area_decare,
                season_year, calculated_water_m3, saved_water_m3, estimated_net_profit_tl,
                price_shock_pct, approval_status, reviewer_note)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            SEED_PENDING_PLANS,
        )


def init_db() -> None:
    with db_session() as conn:
        # Eski şemadan (7 havza veya districts tablosu yoksa) otomatik 30 havza + 973 ilçe geçişi
        tables = {r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()] if "users" in tables else []
        reg_cnt = conn.execute("SELECT COUNT(*) FROM regions").fetchone()[0] if "regions" in tables else 0
        if ("districts" not in tables) or (cols and "verification_status" not in cols) or (reg_cnt and reg_cnt < 30):
            conn.executescript(
                """
                DROP TABLE IF EXISTS production_plans;
                DROP TABLE IF EXISTS crisis_flags;
                DROP TABLE IF EXISTS region_product_rules;
                DROP TABLE IF EXISTS districts;
                DROP TABLE IF EXISTS regions;
                DROP TABLE IF EXISTS users;
                """
            )
        conn.executescript(SCHEMA_SQL)
        count = conn.execute("SELECT COUNT(*) FROM regions").fetchone()[0]
        dist_count = conn.execute("SELECT COUNT(*) FROM districts").fetchone()[0]
        if count == 0 or dist_count == 0:
            seed_all(conn)


def reset_db() -> None:
    with db_session() as conn:
        conn.executescript(
            """
            DELETE FROM production_plans;
            DELETE FROM crisis_flags;
            DELETE FROM region_product_rules;
            DELETE FROM districts;
            DELETE FROM products;
            DELETE FROM regions;
            DELETE FROM users;
            DELETE FROM app_metrics;
            DELETE FROM sqlite_sequence;
            """
        )
        seed_all(conn)
