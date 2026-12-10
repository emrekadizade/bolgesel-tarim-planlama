"""Havza Kural Motoru, Kârlılık & Fiyat Şoku Analizi, Münavebe ve İklim Stres Testi."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from app.core.config import (
    CATEGORY_LABELS,
    FAMILY_LABELS,
    FEED_SUPPORT_BONUS_TL,
    INFRA_LABELS,
    NITROGEN_FIXING_FAMILIES,
    PERENNIAL_INFRA,
    PRIMARY_HUB_BONUS_TL,
    QUOTA_WARNING,
    SWITCH_SUPPORT_BONUS_TL,
    WATER_CRITICAL,
    WATER_STRESS,
)


def get_crisis_set(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT product_id FROM crisis_flags WHERE active = 1").fetchall()
    return {r["product_id"] for r in rows}


def effective_budget(region: dict[str, Any], rain_delta: float = 0.0) -> float:
    """Yağış değişikliğine göre havzanın etkin yenilenebilir su bütçesi."""
    factor = max(0.35, 1.0 + (rain_delta / 100.0))
    return region["annual_water_budget_m3"] * factor


def effective_summer_temp(region: dict[str, Any], temp_delta: float = 0.0) -> float:
    return region["avg_summer_temp"] + temp_delta


def water_pct(region: dict[str, Any], rain_delta: float = 0.0) -> float:
    bud = effective_budget(region, rain_delta)
    return region["used_water_m3"] / bud if bud > 0 else 1.0


def is_dry_mode(region: dict[str, Any], rain_delta: float = 0.0) -> bool:
    return water_pct(region, rain_delta) >= WATER_CRITICAL


def water_color(pct_val: float) -> str:
    if pct_val >= WATER_CRITICAL:
        return "red"
    if pct_val >= WATER_STRESS:
        return "yellow"
    return "water"


def fill_color(fill: float) -> str:
    if fill >= 1.0:
        return "red"
    if fill > QUOTA_WARNING:
        return "yellow"
    return "green"


def evaluate_rule_status(
    region: dict[str, Any],
    product: dict[str, Any],
    rule: dict[str, Any],
    crisis_set: set[str],
    temp_delta: float = 0.0,
    rain_delta: float = 0.0,
) -> dict[str, Any]:
    fill = rule["current_planned_decare"] / rule["max_quota_decare"] if rule["max_quota_decare"] > 0 else 1.0
    summer_t = effective_summer_temp(region, temp_delta)
    heat_risk = summer_t > product["max_temp"]

    if product["id"] in crisis_set and not rule["is_primary_hub"]:
        return {
            "code": "locked",
            "color": "red",
            "label": "Kriz Kilidi",
            "reason": "Ulusal arz fazlası: ikincil havza izni askıda",
            "fill": fill,
            "heat_risk": heat_risk,
        }
    if region["cash_restricted"] and product["category"] == "endustri":
        return {
            "code": "locked",
            "color": "red",
            "label": "Kısıtlı",
            "reason": "Hayvancılık havzası: nakit ürün kısıtı",
            "fill": fill,
            "heat_risk": heat_risk,
        }
    if is_dry_mode(region, rain_delta) and not product["drought_tolerant"]:
        return {
            "code": "locked",
            "color": "red",
            "label": "Su Kilidi",
            "reason": "Su bütçesi kritik (%85+): yalnızca kuru tarım",
            "fill": fill,
            "heat_risk": heat_risk,
        }
    if heat_risk and (summer_t - product["max_temp"]) >= 1.5:
        return {
            "code": "locked",
            "color": "red",
            "label": "Sıcaklık Kilidi",
            "reason": f"İklim stresinde yaz sıcaklığı ({summer_t:.1f}°C) ürün limitini ({product['max_temp']:.0f}°C) aşıyor",
            "fill": fill,
            "heat_risk": True,
        }
    if fill >= 1.0:
        return {
            "code": "locked",
            "color": "red",
            "label": "Kota Doldu",
            "reason": "Yeni ekim izni kilitli, ikame ürün önerilir",
            "fill": fill,
            "heat_risk": heat_risk,
        }
    if fill > QUOTA_WARNING:
        return {
            "code": "warning",
            "color": "yellow",
            "label": "Yığılma Uyarısı",
            "reason": "Fiyat şoku riski — alternatif ürün önerisi gösterilir",
            "fill": fill,
            "heat_risk": heat_risk,
        }
    if heat_risk:
        return {
            "code": "warning",
            "color": "yellow",
            "label": "Sıcaklık Riski",
            "reason": f"Yaz sıcaklığı ({summer_t:.1f}°C) ürün üst sınırını ({product['max_temp']:.0f}°C) zorluyor",
            "fill": fill,
            "heat_risk": True,
        }
    return {
        "code": "active",
        "color": "green",
        "label": "İzin Açık",
        "reason": "Üretim izni açık, arz dengeli",
        "fill": fill,
        "heat_risk": False,
    }


def compute_price_shock_pct(
    fill_after: float,
    in_crisis: bool = False,
    is_primary: bool = True,
) -> float:
    """Arz-talep yığılmasına bağlı tahmini hasat fiyat düşüş yüzdesi (0–45)."""
    if in_crisis:
        return 44.0 if not is_primary else max(18.0, round(15.0 + max(0.0, fill_after - 0.65) * 40.0, 1))
    if fill_after <= QUOTA_WARNING:
        return 0.0
    if fill_after < 1.0:
        # %71'de ~%18, %84'te ~%29, %95'te ~%36 fiyat şoku
        ratio = (fill_after - QUOTA_WARNING) / (1.0 - QUOTA_WARNING)
        return round(16.0 + ratio * 22.0, 1)
    # %100+ arz patlaması
    over = min(0.35, fill_after - 1.0)
    return round(min(46.0, 39.0 + over * 20.0), 1)


def compute_crop_economics(
    product: dict[str, Any],
    region: dict[str, Any],
    rule: Optional[dict[str, Any]],
    area: float,
    fill_after: float,
    in_crisis: bool = False,
    switch_bonus: bool = False,
    rotation_yield_factor: float = 1.0,
) -> dict[str, Any]:
    is_primary = bool(rule["is_primary_hub"]) if rule else False
    shock_pct = compute_price_shock_pct(fill_after, in_crisis=in_crisis, is_primary=is_primary)

    base_price = float(product["base_price_tl_per_kg"])
    expected_price = round(base_price * (1.0 - shock_pct / 100.0), 2)
    eff_yield = float(product["yield_kg_per_decare"]) * rotation_yield_factor

    gross_normal = area * eff_yield * base_price
    gross_expected = area * eff_yield * expected_price
    cost_total = area * float(product["cost_tl_per_decare"])

    subsidy_per_da = float(product["basin_subsidy_tl_per_decare"])
    subsidy_tags: list[str] = ["Temel Havza Desteği"]
    if is_primary:
        subsidy_per_da += PRIMARY_HUB_BONUS_TL
        subsidy_tags.append("Anavatan Primi")
    if region["livestock"] and product["category"] == "yem":
        subsidy_per_da += FEED_SUPPORT_BONUS_TL
        subsidy_tags.append("Yem Bitkisi Desteği")
    if switch_bonus:
        subsidy_per_da += SWITCH_SUPPORT_BONUS_TL
        subsidy_tags.append("Dengeli Üretim Geçiş Primi")

    # Yığılma varsa veya krizdeyse ek prim verilmez; yalnızca dengeli arzda destek tam uygulanır
    if shock_pct >= 25.0 and not switch_bonus:
        subsidy_per_da = round(subsidy_per_da * 0.35, 0)
        subsidy_tags = ["Yığılma nedeniyle azaltılmış destek"]

    subsidy_total = area * subsidy_per_da
    net_normal = gross_normal - cost_total + (area * float(product["basin_subsidy_tl_per_decare"]))
    net_expected = gross_expected - cost_total + subsidy_total
    shock_loss = gross_normal - gross_expected
    water_total = area * float(product["water_need_per_decare_m3"])
    tl_per_m3 = round(net_expected / water_total, 2) if water_total > 0 else 0.0

    return {
        "product_id": product["id"],
        "product_name": product["name"],
        "product_icon": product["icon"],
        "base_price_tl": base_price,
        "expected_price_tl": expected_price,
        "price_shock_pct": shock_pct,
        "yield_kg_per_decare": round(eff_yield, 1),
        "gross_normal_tl": round(gross_normal),
        "gross_expected_tl": round(gross_expected),
        "cost_total_tl": round(cost_total),
        "subsidy_per_decare_tl": round(subsidy_per_da),
        "subsidy_total_tl": round(subsidy_total),
        "subsidy_tags": subsidy_tags,
        "net_normal_tl": round(net_normal),
        "net_expected_tl": round(net_expected),
        "net_per_decare_tl": round(net_expected / area) if area > 0 else 0,
        "shock_loss_tl": round(shock_loss),
        "tl_per_m3_water": tl_per_m3,
        "fill_after": round(fill_after, 4),
    }


def evaluate_rotation(
    prev_product: Optional[dict[str, Any]],
    current_product: dict[str, Any],
) -> dict[str, Any]:
    if not prev_product:
        return {
            "status": "neutral",
            "title": "Münavebe (Seçilmedi)",
            "detail": "Önceki sezon ekilen ürünü seçerseniz toprak yorgunluğu ve azot dengesi kontrol edilir.",
            "yield_factor": 1.0,
        }
    if current_product["infra"] in PERENNIAL_INFRA:
        return {
            "status": "pass",
            "title": "Çok yıllık bahçe ürünü",
            "detail": f"{current_product['name']} çok yıllık bahçe bitkisidir; yıllık münavebe kısıtı uygulanmaz.",
            "yield_factor": 1.0,
        }
    if prev_product["id"] == current_product["id"]:
        return {
            "status": "warn",
            "title": "Üst üste aynı ürün uyarısı",
            "detail": f"Geçen sezon da {prev_product['name']} ekilmiş. Toprak yorgunluğu ve hastalık birikimi nedeniyle tahmini -%10 verim kaybı riski var.",
            "yield_factor": 0.90,
        }
    if prev_product["family"] == current_product["family"]:
        fam = FAMILY_LABELS.get(current_product["family"], current_product["family"])
        return {
            "status": "warn",
            "title": "Aynı bitki familyası",
            "detail": f"{prev_product['name']} ve {current_product['name']} aynı familyada ({fam}). Kök zararlıları için farklı familya önerilir (-%6 verim riski).",
            "yield_factor": 0.94,
        }
    if prev_product["family"] in NITROGEN_FIXING_FAMILIES and current_product["family"] not in NITROGEN_FIXING_FAMILIES:
        return {
            "status": "pass",
            "title": "İdeal münavebe (Baklagil sonrası)",
            "detail": f"{prev_product['name']} toprağa doğal azot kazandırdı; {current_product['name']} için tahmini +%7 verim ve gübre tasarrufu sağlar.",
            "yield_factor": 1.07,
        }
    return {
        "status": "pass",
        "title": "Uygun münavebe",
        "detail": f"{prev_product['name']} sonrası {current_product['name']} ekimi farklı familya olduğu için toprak sağlığını korur.",
        "yield_factor": 1.0,
    }


def serialize_region(
    conn: sqlite3.Connection,
    region_row: sqlite3.Row,
    crisis_set: set[str],
    temp_delta: float = 0.0,
    rain_delta: float = 0.0,
) -> dict[str, Any]:
    reg = dict(region_row)
    eff_bud = effective_budget(reg, rain_delta)
    w_pct = reg["used_water_m3"] / eff_bud if eff_bud > 0 else 1.0
    dry = w_pct >= WATER_CRITICAL
    summer_t = effective_summer_temp(reg, temp_delta)

    rules = conn.execute(
        """SELECT r.*, p.name, p.icon, p.category, p.infra, p.family,
                  p.water_need_per_decare_m3, p.drought_tolerant, p.min_temp, p.max_temp,
                  p.yield_kg_per_decare, p.base_price_tl_per_kg, p.cost_tl_per_decare,
                  p.basin_subsidy_tl_per_decare, p.plant_months, p.harvest_months
           FROM region_product_rules r
           JOIN products p ON p.id = r.product_id
           WHERE r.region_id = ?""",
        (reg["id"],),
    ).fetchall()

    locked_count = 0
    warning_count = 0
    heat_risk_count = 0
    total_planned = 0.0
    weighted_tl = 0.0
    weighted_water = 0.0

    for row in rules:
        rule_d = dict(row)
        prod_d = {**rule_d, "id": rule_d["product_id"]}
        st = evaluate_rule_status(reg, prod_d, rule_d, crisis_set, temp_delta, rain_delta)
        if st["code"] == "locked":
            locked_count += 1
        elif st["code"] == "warning":
            warning_count += 1
        if st.get("heat_risk"):
            heat_risk_count += 1
        total_planned += rule_d["current_planned_decare"]
        econ = compute_crop_economics(
            prod_d, reg, rule_d, max(1.0, rule_d["current_planned_decare"]), st["fill"],
            in_crisis=(rule_d["product_id"] in crisis_set),
        )
        weighted_tl += max(0.0, econ["net_expected_tl"])
        weighted_water += max(1.0, rule_d["current_planned_decare"]) * prod_d["water_need_per_decare_m3"]

    dist_row = conn.execute("SELECT COUNT(*) AS cnt FROM districts WHERE region_id = ?", (reg["id"],)).fetchone()
    dist_count = dist_row["cnt"] if dist_row else 0

    return {
        "id": reg["id"],
        "name": reg["name"],
        "short_name": reg["short_name"],
        "climate_type": reg["climate_type"],
        "annual_water_budget_m3": reg["annual_water_budget_m3"],
        "effective_water_budget_m3": round(eff_bud),
        "used_water_m3": reg["used_water_m3"],
        "water_pct": round(w_pct, 4),
        "water_color": water_color(w_pct),
        "dry_mode": dry,
        "avg_altitude": reg["avg_altitude"],
        "avg_summer_temp": reg["avg_summer_temp"],
        "effective_summer_temp": round(summer_t, 1),
        "lon": reg["lon"],
        "lat": reg["lat"],
        "focus": reg["focus"],
        "livestock": reg["livestock"],
        "cash_restricted": bool(reg["cash_restricted"]),
        "district_count": dist_count,
        "rule_count": len(rules),
        "locked_count": locked_count,
        "warning_count": warning_count,
        "heat_risk_count": heat_risk_count,
        "total_planned_decare": round(total_planned),
        "water_efficiency_tl_per_m3": round(weighted_tl / weighted_water, 1) if weighted_water > 0 else 0.0,
    }


def get_allowed_products_for_region(
    conn: sqlite3.Connection,
    region_id: str,
    temp_delta: float = 0.0,
    rain_delta: float = 0.0,
) -> dict[str, Any]:
    reg_row = conn.execute("SELECT * FROM regions WHERE id = ?", (region_id,)).fetchone()
    if not reg_row:
        return {}
    reg = dict(reg_row)
    crisis_set = get_crisis_set(conn)

    rows = conn.execute(
        """SELECT r.id AS rule_id, r.region_id, r.product_id, r.is_primary_hub,
                  r.max_quota_decare, r.current_planned_decare,
                  p.name, p.icon, p.category, p.infra, p.family,
                  p.water_need_per_decare_m3, p.drought_tolerant, p.min_temp, p.max_temp,
                  p.yield_kg_per_decare, p.base_price_tl_per_kg, p.cost_tl_per_decare,
                  p.basin_subsidy_tl_per_decare, p.plant_months, p.harvest_months
           FROM region_product_rules r
           JOIN products p ON p.id = r.product_id
           WHERE r.region_id = ?""",
        (region_id,),
    ).fetchall()

    items = []
    for row in rows:
        d = dict(row)
        prod_d = {**d, "id": d["product_id"]}
        st = evaluate_rule_status(reg, prod_d, d, crisis_set, temp_delta, rain_delta)
        in_crisis = d["product_id"] in crisis_set
        shock = compute_price_shock_pct(st["fill"], in_crisis=in_crisis, is_primary=bool(d["is_primary_hub"]))
        items.append({
            "rule_id": d["rule_id"],
            "region_id": d["region_id"],
            "product_id": d["product_id"],
            "name": d["name"],
            "icon": d["icon"],
            "category": d["category"],
            "category_label": CATEGORY_LABELS.get(d["category"], d["category"]),
            "infra": d["infra"],
            "infra_label": INFRA_LABELS.get(d["infra"], d["infra"]),
            "water_need_per_decare_m3": d["water_need_per_decare_m3"],
            "drought_tolerant": bool(d["drought_tolerant"]),
            "min_temp": d["min_temp"],
            "max_temp": d["max_temp"],
            "is_primary_hub": bool(d["is_primary_hub"]),
            "max_quota_decare": d["max_quota_decare"],
            "current_planned_decare": d["current_planned_decare"],
            "remaining_decare": max(0.0, d["max_quota_decare"] - d["current_planned_decare"]),
            "plant_months": d["plant_months"],
            "harvest_months": d["harvest_months"],
            "status": st["code"],
            "status_color": st["color"],
            "status_label": st["label"],
            "status_reason": st["reason"],
            "fill": round(st["fill"], 4),
            "heat_risk": st["heat_risk"],
            "in_crisis": in_crisis,
            "price_shock_pct": shock,
        })

    items.sort(key=lambda x: (not x["is_primary_hub"], x["fill"]))
    region_summary = serialize_region(conn, reg_row, crisis_set, temp_delta, rain_delta)
    return {"region": region_summary, "products": items}


def find_alternatives(
    conn: sqlite3.Connection,
    reg: dict[str, Any],
    base_product: dict[str, Any],
    area: float,
    crisis_set: set[str],
    base_econ: dict[str, Any],
    temp_delta: float = 0.0,
    rain_delta: float = 0.0,
    give_switch_bonus: bool = True,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT r.id AS rule_id, r.region_id, r.product_id, r.is_primary_hub,
                  r.max_quota_decare, r.current_planned_decare,
                  p.name, p.icon, p.category, p.infra, p.family,
                  p.water_need_per_decare_m3, p.drought_tolerant, p.min_temp, p.max_temp,
                  p.yield_kg_per_decare, p.base_price_tl_per_kg, p.cost_tl_per_decare,
                  p.basin_subsidy_tl_per_decare, p.plant_months, p.harvest_months
           FROM region_product_rules r
           JOIN products p ON p.id = r.product_id
           WHERE r.region_id = ? AND r.product_id != ?""",
        (reg["id"], base_product["id"]),
    ).fetchall()

    eff_bud = effective_budget(reg, rain_delta)
    alts = []
    for row in rows:
        d = dict(row)
        prod_d = {**d, "id": d["product_id"]}
        st = evaluate_rule_status(reg, prod_d, d, crisis_set, temp_delta, rain_delta)
        if st["code"] == "locked":
            continue
        remaining = d["max_quota_decare"] - d["current_planned_decare"]
        if remaining <= 0:
            continue
        fill_after = (d["current_planned_decare"] + area) / d["max_quota_decare"]
        limit = eff_bud * (1.0 if prod_d["drought_tolerant"] else WATER_CRITICAL)
        water_ok = (reg["used_water_m3"] + area * prod_d["water_need_per_decare_m3"]) <= limit
        same_infra = prod_d["infra"] == base_product["infra"]
        balanced_after = fill_after <= QUOTA_WARNING

        econ = compute_crop_economics(
            prod_d, reg, d, area, fill_after,
            in_crisis=(d["product_id"] in crisis_set),
            switch_bonus=(give_switch_bonus and balanced_after),
        )
        profit_diff = econ["net_expected_tl"] - base_econ["net_expected_tl"]
        water_saving = (base_product["water_need_per_decare_m3"] - prod_d["water_need_per_decare_m3"]) * area

        score = (
            (0 if same_infra else 1000)
            + (0 if balanced_after else 400)
            + (0 if remaining >= area else 600)
            + (0 if water_ok else 800)
            - (profit_diff / 100_000.0)
            + (prod_d["water_need_per_decare_m3"] / 20.0)
        )
        alts.append({
            "product_id": d["product_id"],
            "name": d["name"],
            "icon": d["icon"],
            "infra": d["infra"],
            "infra_label": INFRA_LABELS.get(d["infra"], d["infra"]),
            "same_infra": same_infra,
            "water_need_per_decare_m3": d["water_need_per_decare_m3"],
            "remaining_decare": round(remaining),
            "fill_after": round(fill_after, 4),
            "water_saving_m3": round(water_saving),
            "economics": econ,
            "profit_advantage_tl": round(profit_diff),
            "plant_months": d["plant_months"],
            "harvest_months": d["harvest_months"],
            "_score": score,
        })

    alts.sort(key=lambda a: a["_score"])
    for a in alts:
        a.pop("_score", None)
    return alts[:3]


