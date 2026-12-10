"""FastAPI v1 Uç Noktaları — Bölgesel Tarımsal Üretim Planlama API."""
from __future__ import annotations

import csv
import io
import json
import re
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response

from app.core.config import CATEGORY_LABELS, FAMILY_LABELS, INFRA_LABELS, PRIMARY_HUB_BONUS_TL, FEED_SUPPORT_BONUS_TL, WATER_CRITICAL
from app.core.security import create_access_token, get_current_user, hash_password, require_roles, verify_password
from app.db.database import db_session, reset_db
from app.schemas.schemas import (
    AdminRegionWaterUpdateRequest,
    AdminRuleUpdateRequest,
    CreatePlanRequest,
    CrisisToggleRequest,
    FarmerVerifyRequest,
    LoginRequest,
    PlannerDecisionRequest,
    RecommendRequest,
    RegisterFarmerRequest,
    SimulateRequest,
)
from app.services.rule_engine import (
    evaluate_rule_status,
    get_allowed_products_for_region,
    get_crisis_set,
    recommend_top_crops,
    serialize_region,
    simulate_plan,
)

EDEVLET_CKS_PATTERN = re.compile(r"^(CKS-202[67]-[A-Z0-9]{4,}|TURKVET-[A-Z0-9]{4,}|TR\d{8,})$", re.IGNORECASE)

router = APIRouter(prefix="/api/v1", tags=["HavzaPlan v1"])


def _serialize_user(row) -> dict:
    return {
        "id": row["id"],
        "username": row["username"],
        "full_name": row["full_name"],
        "email": row["email"],
        "role": row["role"],
        "region_id": row["region_id"],
        "cks_number": row["cks_number"],
        "cks_document_name": row["cks_document_name"],
        "verification_status": row["verification_status"],
    }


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
    user_info = _serialize_user(row)
    token = create_access_token(user_info)
    return {"access_token": token, "token_type": "bearer", "user": user_info}


