"""Idempotent 30 Resmî Havza + 81 İl + 973 İlçe seed scripti.

Mevcut kullanıcı, ekim planı, kota ve kriz kayıtlarını SİLMEDEN yalnızca
eksik havza/il/ilçe kayıtlarını ekler ve öne çıkan ilçe bilgilerini günceller.

Kullanım:
    python3 backend/scripts/seed_provinces_districts.py
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.database import (  # noqa: E402
    SCHEMA_SQL,
    _ensure_province_district_columns,
    db_session,
    seed_provinces_and_districts,
)
from app.db.seed_data import SEED_PRODUCTS, SEED_RULES  # noqa: E402


def main() -> None:
    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)
        _ensure_province_district_columns(conn)
        conn.executemany(
            """INSERT INTO products
               (id, name, icon, category, infra, family, water_need_per_decare_m3, drought_tolerant,
                min_temp, max_temp, yield_kg_per_decare, base_price_tl_per_kg, cost_tl_per_decare,
                basin_subsidy_tl_per_decare, plant_months, harvest_months)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO NOTHING""",
            SEED_PRODUCTS,
        )
        stats = seed_provinces_and_districts(conn)
        conn.executemany(
            """INSERT INTO region_product_rules
               (region_id, product_id, is_primary_hub, max_quota_decare, current_planned_decare)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(region_id, product_id) DO UPDATE SET
                   is_primary_hub = excluded.is_primary_hub""",
            SEED_RULES,
        )
        # Artık listede olmayan eski kuralı temizle (planlarda kullanılmıyorsa)
        valid_pairs = {(r[0], r[1]) for r in SEED_RULES}
        existing_rules = conn.execute(
            "SELECT id, region_id, product_id FROM region_product_rules"
        ).fetchall()
        for row in existing_rules:
            if (row["region_id"], row["product_id"]) not in valid_pairs:
                used_in_plans = conn.execute(
                    "SELECT 1 FROM production_plans WHERE region_id = ? AND product_id = ?",
                    (row["region_id"], row["product_id"]),
                ).fetchone()
                if not used_in_plans:
                    conn.execute("DELETE FROM region_product_rules WHERE id = ?", (row["id"],))
        rules_cnt = conn.execute("SELECT COUNT(*) FROM region_product_rules").fetchone()[0]
        plans_cnt = conn.execute("SELECT COUNT(*) FROM production_plans").fetchone()[0]
        users_cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    print(
        f"Idempotent seed tamamlandı → "
        f"{stats['regions']} havza | {stats['provinces']} il | "
        f"{stats['districts']} ilçe ({stats['featured_districts']} öne çıkan) | "
        f"{rules_cnt} kural | korunan: {users_cnt} kullanıcı, {plans_cnt} plan."
    )


if __name__ == "__main__":
    main()
