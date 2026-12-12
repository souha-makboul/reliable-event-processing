from sqlalchemy.orm import declarative_base

# Base is the foundation for our database models. SQLAlchemy uses it to keep track of the models and their corresponding tables.

# Create the shared base class used by all database models.
# Alembic uses its metadata to detect database schema changes.
Base = declarative_base()