@router.post("/auth/register", tags=["Kimlik Doğrulama"])
def register_farmer(req: RegisterFarmerRequest):
    """Yeni çiftçi kaydı oluşturur (ÇKS/TÜRKVET + opsiyonel belge + simüle e-Devlet doğrulaması)."""
    email = req.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Geçerli bir e-posta adresi girin.")
    cks_clean = req.cks_number.strip().upper()
    if len(cks_clean) < 4:
        raise HTTPException(status_code=400, detail="Geçerli bir ÇKS Barkod No veya TÜRKVET İşletme No girin.")

    with db_session() as conn:
        reg = conn.execute("SELECT id FROM regions WHERE id = ?", (req.region_id,)).fetchone()
        if not reg:
            raise HTTPException(status_code=400, detail="Seçilen havza geçersiz.")

        exists = conn.execute("SELECT id FROM users WHERE LOWER(email) = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="Bu e-posta adresiyle kayıtlı bir hesap zaten var.")

        # E-postadan benzersiz kullanıcı adı türet
        base_un = re.sub(r"[^a-z0-9]", "", email.split("@")[0])[:24] or "ciftci"
        username = base_un
        suffix = 1
        while conn.execute("SELECT id FROM users WHERE LOWER(username) = ?", (username,)).fetchone():
            suffix += 1
            username = f"{base_un}{suffix}"

        auto_verified = bool(req.auto_edevlet and EDEVLET_CKS_PATTERN.match(cks_clean))
        v_status = "verified" if auto_verified else "pending"

        cur = conn.execute(
            """INSERT INTO users
               (username, full_name, email, password_hash, role, region_id,
                cks_number, cks_document_name, cks_document_data, verification_status)
               VALUES (?, ?, ?, ?, 'farmer', ?, ?, ?, ?, ?)""",
            (
                username,
                req.full_name.strip(),
                email,
                hash_password(req.password),
                req.region_id,
                cks_clean,
                (req.cks_document_name or "").strip() or None,
                req.cks_document_data or None,
                v_status,
            ),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()

    user_info = _serialize_user(row)
    token = create_access_token(user_info)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_info,
        "auto_verified": auto_verified,
        "message": (
            "e-Devlet ÇKS doğrulaması başarılı! Hesabınız anında onaylandı."
            if auto_verified
            else "Kaydınız alındı. ÇKS / TÜRKVET onayından sonra ekim planı oluşturabilirsiniz."
        ),
    }


@router.get("/auth/me", tags=["Kimlik Doğrulama"])
def auth_me(current_user: dict = Depends(get_current_user)):
    """Aktif JWT oturumunun güncel kullanıcı ve ÇKS doğrulama bilgisini döner."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (int(current_user["sub"]),)).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Kullanıcı bulunamadı.")
    return _serialize_user(row)


@router.get("/users")
def list_users():
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, username, full_name, email, role, region_id, cks_number, verification_status FROM users ORDER BY id"
        ).fetchall()
        return [dict(r) for r in rows]


@router.get("/farmers/pending", tags=["Çiftçi Doğrulama"])
def list_farmers_for_review(_user: dict = Depends(require_roles("planner", "admin"))):
    """Planlamacı / Yönetici için onay bekleyen ve kayıtlı çiftçileri listeler."""
    with db_session() as conn:
        rows = conn.execute(
            """SELECT u.id, u.username, u.full_name, u.email, u.region_id,
                      r.short_name AS region_short, u.cks_number, u.cks_document_name,
                      CASE WHEN u.cks_document_data IS NOT NULL AND LENGTH(u.cks_document_data) > 0 THEN 1 ELSE 0 END AS has_document,
                      u.verification_status, u.created_at
               FROM users u
               LEFT JOIN regions r ON r.id = u.region_id
               WHERE u.role = 'farmer'
               ORDER BY CASE u.verification_status WHEN 'pending' THEN 0 WHEN 'rejected' THEN 1 ELSE 2 END, u.id DESC"""
        ).fetchall()
        return [dict(r) for r in rows]


@router.get("/farmers/{user_id}/document", tags=["Çiftçi Doğrulama"])
def get_farmer_document(user_id: int, _user: dict = Depends(require_roles("planner", "admin"))):
    """Yüklenen ÇKS / TÜRKVET belgesini önizleme için döner."""
    with db_session() as conn:
        row = conn.execute(
            "SELECT id, full_name, cks_number, cks_document_name, cks_document_data FROM users WHERE id = ? AND role = 'farmer'",
            (user_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Çiftçi bulunamadı.")
    return {
        "user_id": row["id"],
        "full_name": row["full_name"],
        "cks_number": row["cks_number"],
        "document_name": row["cks_document_name"],
        "document_data": row["cks_document_data"],
    }


@router.patch("/farmers/{user_id}/verify", tags=["Çiftçi Doğrulama"])
def verify_farmer(
    user_id: int,
    req: FarmerVerifyRequest,
    _user: dict = Depends(require_roles("planner", "admin")),
):
    """Planlamacı / Yönetici çiftçinin ÇKS kaydını onaylar veya reddeder."""
    with db_session() as conn:
        row = conn.execute("SELECT id, full_name, role FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or row["role"] != "farmer":
            raise HTTPException(status_code=404, detail="Çiftçi hesabı bulunamadı.")
        new_status = "verified" if req.decision == "approve" else "rejected"
        conn.execute("UPDATE users SET verification_status = ? WHERE id = ?", (new_status, user_id))
        return {"user_id": user_id, "full_name": row["full_name"], "verification_status": new_status}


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


@router.get("/provinces", tags=["İl & İlçe"])
def list_provinces():
    """81 ili, ilçe sayılarını ve ana havza bağlantılarını listeler."""
    with db_session() as conn:
        rows = conn.execute(
            """SELECT p.id, p.name, p.primary_region_id,
                      r.short_name AS primary_region_short,
                      COUNT(d.id) AS district_count
               FROM provinces p
               JOIN regions r ON r.id = p.primary_region_id
               LEFT JOIN districts d ON d.province_id = p.id
               GROUP BY p.id, p.name, p.primary_region_id, r.short_name
               ORDER BY p.id"""
        ).fetchall()
        return [dict(r) for r in rows]


@router.get("/provinces/{province_id}/districts", tags=["İl & İlçe"])
def list_province_districts(province_id: int):
    """Seçilen ilin tüm ilçelerini, bağlı havzalarını ve öne çıkan ürünlerini döner."""
    with db_session() as conn:
        prov = conn.execute(
            "SELECT id, name, primary_region_id FROM provinces WHERE id = ?",
            (province_id,),
        ).fetchone()
        if not prov:
            raise HTTPException(status_code=404, detail="İl bulunamadı.")
        rows = conn.execute(
            """SELECT d.id, d.name, d.province_id, d.province_name,
                      d.region_id, r.name AS region_name, r.short_name AS region_short,
                      d.is_featured, d.featured_products, d.primary_crops,
                      d.lat, d.lon
               FROM districts d
               JOIN regions r ON r.id = d.region_id
               WHERE d.province_id = ?
               ORDER BY d.is_featured DESC, d.name""",
            (province_id,),
        ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["is_featured"] = bool(item.get("is_featured"))
            for col in ("featured_products", "primary_crops"):
                try:
                    item[col] = json.loads(item.get(col) or "[]")
                except Exception:
                    item[col] = []
            out.append(item)
        return out


@router.get("/districts", tags=["İl & İlçe"])
def list_districts(
    province_id: int | None = Query(None, ge=1, le=81),
    region_id: str | None = Query(None),
    q: str | None = Query(None, max_length=60),
    limit: int = Query(1000, ge=1, le=1000),
):
    """Türkiye'nin 973 ilçesini il, havza veya arama metnine göre filtreler."""
    clauses = []
    params: list = []
    if province_id is not None:
        clauses.append("d.province_id = ?")
        params.append(province_id)
    if region_id:
        clauses.append("d.region_id = ?")
        params.append(region_id)
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        clauses.append("(LOWER(d.name) LIKE ? OR LOWER(d.province_name) LIKE ? OR LOWER(r.short_name) LIKE ?)")
        params.extend([like, like, like])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order = "ORDER BY d.province_id, d.name"
    if q and q.strip():
        order = "ORDER BY CASE WHEN LOWER(d.name) LIKE ? THEN 0 WHEN LOWER(d.province_name) LIKE ? THEN 1 ELSE 2 END, d.province_id, d.name"
        params.extend([f"{q.strip().lower()}%", f"{q.strip().lower()}%"])
    params.append(limit)
    with db_session() as conn:
        rows = conn.execute(
            f"""SELECT d.id, d.region_id, r.short_name AS region_short, r.name AS region_name,
                       d.province_id, d.province_name, d.name, d.area_km2, d.population,
                       d.altitude, d.is_coastal, d.lat, d.lon, d.primary_crops,
                       d.is_featured, d.featured_products
                FROM districts d
                JOIN regions r ON r.id = d.region_id
                {where}
                {order}
                LIMIT ?""",
            params,
        ).fetchall()
        out = []
        for row in rows:
            item = dict(row)
            item["is_featured"] = bool(item.get("is_featured"))
            for col in ("primary_crops", "featured_products"):
                try:
                    item[col] = json.loads(item.get(col) or "[]")
                except Exception:
                    item[col] = []
            out.append(item)
        return out


@router.get("/districts/{district_id}", tags=["İl & İlçe (973)"])
def get_district_detail(
    district_id: str,
    temp_delta: float = Query(0.0, ge=0.0, le=5.0),
    rain_delta: float = Query(0.0, ge=-60.0, le=20.0),
):
    """Seçilen ilçenin profilini ve bağlı olduğu havzanın ürün kotalarını döner."""
    with db_session() as conn:
        row = conn.execute(
            """SELECT d.*, r.short_name AS region_short, r.name AS region_name
               FROM districts d JOIN regions r ON r.id = d.region_id
               WHERE d.id = ?""",
            (district_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="İlçe bulunamadı.")
        dist = dict(row)
        try:
            dist["primary_crops"] = json.loads(dist["primary_crops"] or "[]")
        except Exception:
            dist["primary_crops"] = []
        basin_data = get_allowed_products_for_region(conn, dist["region_id"], temp_delta, rain_delta)
        return {"district": dist, **basin_data}


@router.post("/plans/recommend", tags=["Akıllı Öneri"])
def api_recommend_crops(req: RecommendRequest):
    """Seçilen havza, dönüm ve altyapı için fiyat şoku riski olmayan en avantajlı 3 ürünü sıralar."""
    with db_session() as conn:
        try:
            return recommend_top_crops(
                conn,
                region_id=req.region_id,
                area=req.area_decare,
                infra=req.infra,
                prev_product_id=req.prev_product_id,
                temp_delta=req.temp_delta,
                rain_delta=req.rain_delta,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))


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
        u_row = conn.execute("SELECT verification_status, full_name FROM users WHERE id = ?", (user_id,)).fetchone()
        if user_role == "farmer" and (not u_row or u_row["verification_status"] != "verified"):
            raise HTTPException(
                status_code=403,
                detail="ÇKS / TÜRKVET kaydınız henüz onaylanmadı. Yönetici veya Planlamacı onayından sonra ekim planı oluşturabilirsiniz.",
            )
        farmer_name = req.farmer_name.strip() or (u_row["full_name"] if u_row else current_user["full_name"])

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
        pending_farmers = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'farmer' AND verification_status = 'pending'").fetchone()[0]
        total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        total_districts = conn.execute("SELECT COUNT(*) FROM districts").fetchone()[0]

        # Hero canlı sayaçları (Kıyı Akdeniz Muz, Kıyı Akdeniz Limon, Doğu Akdeniz Muz)
        hero_keys = [("orta_akdeniz", "muz"), ("orta_akdeniz", "limon"), ("dogu_akdeniz", "muz")]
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
            "total_districts": total_districts,
            "total_products": total_products,
            "total_rules": len(rules),
            "total_planned_decare": round(total_planned),
            "locked_rules": red_c,
            "warning_rules": yellow_c,
            "active_rules": green_c,
            "active_crises": len(crisis_set),
            "dry_mode_regions": sum(1 for r in regions if r["dry_mode"]),
            "pending_plans": pending_plans,
            "pending_farmers": pending_farmers,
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
                "focus_region": "dogu_akdeniz",
                "focus_product": "muz",
                "focus_area": 26,
                "message": "Muz krizi aktif: Doğu Akdeniz (Hatay/Adana) ikincil izinleri kilitlendi, yalnızca Kıyı Akdeniz (Mersin/Antalya) açık.",
            }
        if scenario_name == "drought":
            conn.execute(
                "UPDATE regions SET used_water_m3 = MAX(used_water_m3, annual_water_budget_m3 * 0.88) WHERE id = 'buyuk_menderes'"
            )
            return {
                "scenario": "drought",
                "focus_region": "buyuk_menderes",
                "message": "Kuraklık kısıtı: Kıyı Ege Havzası %88 su kullanımına ulaştı → kuru tarım modu.",
            }
        if scenario_name == "rush":
            conn.execute(
                "UPDATE region_product_rules SET current_planned_decare = max_quota_decare WHERE region_id = 'orta_karadeniz' AND product_id = 'findik'"
            )
            return {
                "scenario": "rush",
                "focus_region": "orta_karadeniz",
                "focus_product": "findik",
                "focus_area": 50,
                "message": "Fındık yığılması: Orta Karadeniz fındık kotası %100 doldu, ikame ürünler devrede.",
            }
        raise HTTPException(status_code=404, detail="Bilinmeyen senaryo.")


