-- Flood Alert Agent PH — Supabase / PostGIS schema (ready to apply)
-- Runtime MVP uses SQLite. Apply this file in the Supabase SQL editor when
-- promoting the store to Postgres + PostGIS.
--
-- Notes:
-- * lowercase snake_case identifiers
-- * bigint identity primary keys
-- * timestamptz timestamps
-- * geography columns in WGS84 (SRID 4326)
-- * RLS enabled; public read of published alerts, writes via service role

create extension if not exists postgis;

create table if not exists public.pipeline_runs (
    id bigint generated always as identity primary key,
    run_id text not null unique,
    scenario_id text not null,
    started_at timestamptz not null default now(),
    finished_at timestamptz,
    status text not null check (status in ('running', 'succeeded', 'failed')),
    alert_count integer not null default 0,
    notes text
);

create table if not exists public.basins (
    id bigint generated always as identity primary key,
    basin_id text not null unique,
    name text not null,
    region text not null,
    island_group text not null,
    susceptibility numeric(4, 3) not null check (susceptibility >= 0 and susceptibility <= 1),
    geom geography(multipolygon, 4326) not null
);

create table if not exists public.barangays (
    id bigint generated always as identity primary key,
    barangay_id text not null unique,
    basin_id text not null references public.basins(basin_id),
    name text not null,
    city text not null,
    province text not null,
    population integer not null check (population >= 0),
    geom geography(multipolygon, 4326) not null,
    centroid geography(point, 4326) not null
);

create table if not exists public.rainfall_observations (
    id bigint generated always as identity primary key,
    run_id text not null references public.pipeline_runs(run_id),
    station_id text not null,
    basin_id text not null references public.basins(basin_id),
    observed_at timestamptz not null,
    mm_24h numeric(8, 2) not null check (mm_24h >= 0),
    mm_72h numeric(8, 2) not null check (mm_72h >= 0),
    antecedent_7d numeric(8, 2) not null check (antecedent_7d >= 0),
    geom geography(point, 4326)
);

create table if not exists public.flood_extents (
    id bigint generated always as identity primary key,
    run_id text not null references public.pipeline_runs(run_id),
    extent_id text not null,
    basin_id text references public.basins(basin_id),
    source text not null default 'sample_synthetic',
    geom geography(multipolygon, 4326) not null,
    unique (run_id, extent_id)
);

create table if not exists public.basin_scores (
    id bigint generated always as identity primary key,
    run_id text not null references public.pipeline_runs(run_id),
    basin_id text not null references public.basins(basin_id),
    mm_24h numeric(8, 2) not null,
    mm_72h numeric(8, 2) not null,
    antecedent_7d numeric(8, 2) not null,
    max_risk_score numeric(6, 2) not null,
    mean_risk_score numeric(6, 2) not null,
    severity text not null check (severity in ('low', 'moderate', 'high', 'critical')),
    inundated_barangays integer not null default 0,
    flood_extent_overlap boolean not null default false,
    unique (run_id, basin_id)
);

create table if not exists public.barangay_scores (
    id bigint generated always as identity primary key,
    run_id text not null references public.pipeline_runs(run_id),
    barangay_id text not null references public.barangays(barangay_id),
    basin_id text not null references public.basins(basin_id),
    risk_score numeric(6, 2) not null,
    severity text not null check (severity in ('low', 'moderate', 'high', 'critical')),
    rainfall_score numeric(6, 2) not null,
    extent_score numeric(6, 2) not null,
    susceptibility_score numeric(6, 2) not null,
    exposure_score numeric(6, 2) not null,
    flood_overlap numeric(6, 4) not null,
    mm_24h numeric(8, 2) not null,
    mm_72h numeric(8, 2) not null,
    antecedent_7d numeric(8, 2) not null,
    inundated boolean not null default false,
    unique (run_id, barangay_id)
);

create table if not exists public.alerts (
    id bigint generated always as identity primary key,
    alert_id text not null unique,
    run_id text not null references public.pipeline_runs(run_id),
    barangay_id text not null references public.barangays(barangay_id),
    basin_id text not null references public.basins(basin_id),
    severity text not null check (severity in ('low', 'moderate', 'high', 'critical')),
    risk_score numeric(6, 2) not null,
    title text not null,
    advisory text not null,
    status text not null default 'preview' check (status in ('preview', 'queued', 'sent', 'cancelled')),
    created_at timestamptz not null default now()
);

create table if not exists public.advisories (
    id bigint generated always as identity primary key,
    run_id text not null unique references public.pipeline_runs(run_id),
    mode text not null,
    headline text not null,
    summary text not null,
    payload jsonb not null
);

create table if not exists public.dispatch_previews (
    id bigint generated always as identity primary key,
    run_id text not null unique references public.pipeline_runs(run_id),
    payload jsonb not null,
    created_at timestamptz not null default now()
);

create index if not exists basins_geom_gix on public.basins using gist (geom);
create index if not exists barangays_geom_gix on public.barangays using gist (geom);
create index if not exists barangays_basin_id_idx on public.barangays (basin_id);
create index if not exists rainfall_observations_run_id_idx on public.rainfall_observations (run_id);
create index if not exists rainfall_observations_basin_id_idx on public.rainfall_observations (basin_id);
create index if not exists flood_extents_run_id_idx on public.flood_extents (run_id);
create index if not exists flood_extents_geom_gix on public.flood_extents using gist (geom);
create index if not exists basin_scores_run_id_idx on public.basin_scores (run_id);
create index if not exists basin_scores_basin_id_idx on public.basin_scores (basin_id);
create index if not exists barangay_scores_run_id_idx on public.barangay_scores (run_id);
create index if not exists barangay_scores_barangay_id_idx on public.barangay_scores (barangay_id);
create index if not exists alerts_run_id_idx on public.alerts (run_id);
create index if not exists alerts_barangay_id_idx on public.alerts (barangay_id);
create index if not exists alerts_severity_idx on public.alerts (severity);

alter table public.pipeline_runs enable row level security;
alter table public.basins enable row level security;
alter table public.barangays enable row level security;
alter table public.rainfall_observations enable row level security;
alter table public.flood_extents enable row level security;
alter table public.basin_scores enable row level security;
alter table public.barangay_scores enable row level security;
alter table public.alerts enable row level security;
alter table public.advisories enable row level security;
alter table public.dispatch_previews enable row level security;

-- Published map layers and alerts are readable by anonymous clients.
create policy basins_public_read on public.basins
    for select to anon, authenticated using (true);
create policy barangays_public_read on public.barangays
    for select to anon, authenticated using (true);
create policy flood_extents_public_read on public.flood_extents
    for select to anon, authenticated using (true);
create policy basin_scores_public_read on public.basin_scores
    for select to anon, authenticated using (true);
create policy barangay_scores_public_read on public.barangay_scores
    for select to anon, authenticated using (true);
create policy alerts_public_read on public.alerts
    for select to anon, authenticated using (true);
create policy advisories_public_read on public.advisories
    for select to anon, authenticated using (true);

-- Pipeline writes stay on the service role (bypasses RLS). No anon insert policies.
