from sqlalchemy.orm import declarative_base

# Base is the foundation for our database models. SQLAlchemy uses it to keep track of the models and their corresponding tables.

Base = declarative_base()

def create_tables(engine):
    Base.metadata.create_all(bind=engine)