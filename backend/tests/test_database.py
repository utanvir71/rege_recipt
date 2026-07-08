from sqlalchemy import text

from app.core.config import Settings
from app.db.session import create_database_engine


def test_sqlite_engine_can_execute_basic_query():
    settings = Settings(database_url="sqlite:///:memory:")
    engine = create_database_engine(settings)

    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar_one()

    assert result == 1
