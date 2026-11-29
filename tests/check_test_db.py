from conftest import test_engine
from sqlalchemy import text

with test_engine.connect() as connection:
    result = connection.execute(text("SELECT current_database()"))
    assert result.scalar() == "knowflow_test_db"

print("Connected to the correct test database")