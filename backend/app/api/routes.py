"""FastAPI v1 Uç Noktaları — Bölgesel Tarımsal Üretim Planlama API."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import CATEGORY_LABELS, FAMILY_LABELS, INFRA_LABELS, WATER_CRITICAL
from app.core.security import create_access_token, get_current_user, require_roles, verify_password
from app.db.database import db_session, reset_db
from app.schemas.schemas import (
    AdminRegionWaterUpdateRequest,
    AdminRuleUpdateRequest,
    CreatePlanRequest,
    CrisisToggleRequest,
    LoginRequest,
    PlannerDecisionRequest,
    SimulateRequest,
)
from app.services.rule_engine import (
    evaluate_rule_status,
    get_allowed_products_for_region,
    get_crisis_set,
    is_dry_mode,
    serialize_region,
    simulate_plan,
)

router = APIRouter(prefix="/api/v1", tags=["HavzaPlan v1"])


@router.post("/auth/login", tags=["Kimlik Doğrulama"])
def login(req: LoginRequest):
    """Kullanıcı adı (veya e-posta) ve şifre ile giriş yapar, JWT döner."""
    ident = req.username.strip().lower()
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE LOWER(username) = ? OR LOWER(email) = ?",
            (ident, ident),
        ).fetchone()
    if not row or not verify_password(req.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Kullanıcı adı veya şifre hatalı.")
    user_info = {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"],
        "email": row["email"],
        "role": row["role"],
    }
    token = create_access_token(user_info)
    return {"access_token": token, "token_type": "bearer", "user": user_info}


@router.get("/auth/me", tags=["Kimlik Doğrulama"])
def auth_me(current_user: dict = Depends(get_current_user)):
    """Aktif JWT oturumunun kullanıcı bilgisini döner."""
    return {
        "id": int(current_user["sub"]),
        "username": current_user["username"],
        "full_name": current_user["full_name"],
        "email": current_user["email"],
        "role": current_user["role"],
    }


@router.get("/users")
def list_users():
    with db_session() as conn:
        rows = conn.execute("SELECT id, username, full_name, email, role FROM users ORDER BY id").fetchall()
        return [dict(r) for r in rows]


@router.get("/products")
def list_products():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["drought_tolerant"] = bool(d["drought_tolerant"])
            d["category_label"] = CATEGORY_LABELS.get(d["category"], d["category"])
            d["infra_label"] = INFRA_LABELS.get(d["infra"], d["infra"])
            d["family_label"] = FAMILY_LABELS.get(d["family"], d["family"])
            out.append(d)
        return out


@router.get("/regions")
def list_regions(
    temp_delta: float = Query(0.0, ge=0.0, le=5.0),
    rain_delta: float = Query(0.0, ge=-60.0, le=20.0),
):
    """Tüm havzaları, su bütçelerini ve durumlarını listeler."""
    with db_session() as conn:
        crisis_set = get_crisis_set(conn)
        rows = conn.execute("SELECT * FROM regions").fetchall()
        return [serialize_region(conn, r, crisis_set, temp_delta, rain_delta) for r in rows]


@router.get("/regions/{region_id}/allowed-products")
def region_allowed_products(
    region_id: str,
    temp_delta: float = Query(0.0, ge=0.0, le=5.0),
    rain_delta: float = Query(0.0, ge=-60.0, le=20.0),
):
    """Seçilen havzada izinli ürünleri ve kota doluluklarını getirir."""
    with db_session() as conn:
        res = get_allowed_products_for_region(conn, region_id, temp_delta, rain_delta)
        if not res:
            raise HTTPException(status_code=404, detail="Havza bulunamadı.")
        return res


@router.post("/plans/simulate")
def api_simulate_plan(req: SimulateRequest):
    """Ekim planını kaydetmeden önce kota, su bütçesi, münavebe ve fiyat şoku kontrolü yapar."""
    with db_session() as conn:
        try:
            return simulate_plan(
                conn,
                region_id=req.region_id,
                product_id=req.product_id,
                area=req.area_decare,
                prev_product_id=req.prev_product_id,
                temp_delta=req.temp_delta,
                rain_delta=req.rain_delta,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))


@router.get("/plans")
def list_plans():
    """Kayıtlı ve onay bekleyen ekim planlarını listeler."""
    with db_session() as conn:
        rows = conn.execute(
            """SELECT p.*, r.short_name AS region_short, r.name AS region_name,
                      pr.name AS product_name, pr.icon AS product_icon,
                      prev.name AS prev_product_name
               FROM production_plans p
               JOIN regions r ON r.id = p.region_id
               JOIN products pr ON pr.id = p.product_id
               LEFT JOIN products prev ON prev.id = p.prev_product_id
               ORDER BY p.id DESC"""
        ).fetchall()
        return [dict(r) for r in rows]


@router.post("/plans")
def create_plan(req: CreatePlanRequest, current_user: dict = Depends(get_current_user)):
    """Yeni üretim planı oluşturur; onaylanan planları kotadan ve su bütçesinden düşer."""
    with db_session() as conn:
        sim = simulate_plan(
            conn,
            region_id=req.region_id,
            product_id=req.product_id,
            area=req.area_decare,
            prev_product_id=req.prev_product_id,
            temp_delta=req.temp_delta,
            rain_delta=req.rain_delta,
        )
        if sim["level"] == "rejected" or not sim["rule"]:
            raise HTTPException(status_code=409, detail="Plan kural motorundan geçemedi; kaydedilemez.")

        saved_now = 0.0
        if req.swapped_from_product_id and req.swapped_from_product_id != req.product_id:
            old_p = conn.execute(
                "SELECT water_need_per_decare_m3 FROM products WHERE id = ?",
                (req.swapped_from_product_id,),
            ).fetchone()
            new_p = conn.execute(
                "SELECT water_need_per_decare_m3 FROM products WHERE id = ?",
                (req.product_id,),
            ).fetchone()
            if old_p and new_p:
                saved_now = max(0.0, (old_p["water_need_per_decare_m3"] - new_p["water_need_per_decare_m3"]) * req.area_decare)

        user_role = current_user["role"]
        user_id = int(current_user["sub"])
        farmer_name = req.farmer_name.strip() or current_user["full_name"]

        # Çiftçi rolünde uyarılı (yığılma) planlar Planlamacı onay kuyruğuna düşer
        needs_review = (user_role == "farmer" and sim["level"] == "warning")
        approval_status = "pending" if needs_review else ("warning_approved" if sim["level"] == "warning" else "approved")
        note = "Yığılma uyarısı — il planlamacı onayı bekliyor." if needs_review else None

        cur = conn.execute(
            """INSERT INTO production_plans
               (user_id, farmer_name, region_id, product_id, prev_product_id, area_decare,
                season_year, calculated_water_m3, saved_water_m3, estimated_net_profit_tl,
                price_shock_pct, approval_status, reviewer_note)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                farmer_name,
                req.region_id,
                req.product_id,
                req.prev_product_id,
                req.area_decare,
                req.season_year,
                sim["water_need_m3"],
                saved_now,
                sim["economics"]["net_expected_tl"],
                sim["economics"]["price_shock_pct"],
                approval_status,
                note,
            ),
        )
        plan_id = cur.lastrowid

        if not needs_review:
            conn.execute(
                "UPDATE region_product_rules SET current_planned_decare = current_planned_decare + ? WHERE id = ?",
                (req.area_decare, sim["rule"]["id"]),
            )
            conn.execute(
                "UPDATE regions SET used_water_m3 = used_water_m3 + ? WHERE id = ?",
                (sim["water_need_m3"], req.region_id),
            )
            if saved_now > 0:
                conn.execute(
                    "UPDATE app_metrics SET val = val + ? WHERE key = 'saved_water_m3'",
                    (saved_now,),
                )

        return {
            "id": plan_id,
            "approval_status": approval_status,
            "needs_review": needs_review,
            "saved_water_m3": round(saved_now),
            "water_need_m3": sim["water_need_m3"],
            "estimated_net_profit_tl": sim["economics"]["net_expected_tl"],
        }


