-- PostgreSQL Şeması — Bölgesel Tarımsal Üretim Planlama ve Kota Yönetim Sistemi
-- Yerel geliştirmede uygulama varsayılan olarak aynı şemayla SQLite kullanır.

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) UNIQUE NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(24) NOT NULL CHECK (role IN ('farmer', 'planner', 'admin')),
    region_id VARCHAR(32) REFERENCES regions(id),
    cks_number VARCHAR(64),
    cks_document_name VARCHAR(180),
    cks_document_data TEXT,
    verification_status VARCHAR(24) NOT NULL DEFAULT 'verified' CHECK (verification_status IN ('pending', 'verified', 'rejected')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS regions (
    id VARCHAR(32) PRIMARY KEY,
    name VARCHAR(160) NOT NULL,
    short_name VARCHAR(48) NOT NULL,
    climate_type VARCHAR(120) NOT NULL,
    annual_water_budget_m3 DOUBLE PRECISION NOT NULL,
    used_water_m3 DOUBLE PRECISION NOT NULL DEFAULT 0,
    avg_altitude INTEGER NOT NULL,
    avg_summer_temp DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    focus VARCHAR(160) NOT NULL,
    livestock INTEGER DEFAULT 0,
    cash_restricted BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS products (
    id VARCHAR(32) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    icon VARCHAR(16) NOT NULL,
    category VARCHAR(32) NOT NULL,
    infra VARCHAR(32) NOT NULL,
    family VARCHAR(32) NOT NULL,
    water_need_per_decare_m3 DOUBLE PRECISION NOT NULL,
    drought_tolerant BOOLEAN NOT NULL DEFAULT FALSE,
    min_temp DOUBLE PRECISION NOT NULL,
    max_temp DOUBLE PRECISION NOT NULL,
    yield_kg_per_decare DOUBLE PRECISION NOT NULL,
    base_price_tl_per_kg DOUBLE PRECISION NOT NULL,
    cost_tl_per_decare DOUBLE PRECISION NOT NULL,
    basin_subsidy_tl_per_decare DOUBLE PRECISION NOT NULL DEFAULT 0,
    plant_months VARCHAR(64) NOT NULL,
    harvest_months VARCHAR(64) NOT NULL
);

CREATE TABLE IF NOT EXISTS region_product_rules (
    id SERIAL PRIMARY KEY,
    region_id VARCHAR(32) NOT NULL REFERENCES regions(id) ON DELETE CASCADE,
    product_id VARCHAR(32) NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    is_primary_hub BOOLEAN NOT NULL DEFAULT FALSE,
    max_quota_decare DOUBLE PRECISION NOT NULL,
    current_planned_decare DOUBLE PRECISION NOT NULL DEFAULT 0,
    status VARCHAR(24) NOT NULL DEFAULT 'active',
    UNIQUE(region_id, product_id)
);

CREATE TABLE IF NOT EXISTS crisis_flags (
    product_id VARCHAR(32) PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,
    active BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS production_plans (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    farmer_name VARCHAR(120) NOT NULL,
    region_id VARCHAR(32) NOT NULL REFERENCES regions(id),
    product_id VARCHAR(32) NOT NULL REFERENCES products(id),
    prev_product_id VARCHAR(32) REFERENCES products(id),
    area_decare DOUBLE PRECISION NOT NULL,
    season_year INTEGER NOT NULL,
    calculated_water_m3 DOUBLE PRECISION NOT NULL,
    saved_water_m3 DOUBLE PRECISION NOT NULL DEFAULT 0,
    estimated_net_profit_tl DOUBLE PRECISION NOT NULL DEFAULT 0,
    price_shock_pct DOUBLE PRECISION NOT NULL DEFAULT 0,
    approval_status VARCHAR(32) NOT NULL,
    reviewer_note TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS provinces (
    id INTEGER PRIMARY KEY,
    name VARCHAR(64) UNIQUE NOT NULL,
    primary_region_id VARCHAR(32) NOT NULL REFERENCES regions(id)
);

CREATE TABLE IF NOT EXISTS districts (
    id VARCHAR(96) PRIMARY KEY,
    region_id VARCHAR(32) NOT NULL REFERENCES regions(id) ON DELETE CASCADE,
    province_id INTEGER NOT NULL REFERENCES provinces(id) ON DELETE CASCADE,
    province_name VARCHAR(64) NOT NULL,
    name VARCHAR(80) NOT NULL,
    area_km2 INTEGER NOT NULL DEFAULT 0,
    population INTEGER NOT NULL DEFAULT 0,
    altitude INTEGER NOT NULL DEFAULT 0,
    is_coastal BOOLEAN NOT NULL DEFAULT FALSE,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    primary_crops TEXT NOT NULL DEFAULT '[]',
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    featured_products TEXT NOT NULL DEFAULT '[]'
);

CREATE INDEX IF NOT EXISTS idx_districts_region ON districts(region_id);
CREATE INDEX IF NOT EXISTS idx_districts_province ON districts(province_id);
CREATE INDEX IF NOT EXISTS idx_districts_name ON districts(name);