def simulate_plan(
    conn: sqlite3.Connection,
    region_id: str,
    product_id: str,
    area: float,
    prev_product_id: Optional[str] = None,
    temp_delta: float = 0.0,
    rain_delta: float = 0.0,
) -> dict[str, Any]:
    reg_row = conn.execute("SELECT * FROM regions WHERE id = ?", (region_id,)).fetchone()
    prod_row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not reg_row or not prod_row:
        raise ValueError("Geçersiz havza veya ürün seçimi.")

    reg = dict(reg_row)
    prod = dict(prod_row)
    crisis_set = get_crisis_set(conn)

    rule_row = conn.execute(
        "SELECT * FROM region_product_rules WHERE region_id = ? AND product_id = ?",
        (region_id, product_id),
    ).fetchone()
    rule = dict(rule_row) if rule_row else None

    prev_prod = None
    if prev_product_id:
        pr = conn.execute("SELECT * FROM products WHERE id = ?", (prev_product_id,)).fetchone()
        if pr:
            prev_prod = dict(pr)

    eff_bud = effective_budget(reg, rain_delta)
    water_need = area * prod["water_need_per_decare_m3"]
    w_before = reg["used_water_m3"] / eff_bud if eff_bud > 0 else 1.0
    w_after_m3 = reg["used_water_m3"] + water_need
    w_after = w_after_m3 / eff_bud if eff_bud > 0 else 1.0
    limit = eff_bud * (1.0 if prod["drought_tolerant"] else WATER_CRITICAL)
    summer_t = effective_summer_temp(reg, temp_delta)

    checks: list[dict[str, str]] = []

    if rule:
        checks.append({
            "s": "pass",
            "t": "Havza izni",
            "d": "Bu havza ürünün anavatan (birincil) havzası" if rule["is_primary_hub"] else "İkincil / izinli havza olarak tanımlı",
        })
    else:
        checks.append({
            "s": "fail",
            "t": "Havza izni",
            "d": "Bu havzada bu ürün için ekim izni tanımlı değil",
        })

    fill_before = None
    fill_after = None
    in_crisis = product_id in crisis_set

    if rule:
        st = evaluate_rule_status(reg, prod, rule, crisis_set, temp_delta, rain_delta)
        fill_before = rule["current_planned_decare"] / rule["max_quota_decare"]
        fill_after = (rule["current_planned_decare"] + area) / rule["max_quota_decare"]

        if in_crisis and not rule["is_primary_hub"]:
            checks.append({"s": "fail", "t": "Kriz modu", "d": "Ulusal arz fazlası — ikincil havzalarda izin askıya alındı"})
        else:
            checks.append({
                "s": "pass",
                "t": "Kriz modu",
                "d": "Kriz aktif ancak bu havza anavatan; izin sürüyor" if in_crisis else "Bu ürün için aktif kriz yok",
            })

        if reg["cash_restricted"] and prod["category"] == "endustri":
            checks.append({"s": "fail", "t": "Bölgesel kısıt", "d": "Hayvancılık havzasında ticari nakit ürün ekimi kısıtlı"})
        elif reg["cash_restricted"] and prod["category"] == "yem":
            checks.append({"s": "pass", "t": "Yem entegrasyonu", "d": "Kaba yem bitkisi — öncelikli izin ve destek (+1.100 ₺/dönüm)"})

        remaining = rule["max_quota_decare"] - rule["current_planned_decare"]
        if st["code"] == "locked" and st["label"] == "Kota Doldu":
            checks.append({"s": "fail", "t": "Kota", "d": "Kota %100 dolu — yeni ekim izni kilitli"})
        elif area > remaining:
            checks.append({"s": "fail", "t": "Kota", "d": f"Talep {round(area):,} dönüm, kalan kota yalnızca {round(remaining):,} dönüm".replace(",", ".")})
        elif fill_after > QUOTA_WARNING:
            checks.append({"s": "warn", "t": "Kota & Fiyat Şoku", "d": f"Plan sonrası doluluk %{round(fill_after * 100)} — yığılma uyarısı ve fiyat düşüşü riski"})
        else:
            checks.append({"s": "pass", "t": "Kota", "d": f"Plan sonrası doluluk %{round(fill_after * 100)} — arz dengeli"})

    # Sıcaklık / İklim stres kontrolü
    if summer_t > prod["max_temp"]:
        diff = summer_t - prod["max_temp"]
        checks.append({
            "s": "fail" if diff >= 1.5 else "warn",
            "t": "İklim / Sıcaklık Uyumu",
            "d": f"Simüle yaz sıcaklığı ({summer_t:.1f}°C) ürün üst sınırını ({prod['max_temp']:.0f}°C) {diff:.1f}°C aşıyor",
        })

    # Su bütçesi kontrolü
    if is_dry_mode(reg, rain_delta) and not prod["drought_tolerant"]:
        checks.append({"s": "fail", "t": "Su bütçesi", "d": "Havza kritik eşikte (%85+) — yalnızca kuraklığa dayanıklı ürünler"})
    elif w_after_m3 > limit:
        checks.append({
            "s": "fail",
            "t": "Su bütçesi",
            "d": f"Plan havzayı %{round(w_after * 100)} kullanıma taşır (limit %{round((limit / eff_bud) * 100)})",
        })
    else:
        checks.append({
            "s": "warn" if w_after > 0.75 else "pass",
            "t": "Su bütçesi",
            "d": f"{round(water_need):,} m³ ihtiyaç · plan sonrası %{round(w_after * 100)}".replace(",", ".") + (" · kuru tarım" if prod["drought_tolerant"] else ""),
        })

    # Münavebe kontrolü
    rotation = evaluate_rotation(prev_prod, prod)
    if prev_prod:
        checks.append({"s": rotation["status"], "t": f"Münavebe · {rotation['title']}", "d": rotation["detail"]})

    failed = any(c["s"] == "fail" for c in checks)
    warned = any(c["s"] == "warn" for c in checks)
    level = "rejected" if failed else ("warning" if warned else "approved")

    # Kârlılık & Fiyat Şoku Analizi
    effective_fill = fill_after if fill_after is not None else 1.05
    selected_econ = compute_crop_economics(
        prod, reg, rule, area, effective_fill,
        in_crisis=in_crisis,
        switch_bonus=False,
        rotation_yield_factor=rotation["yield_factor"],
    )

    has_pressure = selected_econ["price_shock_pct"] > 0 or level != "approved"
    alts = find_alternatives(
        conn, reg, prod, area, crisis_set, selected_econ,
        temp_delta=temp_delta, rain_delta=rain_delta, give_switch_bonus=has_pressure,
    ) if has_pressure else []

    best_alt = alts[0] if alts else None
    shock_comparison = None
    if selected_econ["price_shock_pct"] > 0:
        shock_pct = selected_econ["price_shock_pct"]
        if best_alt:
            alt_e = best_alt["economics"]
            net_diff = alt_e["net_expected_tl"] - selected_econ["net_expected_tl"]
            headline = (
                f"Yığılma olan ürünü ekerseniz hasatta tahmini fiyat düşüşü: -%{round(shock_pct)} | "
                f"{best_alt['name']} ürününe geçerseniz: İstikrarlı fiyat + Havza Desteği"
            )
            shock_comparison = {
                "active": True,
                "headline": headline,
                "selected": selected_econ,
                "alternative": best_alt,
                "net_advantage_tl": round(net_diff),
                "water_saving_m3": best_alt["water_saving_m3"],
                "cobweb_curve": [
                    {"fill": 50, "price_idx": 100},
                    {"fill": 70, "price_idx": 100},
                    {"fill": 85, "price_idx": 73},
                    {"fill": 95, "price_idx": 64},
                    {"fill": 105, "price_idx": 58},
                ],
                "current_fill_pct": round(min(120, effective_fill * 100)),
                "current_price_idx": round(100 - shock_pct),
            }
        else:
            shock_comparison = {
                "active": True,
                "headline": f"Yığılma uyarısı: {prod['name']} için hasatta tahmini -%{round(shock_pct)} fiyat düşüşü riski bulunuyor.",
                "selected": selected_econ,
                "alternative": None,
                "net_advantage_tl": 0,
                "water_saving_m3": 0,
                "cobweb_curve": [
                    {"fill": 50, "price_idx": 100},
                    {"fill": 70, "price_idx": 100},
                    {"fill": 85, "price_idx": 73},
                    {"fill": 95, "price_idx": 64},
                    {"fill": 105, "price_idx": 58},
                ],
                "current_fill_pct": round(min(120, effective_fill * 100)),
                "current_price_idx": round(100 - shock_pct),
            }

    # Anavatan havzası önerileri (reddedildiyse)
    hubs = []
    if level == "rejected":
        hub_rows = conn.execute(
            """SELECT r.*, rg.short_name, rg.name AS region_name
               FROM region_product_rules r
               JOIN regions rg ON rg.id = r.region_id
               WHERE r.product_id = ? AND r.region_id != ? AND r.is_primary_hub = 1""",
            (product_id, region_id),
        ).fetchall()
        for hr in hub_rows:
            hr_d = dict(hr)
            rem = hr_d["max_quota_decare"] - hr_d["current_planned_decare"]
            if rem > 0:
                hubs.append({
                    "region_id": hr_d["region_id"],
                    "short_name": hr_d["short_name"],
                    "region_name": hr_d["region_name"],
                    "remaining_decare": round(rem),
                })

    return {
        "region_id": region_id,
        "region_short": reg["short_name"],
        "product_id": product_id,
        "product_name": prod["name"],
        "product_icon": prod["icon"],
        "area_decare": area,
        "water_need_m3": round(water_need),
        "level": level,
        "checks": checks,
        "rule": {
            "id": rule["id"],
            "is_primary_hub": bool(rule["is_primary_hub"]),
            "max_quota_decare": rule["max_quota_decare"],
            "current_planned_decare": rule["current_planned_decare"],
            "fill_before": round(fill_before, 4),
            "fill_after": round(fill_after, 4),
        } if rule else None,
        "water_before_pct": round(w_before, 4),
        "water_after_pct": round(w_after, 4),
        "rotation": rotation,
        "calendar": {
            "plant_months": prod["plant_months"],
            "harvest_months": prod["harvest_months"],
            "family_label": FAMILY_LABELS.get(prod["family"], prod["family"]),
        },
        "economics": selected_econ,
        "price_shock": shock_comparison,
        "alternatives": alts,
        "hubs": hubs,
    }


