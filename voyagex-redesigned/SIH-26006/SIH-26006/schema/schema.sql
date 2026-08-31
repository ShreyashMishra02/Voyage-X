-- PS-26006 Freight Forecasting & Vessel Chartering System
-- Schema: Supabase / PostgreSQL
-- NOTE: All data loaded into these tables for the hackathon MVP is
-- SYNTHETIC / DEMO DATA unless explicitly documented otherwise.

-- ============================================================
-- ports
-- ============================================================
CREATE TABLE ports (
    port_id           SERIAL PRIMARY KEY,
    port_name         TEXT UNIQUE NOT NULL,
    country           TEXT NOT NULL,
    role              TEXT NOT NULL CHECK (role IN ('origin', 'destination')),
    max_draft_m       NUMERIC(5,2) NOT NULL CHECK (max_draft_m > 0),
    max_loa_m         NUMERIC(6,2) NOT NULL CHECK (max_loa_m > 0),
    max_beam_m        NUMERIC(5,2) NOT NULL CHECK (max_beam_m > 0),
    handling_rate_tpd NUMERIC(10,2) NOT NULL CHECK (handling_rate_tpd > 0),
    congestion_index  NUMERIC(4,3) NOT NULL CHECK (congestion_index BETWEEN 0 AND 1)
);

-- ============================================================
-- cargo_types  (NEW table — added Phase 4 correction)
-- ============================================================
CREATE TABLE cargo_types (
    cargo_type                 TEXT PRIMARY KEY,
    stowage_factor_m3_per_ton  NUMERIC(5,3) NOT NULL CHECK (stowage_factor_m3_per_ton > 0),
    density_class              TEXT NOT NULL,
    rate_index                 NUMERIC(4,2) NOT NULL CHECK (rate_index > 0)
    -- rate_index and stowage_factor_m3_per_ton are documented synthetic /
    -- engineering-approximation values (see data_generation script),
    -- NOT measured market data.
);

-- ============================================================
-- vessels  (one row per vessel class for the MVP)
-- ============================================================
CREATE TABLE vessels (
    vessel_type    TEXT PRIMARY KEY,
    capacity_dwt   INTEGER NOT NULL CHECK (capacity_dwt > 0),
    draft_m        NUMERIC(5,2) NOT NULL CHECK (draft_m > 0),
    loa_m          NUMERIC(6,2) NOT NULL CHECK (loa_m > 0),
    beam_m         NUMERIC(5,2) NOT NULL CHECK (beam_m > 0),
    daily_cost_usd NUMERIC(10,2) NOT NULL CHECK (daily_cost_usd > 0),
    grain_capacity_m3 INTEGER NOT NULL CHECK (grain_capacity_m3 > 0)
    -- grain_capacity_m3 added Phase 4: volumetric/cubic capacity, needed to
    -- correctly reject bulky/low-density cargo (e.g. Grain) that would
    -- exceed the vessel's hold volume before it exceeds its DWT limit.
);

-- ============================================================
-- routes
-- ============================================================
CREATE TABLE routes (
    id                   SERIAL PRIMARY KEY,
    origin_port          TEXT NOT NULL REFERENCES ports(port_name),
    destination_port     TEXT NOT NULL REFERENCES ports(port_name),
    distance_nm          NUMERIC(8,1) NOT NULL CHECK (distance_nm > 0),
    transit_days         NUMERIC(5,2) NOT NULL CHECK (transit_days > 0),
    typical_vessel_type  TEXT REFERENCES vessels(vessel_type),
    UNIQUE (origin_port, destination_port)
);

-- ============================================================
-- freight_history
-- NOTE (Phase 4 correction): vessel_type was REMOVED — it must never be
-- a forecasting-model feature. cargo_type was ADDED so cargo_type
-- meaningfully participates in enrichment/forecasting/feasibility.
-- ============================================================
CREATE TABLE freight_history (
    id                    SERIAL PRIMARY KEY,
    date                  DATE NOT NULL,
    origin_port           TEXT NOT NULL REFERENCES ports(port_name),
    destination_port      TEXT NOT NULL REFERENCES ports(port_name),
    cargo_type            TEXT NOT NULL REFERENCES cargo_types(cargo_type),
    freight_rate_usd_ton  NUMERIC(8,2) NOT NULL CHECK (freight_rate_usd_ton > 0),
    trade_route           TEXT NOT NULL
);
CREATE INDEX idx_freight_history_date ON freight_history(date);
CREATE INDEX idx_freight_history_route_cargo ON freight_history(origin_port, destination_port, cargo_type);

-- ============================================================
-- market_data
-- ============================================================
CREATE TABLE market_data (
    date               DATE PRIMARY KEY,
    bunker_price       NUMERIC(8,2) NOT NULL CHECK (bunker_price > 0),
    commodity_price    NUMERIC(8,2) NOT NULL CHECK (commodity_price > 0),
    baltic_index       NUMERIC(8,2) NOT NULL CHECK (baltic_index > 0),
    supply_indicator   NUMERIC(5,3) NOT NULL,
    demand_indicator   NUMERIC(5,3) NOT NULL
);

-- ============================================================
-- operations  (idle / deadheading inputs)
-- ============================================================
CREATE TABLE operations (
    id                         SERIAL PRIMARY KEY,
    vessel_type                TEXT NOT NULL REFERENCES vessels(vessel_type),
    port                       TEXT NOT NULL REFERENCES ports(port_name),
    expected_turnaround_days   NUMERIC(5,2) NOT NULL CHECK (expected_turnaround_days > 0),
    next_employment_available  BOOLEAN NOT NULL,
    ballast_distance_nm        NUMERIC(8,1) NOT NULL CHECK (ballast_distance_nm >= 0),
    estimated_idle_days        NUMERIC(5,2) NOT NULL CHECK (estimated_idle_days >= 0)
);
CREATE INDEX idx_operations_vessel_port ON operations(vessel_type, port);

-- ============================================================
-- weather_risk
-- ============================================================
CREATE TABLE weather_risk (
    id                     SERIAL PRIMARY KEY,
    date                   DATE NOT NULL,
    location               TEXT NOT NULL REFERENCES ports(port_name),
    weather_risk_index     NUMERIC(4,3) NOT NULL CHECK (weather_risk_index BETWEEN 0 AND 1),
    disruption_probability NUMERIC(4,3) NOT NULL CHECK (disruption_probability BETWEEN 0 AND 1),
    UNIQUE (date, location)
);
CREATE INDEX idx_weather_risk_date_location ON weather_risk(date, location);
