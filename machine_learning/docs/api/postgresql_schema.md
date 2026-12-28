# Laravel persistence proposal

Use PostgreSQL with PostGIS and existing Laravel users. Adapt the user key type to the host application.

```sql
CREATE TABLE projects (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 user_id bigint NOT NULL REFERENCES users(id),
 site geography(Point,4326), currency char(3) CHECK(currency IN ('USD','KHR')),
 budget numeric(15,2) CHECK(budget>=0), reserve numeric(15,2) CHECK(reserve BETWEEN 0 AND budget)
);
CREATE INDEX projects_site ON projects USING gist(site);
CREATE TABLE screenings (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 project_id bigint NOT NULL REFERENCES projects(id),
 request_id uuid UNIQUE NOT NULL, idempotency_key uuid NOT NULL,
 engine_version text NOT NULL, dataset_version text NOT NULL,
 inputs jsonb NOT NULL, result jsonb NOT NULL, created_at timestamptz DEFAULT now(),
 UNIQUE(project_id,idempotency_key)
);
CREATE TABLE feedback (
 screening_id bigint REFERENCES screenings(id), category text, relevant boolean,
 satisfaction smallint CHECK(satisfaction BETWEEN 1 AND 5), PRIMARY KEY(screening_id,category)
);
```

Store longitude first in ST_MakePoint. Apply owner authorization to every query. Restrict retention of exact GPS and separate participant survey access. This draft has not been migrated.