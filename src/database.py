from sqlalchemy.engine.base import Engine
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from dotenv import load_dotenv
import os

# .env file madhil variables environment madhye load karto.
load_dotenv()

# Environment madhun PostgreSQL database URL gheto.
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing in .env")

# Database connectivity ani connection pool manage karanyasathi Engine tayar karto.
engine: Engine = create_engine(DATABASE_URL)

# Engine vaprun database Session objects tayar karanyasathi factory.
SessionLocal = sessionmaker(
    bind=engine,          # Ya factory che sessions ha Engine vapartil.
    autoflush=False,      # Query chya aadhi pending changes automatic flush honar nahit.
    autocommit=False      # Changes save karanyasathi explicit commit() karava lagel.
)


# Saglya SQLAlchemy database models chi common parent class.
class Base(DeclarativeBase):
    pass


# Per-request Session generator: yields db to route, then closes in finally to prevent pool leaks.
def get_db():
    db = SessionLocal() 
    try:
        yield db 
    finally:
        db.close()