from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from event_platform.core.config import settings

engine = create_engine(settings.DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)