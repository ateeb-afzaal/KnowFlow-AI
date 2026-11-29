from pathlib import Path
from dotenv import dotenv_values
from sqlalchemy.engine import make_url
from alembic.config import Config
from alembic import command

project_root = Path(__file__).resolve().parent

env_values = dotenv_values(project_root / ".env.test")
test_url = env_values.get("TEST_DATABASE_URL")

if not test_url:
    raise RuntimeError("TEST_DATABASE_URL is missing")

parsed_url = make_url(test_url)

if parsed_url.database != "knowflow_test_db":
    raise RuntimeError("Incorrect test database")

config = Config(str(project_root / "alembic.ini"))

config.attributes["database_url"] = test_url

command.upgrade(config, "head")

print("Test database migrations applied successfully")