@router.get("/plans/{plan_id}/certificate", tags=["İzin Belgesi"])
def get_plan_certificate(plan_id: int, request: Request):
    """Onaylanan ekim planı için resmî Ekim İzin & Su Tahsis Belgesi verilerini döner."""
    with db_session() as conn:
        row = conn.execute(
            """SELECT p.*, r.name AS region_name, r.short_name AS region_short, r.livestock,
                      pr.name AS product_name, pr.icon AS product_icon, pr.category,
                      pr.basin_subsidy_tl_per_decare, pr.plant_months, pr.harvest_months,
                      u.cks_number, u.email AS farmer_email,
                      rl.is_primary_hub
               FROM production_plans p
               JOIN regions r ON r.id = p.region_id
               JOIN products pr ON pr.id = p.product_id
               LEFT JOIN users u ON u.id = p.user_id
               LEFT JOIN region_product_rules rl ON rl.region_id = p.region_id AND rl.product_id = p.product_id
               WHERE p.id = ?""",
            (plan_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Ekim planı bulunamadı.")
    if row["approval_status"] not in ("approved", "warning_approved"):
        raise HTTPException(status_code=409, detail="Yalnızca onaylanmış ekim planları için izin belgesi düzenlenebilir.")

    sub_per_da = float(row["basin_subsidy_tl_per_decare"])
    if row["is_primary_hub"]:
        sub_per_da += PRIMARY_HUB_BONUS_TL
    if row["livestock"] and row["category"] == "yem":
        sub_per_da += FEED_SUPPORT_BONUS_TL
    if row["price_shock_pct"] >= 25.0:
        sub_per_da = round(sub_per_da * 0.35)
    total_subsidy = round(sub_per_da * float(row["area_decare"]))

    doc_code = f"HZP-{row['season_year']}-{row['id']:06d}"
    base_url = str(request.base_url).rstrip("/")
    verify_url = f"{base_url}/api/v1/verify/{doc_code}"

    return {
        "doc_code": doc_code,
        "verify_url": verify_url,
        "plan_id": row["id"],
        "farmer_name": row["farmer_name"],
        "cks_number": row["cks_number"] or "CKS-2026-330418",
        "region_name": row["region_name"],
        "region_short": row["region_short"],
        "product_name": row["product_name"],
        "product_icon": row["product_icon"],
        "area_decare": row["area_decare"],
        "season_year": row["season_year"],
        "allocated_water_m3": round(row["calculated_water_m3"]),
        "subsidy_per_decare_tl": round(sub_per_da),
        "total_subsidy_tl": total_subsidy,
        "estimated_net_profit_tl": round(row["estimated_net_profit_tl"]),
        "approval_status": row["approval_status"],
        "approval_label": "Tam Onaylı · Dengeli Arz" if row["approval_status"] == "approved" else "İl Planlamacısı Onaylı (Uyarılı)",
        "plant_months": row["plant_months"],
        "harvest_months": row["harvest_months"],
        "created_at": row["created_at"],
    }


@router.get("/verify/{doc_code}", tags=["İzin Belgesi"])
def verify_certificate(doc_code: str):
    """QR kod üzerinden belge doğrulama uç noktası."""
    m = re.match(r"^HZP-(\d{4})-(\d{6})$", doc_code.strip().upper())
    if not m:
        raise HTTPException(status_code=404, detail="Belge kodu geçersiz.")
    plan_id = int(m.group(2))
    with db_session() as conn:
        row = conn.execute(
            """SELECT p.id, p.farmer_name, p.area_decare, p.season_year, p.calculated_water_m3,
                      p.approval_status, p.created_at, r.name AS region_name, pr.name AS product_name
               FROM production_plans p
               JOIN regions r ON r.id = p.region_id
               JOIN products pr ON pr.id = p.product_id
               WHERE p.id = ?""",
            (plan_id,),
        ).fetchone()
    if not row or row["approval_status"] not in ("approved", "warning_approved"):
        raise HTTPException(status_code=404, detail="Onaylı belge kaydı bulunamadı.")
    return {
        "valid": True,
        "doc_code": doc_code.upper(),
        "farmer_name": row["farmer_name"],
        "region": row["region_name"],
        "product": row["product_name"],
        "area_donum": row["area_decare"],
        "allocated_water_m3": round(row["calculated_water_m3"]),
        "season": row["season_year"],
        "status": row["approval_status"],
        "issued_at": row["created_at"],
    }


@router.get("/reports/plans.csv", tags=["Raporlar (CSV)"])
def export_plans_csv(_user: dict = Depends(require_roles("planner", "admin"))):
    """Kayıtlı tüm ekim planlarını Excel uyumlu (UTF-8 BOM) CSV olarak indirir."""
    with db_session() as conn:
        rows = conn.execute(
            """SELECT p.id, p.season_year, p.farmer_name, u.cks_number,
                      r.name AS region_name, pr.name AS product_name,
                      p.area_decare, p.calculated_water_m3, p.saved_water_m3,
                      p.price_shock_pct, p.estimated_net_profit_tl,
                      p.approval_status, p.reviewer_note, p.created_at
               FROM production_plans p
               JOIN regions r ON r.id = p.region_id
               JOIN products pr ON pr.id = p.product_id
               LEFT JOIN users u ON u.id = p.user_id
               ORDER BY p.id DESC"""
        ).fetchall()

    buf = io.StringIO()
    buf.write("\ufeff")  # Excel Türkçe karakter uyumu için UTF-8 BOM
    writer = csv.writer(buf)
    writer.writerow([
        "Plan ID", "Sezon", "Çiftçi", "ÇKS / TÜRKVET No", "Havza", "Ürün",
        "Alan (Dönüm)", "Su İhtiyacı (m3)", "Kurtarılan Su (m3)",
        "Fiyat Şoku (%)", "Tahmini Net Kazanç (TL)", "Onay Durumu", "Not", "Tarih",
    ])
    status_tr = {
        "approved": "Onaylandı",
        "warning_approved": "Uyarılı Onay",
        "pending": "Onay Bekliyor",
        "rejected": "Reddedildi",
    }
    for r in rows:
        writer.writerow([
            r["id"], r["season_year"], r["farmer_name"], r["cks_number"] or "",
            r["region_name"], r["product_name"], round(r["area_decare"]),
            round(r["calculated_water_m3"]), round(r["saved_water_m3"]),
            r["price_shock_pct"], round(r["estimated_net_profit_tl"]),
            status_tr.get(r["approval_status"], r["approval_status"]),
            r["reviewer_note"] or "", r["created_at"],
        ])

    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="havzaplan_ekim_planlari.csv"'},
    )


@router.get("/reports/quotas.csv", tags=["Raporlar (CSV)"])
def export_quotas_csv(
    temp_delta: float = Query(0.0, ge=0.0, le=5.0),
    rain_delta: float = Query(0.0, ge=-60.0, le=20.0),
    _user: dict = Depends(require_roles("planner", "admin")),
):
    """Tüm havza kota doluluk ve su bütçesi özetini Excel uyumlu CSV olarak indirir."""
    with db_session() as conn:
        regions = conn.execute("SELECT id FROM regions").fetchall()
        buf = io.StringIO()
        buf.write("\ufeff")
        writer = csv.writer(buf)
        writer.writerow([
            "Havza", "Havza Su Kullanımı (%)", "Etkin Su Bütçesi (m3)",
            "Ürün", "Bölge Statüsü", "Kota Tavanı (Dönüm)", "Planlanan (Dönüm)",
            "Kalan Kota (Dönüm)", "Doluluk (%)", "Durum", "Fiyat Şoku Riski (%)",
            "Su Tüketimi (m3/Dönüm)",
        ])
        for reg in regions:
            detail = get_allowed_products_for_region(conn, reg["id"], temp_delta, rain_delta)
            rg = detail["region"]
            for p in detail["products"]:
                writer.writerow([
                    rg["name"], round(rg["water_pct"] * 100, 1), round(rg["effective_water_budget_m3"]),
                    p["name"], "Anavatan" if p["is_primary_hub"] else "İkincil",
                    round(p["max_quota_decare"]), round(p["current_planned_decare"]),
                    round(p["remaining_decare"]), round(p["fill"] * 100, 1),
                    p["status_label"], p["price_shock_pct"], round(p["water_need_per_decare_m3"]),
                ])

    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="havzaplan_kota_ozeti.csv"'},
    )
