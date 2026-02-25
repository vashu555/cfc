from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings
engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def apply_runtime_migrations():
    # Lightweight SQLite-only migration for local development.
    if not settings.DATABASE_URL.startswith("sqlite"):
        return

    with engine.begin() as conn:
        table_info = conn.execute(text("PRAGMA table_info(users)")).fetchall()
        if not table_info:
            return

        columns = {row[1] for row in table_info}
        if "first_name" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN first_name VARCHAR"))
        if "last_name" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN last_name VARCHAR"))
        if "phone_number" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone_number VARCHAR"))
        if "is_customer" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN is_customer BOOLEAN DEFAULT 0"))
        if "is_introducer" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN is_introducer BOOLEAN DEFAULT 0"))
        if "default_dashboard" not in columns:
            conn.execute(text("ALTER TABLE users ADD COLUMN default_dashboard VARCHAR DEFAULT 'customer'"))

        conn.execute(text("UPDATE users SET is_customer = 1 WHERE role = 'customer'"))
        conn.execute(text("UPDATE users SET is_introducer = 1 WHERE role = 'introducer'"))
        conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_phone_number ON users (phone_number)"))

        lead_table_info = conn.execute(text("PRAGMA table_info(leads)")).fetchall()
        if lead_table_info:
            lead_columns = {row[1] for row in lead_table_info}
            if "first_name" not in lead_columns:
                conn.execute(text("ALTER TABLE leads ADD COLUMN first_name VARCHAR"))
            if "last_name" not in lead_columns:
                conn.execute(text("ALTER TABLE leads ADD COLUMN last_name VARCHAR"))
            if "email" not in lead_columns:
                conn.execute(text("ALTER TABLE leads ADD COLUMN email VARCHAR"))
            if "phone_number" not in lead_columns:
                conn.execute(text("ALTER TABLE leads ADD COLUMN phone_number VARCHAR"))
            if "remarks" not in lead_columns:
                conn.execute(text("ALTER TABLE leads ADD COLUMN remarks TEXT"))


def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()