def recommend_top_crops(
    conn: sqlite3.Connection,
    region_id: str,
    area: float,
    infra: str = "all",
    prev_product_id: Optional[str] = None,
    temp_delta: float = 0.0,
    rain_delta: float = 0.0,
) -> dict[str, Any]:
    """Seçilen havza, dönüm ve altyapı için fiyat şoku riski olmayan en kârlı 3 ürünü sıralar."""
    reg_row = conn.execute("SELECT * FROM regions WHERE id = ?", (region_id,)).fetchone()
    if not reg_row:
        raise ValueError("Havza bulunamadı.")
    reg = dict(reg_row)
    crisis_set = get_crisis_set(conn)

    prev_prod = None
    if prev_product_id:
        pr = conn.execute("SELECT * FROM products WHERE id = ?", (prev_product_id,)).fetchone()
        if pr:
            prev_prod = dict(pr)

    rows = conn.execute(
        """SELECT r.id AS rule_id, r.region_id, r.product_id, r.is_primary_hub,
                  r.max_quota_decare, r.current_planned_decare,
                  p.name, p.icon, p.category, p.infra, p.family,
                  p.water_need_per_decare_m3, p.drought_tolerant, p.min_temp, p.max_temp,
                  p.yield_kg_per_decare, p.base_price_tl_per_kg, p.cost_tl_per_decare,
                  p.basin_subsidy_tl_per_decare, p.plant_months, p.harvest_months
           FROM region_product_rules r
           JOIN products p ON p.id = r.product_id
           WHERE r.region_id = ?""",
        (region_id,),
    ).fetchall()

    eff_bud = effective_budget(reg, rain_delta)
    candidates = []
    excluded_count = 0

    for row in rows:
        d = dict(row)
        prod_d = {**d, "id": d["product_id"]}
        if infra != "all" and prod_d["infra"] != infra:
            continue

        st = evaluate_rule_status(reg, prod_d, d, crisis_set, temp_delta, rain_delta)
        remaining = d["max_quota_decare"] - d["current_planned_decare"]
        fill_after = (d["current_planned_decare"] + area) / d["max_quota_decare"]
        water_need = area * prod_d["water_need_per_decare_m3"]
        limit = eff_bud * (1.0 if prod_d["drought_tolerant"] else WATER_CRITICAL)
        water_ok = (reg["used_water_m3"] + water_need) <= limit

        if st["code"] == "locked" or remaining < area or not water_ok:
            excluded_count += 1
            continue

        rot = evaluate_rotation(prev_prod, prod_d)
        econ = compute_crop_economics(
            prod_d, reg, d, area, fill_after,
            in_crisis=(d["product_id"] in crisis_set),
            switch_bonus=False,
            rotation_yield_factor=rot["yield_factor"],
        )

        # Fiyat şoku riski olmayanlar kesin öncelikli; hiç risksiz ürün yoksa düşük şoklu olanlar listelenir
        shock_free = econ["price_shock_pct"] == 0.0
        reasons = []
        if shock_free:
            reasons.append("İstikrarlı fiyat (%0 şok)")
        else:
            reasons.append(f"Düşük yığılma (-%{round(econ['price_shock_pct'])})")
        if d["is_primary_hub"]:
            reasons.append("Anavatan havzası primi")
        if prod_d["drought_tolerant"]:
            reasons.append("Kuraklığa dayanıklı")
        if rot["yield_factor"] > 1.0:
            reasons.append("Baklagil sonrası verim bonusu")
        if reg["livestock"] and prod_d["category"] == "yem":
            reasons.append("Yem bitkisi öncelikli desteği")

        candidates.append({
            "product_id": d["product_id"],
            "name": d["name"],
            "icon": d["icon"],
            "infra": d["infra"],
            "infra_label": INFRA_LABELS.get(d["infra"], d["infra"]),
            "is_primary_hub": bool(d["is_primary_hub"]),
            "drought_tolerant": bool(prod_d["drought_tolerant"]),
            "shock_free": shock_free,
            "price_shock_pct": econ["price_shock_pct"],
            "fill_after": round(fill_after, 4),
            "remaining_decare": round(remaining),
            "water_need_m3": round(water_need),
            "water_per_decare_m3": prod_d["water_need_per_decare_m3"],
            "net_expected_tl": econ["net_expected_tl"],
            "net_per_decare_tl": econ["net_per_decare_tl"],
            "subsidy_total_tl": econ["subsidy_total_tl"],
            "subsidy_per_decare_tl": econ["subsidy_per_decare_tl"],
            "tl_per_m3_water": econ["tl_per_m3_water"],
            "plant_months": prod_d["plant_months"],
            "harvest_months": prod_d["harvest_months"],
            "reasons": reasons[:3],
            "_sort": (0 if shock_free else 1, -econ["net_expected_tl"]),
        })

    candidates.sort(key=lambda c: c["_sort"])
    top3 = candidates[:3]
    for item in top3:
        item.pop("_sort", None)

    return {
        "region_id": region_id,
        "region_short": reg["short_name"],
        "region_name": reg["name"],
        "area_decare": area,
        "infra": infra,
        "total_eligible": len(candidates),
        "excluded_count": excluded_count,
        "recommendations": top3,
    }
