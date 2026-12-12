from event_platform.db.session import engine
from event_platform.db.base import create_tables

# Import models so they are registered with Base.metadata
import event_platform.models

create_tables(engine)

print("Database tables created successfully!")