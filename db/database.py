import os
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, Text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "tickets.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(String(20), unique=True, nullable=False, index=True)
    merchant_id = Column(String(20), nullable=False, index=True)
    subject = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    category = Column(String(30), nullable=True)       # set after triage
    confidence = Column(Float, nullable=True)           # set after triage
    draft_reply = Column(Text, nullable=True)           # set after triage
    routing = Column(String(20), nullable=True)         # DRAFT | ESCALATE
    escalation_reason = Column(String(200), nullable=True)
    status = Column(String(20), nullable=False, default="pending")  # pending | drafted | escalated
    created_at = Column(DateTime, nullable=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
