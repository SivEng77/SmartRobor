-- Proposed PostgreSQL core. Run only on a separate migration target.
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE SCHEMA IF NOT EXISTS smartrobor_v4;
SET search_path TO smartrobor_v4,public;
CREATE TABLE entities(id text PRIMARY KEY, registration_id text UNIQUE, legal_type text, registration_status text, registered_date date, operating_status text DEFAULT 'UNVERIFIED');
CREATE TABLE source_records(source text, source_key text, entity_id text REFERENCES entities, snapshot text, collected timestamptz, updated timestamptz, source_url text, PRIMARY KEY(source,source_key,snapshot));
CREATE TABLE names(entity_id text REFERENCES entities, language text, display_name text NOT NULL, normalized text NOT NULL, PRIMARY KEY(entity_id,language,display_name));
CREATE INDEX normalized_search ON names USING gin(normalized gin_trgm_ops);
CREATE TABLE provinces(code integer PRIMARY KEY, name_en text, name_km text, boundary geometry(MultiPolygon,4326));
CREATE TABLE locations(id text PRIMARY KEY, entity_id text REFERENCES entities, province_code integer REFERENCES provinces, district text, commune text, location_precision text NOT NULL, source text, point geography(Point,4326), CHECK(point IS NULL OR location_precision IN ('VERIFIED_GPS','MAPPED_LOCATION')));
CREATE INDEX radius_search ON locations USING gist(point);
CREATE INDEX admin_search ON locations(province_code,district,commune);
CREATE TABLE activities(entity_id text REFERENCES entities, role text, code text, description text, PRIMARY KEY(entity_id,role,code,description));
CREATE TABLE mappings(code text, description text, category text, subcategory text, method text, confidence text, review_status text, PRIMARY KEY(code,description,category,subcategory));
CREATE TABLE matches(company_id text REFERENCES entities, location_id text REFERENCES locations, status text, score numeric CHECK(score BETWEEN 0 AND 100), evidence jsonb, PRIMARY KEY(company_id,location_id));
CREATE UNIQUE INDEX verified_parent ON matches(location_id) WHERE status='VERIFIED_MATCH';
CREATE TABLE reviews(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, company_id text, location_id text, reviewer_id uuid NOT NULL, decision text, reviewed_at timestamptz DEFAULT now(), FOREIGN KEY(company_id,location_id) REFERENCES matches);
CREATE VIEW branches AS SELECT company_id,location_id FROM matches WHERE status='VERIFIED_MATCH';