@router.delete("/plans/{plan_id}")
def delete_plan(plan_id: int, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        plan = conn.execute("SELECT * FROM production_plans WHERE id = ?", (plan_id,)).fetchone()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan bulunamadı.")
        if current_user["role"] == "farmer" and plan["user_id"] != int(current_user["sub"]):
            raise HTTPException(status_code=403, detail="Çiftçi yalnızca kendi oluşturduğu planları silebilir.")

        if plan["approval_status"] in ("approved", "warning_approved"):
            conn.execute(
                """UPDATE region_product_rules
                   SET current_planned_decare = MAX(0, current_planned_decare - ?)
                   WHERE region_id = ? AND product_id = ?""",
                (plan["area_decare"], plan["region_id"], plan["product_id"]),
            )
            conn.execute(
                "UPDATE regions SET used_water_m3 = MAX(0, used_water_m3 - ?) WHERE id = ?",
                (plan["calculated_water_m3"], plan["region_id"]),
            )
            if plan["saved_water_m3"] > 0:
                conn.execute(
                    "UPDATE app_metrics SET val = MAX(0, val - ?) WHERE key = 'saved_water_m3'",
                    (plan["saved_water_m3"],),
                )

        conn.execute("DELETE FROM production_plans WHERE id = ?", (plan_id,))
        return {"deleted": plan_id}


@router.patch("/planner/plans/{plan_id}/decision")
def planner_decision(
    plan_id: int,
    req: PlannerDecisionRequest,
    _user: dict = Depends(require_roles("planner", "admin")),
):
    """İl Planlamacısı bekleyen ekim planını onaylar veya reddeder."""
    with db_session() as conn:
        plan = conn.execute("SELECT * FROM production_plans WHERE id = ?", (plan_id,)).fetchone()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan bulunamadı.")
        if plan["approval_status"] != "pending":
            raise HTTPException(status_code=409, detail="Bu plan zaten sonuçlandırılmış.")

        if req.decision == "approve":
            sim = simulate_plan(conn, plan["region_id"], plan["product_id"], plan["area_decare"])
            if sim["level"] == "rejected" or not sim["rule"]:
                raise HTTPException(status_code=409, detail="Güncel kota/su limitleri bu planın onaylanmasına izin vermiyor.")
            conn.execute(
                "UPDATE region_product_rules SET current_planned_decare = current_planned_decare + ? WHERE id = ?",
                (plan["area_decare"], sim["rule"]["id"]),
            )
            conn.execute(
                "UPDATE regions SET used_water_m3 = used_water_m3 + ? WHERE id = ?",
                (plan["calculated_water_m3"], plan["region_id"]),
            )
            new_status = "warning_approved"
            note = req.note or "İl planlamacısı tarafından uyarılı olarak onaylandı."
        else:
            new_status = "rejected"
            note = req.note or "Yığılma / fiyat şoku riski nedeniyle reddedildi; alternatif ürün önerildi."

        conn.execute(
            "UPDATE production_plans SET approval_status = ?, reviewer_note = ? WHERE id = ?",
            (new_status, note, plan_id),
        )
        return {"id": plan_id, "approval_status": new_status, "reviewer_note": note}


@router.get("/admin/crisis")
def list_crisis_items():
    """Birden fazla havzada yetiştirilen ürünleri ve kriz modu durumlarını döner."""
    with db_session() as conn:
        crisis_set = get_crisis_set(conn)
        rows = conn.execute(
            """SELECT r.product_id, p.name, p.icon, r.is_primary_hub, rg.short_name
               FROM region_product_rules r
               JOIN products p ON p.id = r.product_id
               JOIN regions rg ON rg.id = r.region_id"""
        ).fetchall()
        grouped: dict[str, dict] = {}
        for r in rows:
            pid = r["product_id"]
            if pid not in grouped:
                grouped[pid] = {
                    "product_id": pid,
                    "name": r["name"],
                    "icon": r["icon"],
                    "primary_hubs": [],
                    "secondary_regions": [],
                    "active": pid in crisis_set,
                }
            if r["is_primary_hub"]:
                grouped[pid]["primary_hubs"].append(r["short_name"])
            else:
                grouped[pid]["secondary_regions"].append(r["short_name"])

        items = [v for v in grouped.values() if len(v["primary_hubs"]) + len(v["secondary_regions"]) >= 2]
        items.sort(key=lambda x: (0 if x["product_id"] == "muz" else 1, x["name"]))
        return items


@router.patch("/admin/rules/{product_id}/crisis-mode")
def toggle_crisis_mode(
    product_id: str,
    req: CrisisToggleRequest,
    _user: dict = Depends(require_roles("admin")),
):
    """Arz fazlası durumunda ikincil bölgeleri kilitleyip ana havzayı aktif tutar (yalnızca Yönetici)."""
    with db_session() as conn:
        prod = conn.execute("SELECT id, name FROM products WHERE id = ?", (product_id,)).fetchone()
        if not prod:
            raise HTTPException(status_code=404, detail="Ürün bulunamadı.")
        conn.execute(
            """INSERT INTO crisis_flags (product_id, active, updated_at)
               VALUES (?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(product_id) DO UPDATE SET active = excluded.active, updated_at = CURRENT_TIMESTAMP""",
            (product_id, 1 if req.active else 0),
        )
        affected = conn.execute(
            "SELECT COUNT(*) FROM region_product_rules WHERE product_id = ? AND is_primary_hub = 0",
            (product_id,),
        ).fetchone()[0]
        return {"product_id": product_id, "product_name": prod["name"], "active": req.active, "affected_secondary": affected}


@router.patch("/admin/rules/{rule_id}")
def admin_update_rule(
    rule_id: int,
    req: AdminRuleUpdateRequest,
    _user: dict = Depends(require_roles("admin")),
):
    """Yönetici bir havza-ürün kotasının maksimum dekar limitini günceller."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM region_product_rules WHERE id = ?", (rule_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Kota kuralı bulunamadı.")
        conn.execute(
            "UPDATE region_product_rules SET max_quota_decare = ? WHERE id = ?",
            (req.max_quota_decare, rule_id),
        )
        return {"rule_id": rule_id, "max_quota_decare": req.max_quota_decare}


@router.patch("/admin/regions/{region_id}/water")
def admin_update_region_water(
    region_id: str,
    req: AdminRegionWaterUpdateRequest,
    _user: dict = Depends(require_roles("admin")),
):
    """Yönetici havzanın yıllık kullanılabilir su bütçesini günceller."""
    with db_session() as conn:
        row = conn.execute("SELECT id FROM regions WHERE id = ?", (region_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Havza bulunamadı.")
        conn.execute(
            "UPDATE regions SET annual_water_budget_m3 = ? WHERE id = ?",
            (req.annual_water_budget_m3, region_id),
        )
        return {"region_id": region_id, "annual_water_budget_m3": req.annual_water_budget_m3}


@router.get("/dashboard/water-savings")
def dashboard_water_savings(
    temp_delta: float = Query(0.0, ge=0.0, le=5.0),
    rain_delta: float = Query(0.0, ge=-60.0, le=20.0),
):
    """Planlı üretim ile kurtarılan su miktarı, kota dağılımı ve havza verimlilik özetini döner."""
    with db_session() as conn:
        saved_row = conn.execute("SELECT val FROM app_metrics WHERE key = 'saved_water_m3'").fetchone()
        saved_m3 = saved_row["val"] if saved_row else 0.0
        crisis_set = get_crisis_set(conn)

        regions = [serialize_region(conn, r, crisis_set, temp_delta, rain_delta) for r in conn.execute("SELECT * FROM regions").fetchall()]
        rules = conn.execute(
            """SELECT r.*, p.name, p.icon, p.category, p.infra, p.family,
                      p.water_need_per_decare_m3, p.drought_tolerant, p.min_temp, p.max_temp,
                      p.yield_kg_per_decare, p.base_price_tl_per_kg, p.cost_tl_per_decare,
                      p.basin_subsidy_tl_per_decare, p.plant_months, p.harvest_months
               FROM region_product_rules r JOIN products p ON p.id = r.product_id"""
        ).fetchall()
        reg_map = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM regions").fetchall()}

        green_c = yellow_c = red_c = 0
        total_planned = 0.0
        for row in rules:
            d = dict(row)
            prod_d = {**d, "id": d["product_id"]}
            st = evaluate_rule_status(reg_map[d["region_id"]], prod_d, d, crisis_set, temp_delta, rain_delta)
            total_planned += d["current_planned_decare"]
            if st["code"] == "locked":
                red_c += 1
            elif st["code"] == "warning":
                yellow_c += 1
            else:
                green_c += 1

        pending_plans = conn.execute("SELECT COUNT(*) FROM production_plans WHERE approval_status = 'pending'").fetchone()[0]
        total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]

        # Hero canlı sayaçları (Anamur Muz, Anamur Domates, Ege Muz, İç Anadolu su)
        hero_keys = [("akdeniz", "muz"), ("akdeniz", "domates"), ("ege", "muz")]
        hero_meters = []
        for reg_id, prod_id in hero_keys:
            r_row = conn.execute(
                """SELECT r.*, p.name, p.icon, p.category, p.infra, p.family,
                          p.water_need_per_decare_m3, p.drought_tolerant, p.min_temp, p.max_temp
                   FROM region_product_rules r JOIN products p ON p.id = r.product_id
                   WHERE r.region_id = ? AND r.product_id = ?""",
                (reg_id, prod_id),
            ).fetchone()
            if r_row:
                d = dict(r_row)
                prod_d = {**d, "id": d["product_id"]}
                st = evaluate_rule_status(reg_map[reg_id], prod_d, d, crisis_set, temp_delta, rain_delta)
                hero_meters.append({
                    "region_id": reg_id,
                    "region_short": reg_map[reg_id]["short_name"],
                    "product_id": prod_id,
                    "name": d["name"],
                    "icon": d["icon"],
                    "fill": round(st["fill"], 4),
                    "status_label": st["label"],
                    "status_color": st["color"],
                })

        return {
            "saved_water_m3": round(saved_m3),
            "total_regions": len(regions),
            "total_products": total_products,
            "total_rules": len(rules),
            "total_planned_decare": round(total_planned),
            "locked_rules": red_c,
            "warning_rules": yellow_c,
            "active_rules": green_c,
            "active_crises": len(crisis_set),
            "dry_mode_regions": sum(1 for r in regions if r["dry_mode"]),
            "pending_plans": pending_plans,
            "hero_meters": hero_meters,
            "basin_efficiency": sorted(
                [
                    {
                        "id": r["id"],
                        "short_name": r["short_name"],
                        "tl_per_m3": r["water_efficiency_tl_per_m3"],
                        "water_pct": r["water_pct"],
                        "water_color": r["water_color"],
                        "used_water_m3": r["used_water_m3"],
                    }
                    for r in regions
                ],
                key=lambda x: x["tl_per_m3"],
                reverse=True,
            ),
            "water_critical_threshold": WATER_CRITICAL,
        }


@router.post("/scenarios/{scenario_name}")
def run_scenario(scenario_name: str, _user: dict = Depends(require_roles("admin"))):
    """Faz 5 hazır senaryo testleri (yalnızca Yönetici)."""
    if scenario_name == "reset":
        reset_db()
        return {"scenario": "reset", "message": "Demo verileri başlangıç durumuna sıfırlandı."}

    with db_session() as conn:
        if scenario_name == "banana":
            conn.execute(
                """INSERT INTO crisis_flags (product_id, active, updated_at)
                   VALUES ('muz', 1, CURRENT_TIMESTAMP)
                   ON CONFLICT(product_id) DO UPDATE SET active = 1, updated_at = CURRENT_TIMESTAMP"""
            )
            return {
                "scenario": "banana",
                "focus_region": "ege",
                "focus_product": "muz",
                "focus_area": 300,
                "message": "Muz krizi aktif: Ege ve GAP ikincil izinleri kilitlendi, yalnızca Anamur açık.",
            }
        if scenario_name == "drought":
            conn.execute(
                "UPDATE regions SET used_water_m3 = MAX(used_water_m3, annual_water_budget_m3 * 0.88) WHERE id = 'ege'"
            )
            return {
                "scenario": "drought",
                "focus_region": "ege",
                "message": "Kuraklık kısıtı: Ege havzası %88 su kullanımına ulaştı → kuru tarım modu.",
            }
        if scenario_name == "rush":
            conn.execute(
                "UPDATE region_product_rules SET current_planned_decare = max_quota_decare WHERE region_id = 'karadeniz' AND product_id = 'findik'"
            )
            return {
                "scenario": "rush",
                "focus_region": "karadeniz",
                "focus_product": "findik",
                "focus_area": 500,
                "message": "Fındık yığılması: Karadeniz fındık kotası %100 doldu, ikame ürünler devrede.",
            }
        raise HTTPException(status_code=404, detail="Bilinmeyen senaryo.")
