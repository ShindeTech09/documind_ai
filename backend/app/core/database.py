from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
ROOT = Path(__file__).resolve().parents[3]
STORAGE = ROOT / 'storage'
UPLOADS = STORAGE / 'uploads'
UPLOADS.mkdir(parents=True, exist_ok=True)
engine = create_engine(f"sqlite:///{(STORAGE / 'documind_v2.db').as_posix()}", connect_args={'check_same_thread': False})
SessionLocal = sessionmaker(bind=engine)
class Base(DeclarativeBase): pass
def get_db():
    with SessionLocal() as db: yield db
