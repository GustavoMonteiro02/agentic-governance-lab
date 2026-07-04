"""Run local Alembic migrations from Python.

Usage:
    python -m scripts.db_migrate
"""
from alembic.config import Config
from alembic import command


def main() -> None:
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")
    print("Database migrated to head.")


if __name__ == "__main__":
    main()
