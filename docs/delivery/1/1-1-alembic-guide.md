# 1-1 Alembic Guide (2026-03-15)

## Sources
- https://alembic.sqlalchemy.org/en/latest/tutorial.html
- https://alembic.sqlalchemy.org/en/latest/cookbook.html

## Key usage (official patterns)

1. Initialize migration environment once
- `alembic init alembic`
- Creates `alembic.ini`, `alembic/env.py`, `alembic/versions/`.

2. Configure metadata in `env.py`
- Set `target_metadata` to your SQLAlchemy metadata (for this project: `Base.metadata`).
- Use online migrations with engine/connection from config.

3. Create revisions
- `alembic revision -m "message"`
- Or autogenerate when metadata-driven diffs are desired:
  - `alembic revision --autogenerate -m "message"`

4. Apply migrations
- `alembic upgrade head`
- Rollback:
  - `alembic downgrade -1`
  - `alembic downgrade base`

5. Check DB at head (cookbook command support)
- `alembic current --check-heads`

## Notes for this repository
- We keep migrations in source control under `alembic/versions/`.
- We use a deterministic initial migration script to create all v1 tables.
- Runtime app startup should not implicitly mutate schema; migrations handle schema changes.
- For multi-tenant DB-per-tenant patterns, Alembic is typically run per database URL.

## Commands used in project docs
- `alembic upgrade head`
- `python scripts/seed_demo.py`
- `python scripts/smoke_test.py`
