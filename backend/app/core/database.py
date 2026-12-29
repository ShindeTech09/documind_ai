from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import sqlite3
import sqlite_vec
ROOT = Path(__file__).resolve().parents[3]
STORAGE = ROOT / 'storage'
UPLOADS = STORAGE / 'uploads'
UPLOADS.mkdir(parents=True, exist_ok=True)
engine = create_engine(
    f"sqlite:///{(STORAGE / 'documind_v2.db').as_posix()}",
    connect_args={'check_same_thread': False},
)

@event.listens_for(engine, "connect")
def load_sqlite_vec(dbapi_connection, _connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        dbapi_connection.enable_load_extension(True)
        sqlite_vec.load(dbapi_connection)
        dbapi_connection.enable_load_extension(False)
SessionLocal = sessionmaker(bind=engine)
class Base(DeclarativeBase): pass
def get_db():
    with SessionLocal() as db: yield db
