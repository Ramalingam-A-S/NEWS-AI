from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# Connection string can be swapped to PostgreSQL in production via env var
DATABASE_URL = "sqlite:///./newsbot.db"  

# Engine explicitly accepts SQLite's cross-thread limitations for now
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class Article(Base):
    __tablename__ = "articles"

    id          = Column(Integer, primary_key=True, index=True)
    title       = Column(String, unique=True, index=True)  # Unique prevents duplicate tracking
    summary     = Column(Text)
    content     = Column(Text)
    image_url   = Column(String, nullable=True)
    poster_path = Column(String, nullable=True)
    status      = Column(String, default="pending")        # 'pending', 'generated', 'posted'
    created_at  = Column(DateTime, default=datetime.utcnow)

def init_db():
    """Create the physical tables if they do not yet exist."""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Dependency injection wrapper for FastAPI routes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
