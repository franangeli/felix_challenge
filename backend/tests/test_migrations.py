from sqlalchemy import text

from tests.conftest import requires_db


@requires_db
def test_upgrade_creates_schemas_and_is_idempotent():
    from newstracker import db

    db.upgrade()
    db.upgrade()
    with db.get_engine().connect() as conn:
        schemas = set(conn.execute(text("select schema_name from information_schema.schemata")).scalars())
        assert {"ontology", "ops", "bronze", "silver", "gold"} <= schemas
        ext = conn.execute(text("select 1 from pg_extension where extname = 'vector'")).scalar()
        assert ext == 1
