
# Import Python utilities for configuring paths and logging.
import os
import sys
from logging.config import fileConfig

# Import Alembic configuration and migration context.
from alembic import context

# Import SQLAlchemy tools for database connections.
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

# Add the application's src directory to Python's import path.
# This allows Alembic to import our event_platform package.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

# Load our existing application configuration.
from event_platform.core.config import settings

# Import the SQLAlchemy declarative Base.
from event_platform.db.base import Base

# Import models so SQLAlchemy registers them in Base.metadata.
import event_platform.models

# Access the Alembic configuration object.
config = context.config

# Configure Python logging using alembic.ini.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Give Alembic access to our application's database schema.
target_metadata = Base.metadata

# Retrieve the database URL from our application settings.
# Escaping percent signs prevents ConfigParser interpolation issues.
database_url = settings.DATABASE_URL.replace("%", "%%")


def run_migrations_offline():
    # Configure migrations without creating a live database connection.
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    # Execute the migration inside a transaction.
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    # Create a database engine using the application's database URL.
    # NullPool avoids keeping connections open after migrations finish.
    connectable = create_engine(
        settings.DATABASE_URL,
        poolclass=NullPool,
    )

    # Establish a database connection.
    with connectable.connect() as connection:
        # Configure Alembic to compare the database with our SQLAlchemy models.
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        # Execute migrations inside a transaction.
        with context.begin_transaction():
            context.run_migrations()


# Choose the appropriate migration mode.
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
