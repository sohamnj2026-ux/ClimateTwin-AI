import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.exc import OperationalError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SQLITE_PATH = os.path.join(BASE_DIR, "climatetwin.db")

Base = declarative_base()

# Database URL resolution with fallback
DATABASE_URL = os.getenv("DATABASE_URL")
ACTIVE_DB_TYPE = "sqlite"
engine = None
SessionLocal = None


def get_engine():
    global engine, ACTIVE_DB_TYPE
    if engine is not None:
        return engine

    db_url = os.getenv("DATABASE_URL")

    # Try PostgreSQL first if DATABASE_URL is configured
    if db_url:
        if db_url.startswith("postgres://"):
            db_url = db_url.replace("postgres://", "postgresql://", 1)

        try:
            pg_engine = create_engine(
                db_url,
                pool_pre_ping=True,
                pool_recycle=300
            )
            # Test connection
            with pg_engine.connect() as conn:
                pass
            engine = pg_engine
            ACTIVE_DB_TYPE = "postgresql"
            print("Connected to PostgreSQL database.")
            return engine
        except Exception as err:
            print(f"PostgreSQL connection failed ({err}). Falling back to local SQLite.")

    # SQLite fallback
    sqlite_url = f"sqlite:///{DEFAULT_SQLITE_PATH}"
    engine = create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False}
    )
    ACTIVE_DB_TYPE = "sqlite"
    print(f"Connected to SQLite database: {sqlite_url}")
    return engine


def get_session():
    global SessionLocal
    if SessionLocal is None:
        eng = get_engine()
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=eng)
    return SessionLocal()


def init_db():
    eng = get_engine()
    # Import all models before create_all
    import models
    Base.metadata.create_all(bind=eng)
    print(f"Database tables initialized successfully ({ACTIVE_DB_TYPE}).")
