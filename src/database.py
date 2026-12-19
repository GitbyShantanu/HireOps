from sqlalchemy.engine.base import Engine
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv
import os

# Load variables from .env into OS environment (skipped automatically if env vars already exist on server).
load_dotenv()

# Environment madhun PostgreSQL database URL gheto.
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing in .env")

# Single app-wide Engine managing PostgreSQL driver (psycopg) and connection pool.
engine: Engine = create_engine(DATABASE_URL)

# Session factory: each HTTP request gets its own isolated Session (transaction workspace).
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,      # Do not flush pending ORM changes to DB automatically before queries.
    autocommit=False      # Require explicit db.commit() so failed operations can db.rollback() safely.
)


# Base class whose Base.metadata registry tracks all SQLAlchemy ORM models.
class Base(DeclarativeBase):
    pass


# Per-request Session generator: yields db to route, then closes in finally to return connection to pool.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()