from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    ForeignKey,
    DateTime,
    Enum,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import uuid

from app.db.enums import CallState, AIStatus

Base = declarative_base()


class Call(Base):
    __tablename__ = "calls"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    state = Column(Enum(CallState), nullable=False, default=CallState.IN_PROGRESS)
    last_sequence = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    packets = relationship("AudioPacket", back_populates="call", cascade="all, delete")
    ai_result = relationship(
        "AIResult", back_populates="call", uselist=False, cascade="all, delete"
    )


class AudioPacket(Base):
    __tablename__ = "audio_packets"

    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String, ForeignKey("calls.id"), nullable=False)
    sequence = Column(Integer, nullable=False)
    data = Column(String, nullable=False)
    timestamp = Column(Float, nullable=False)

    call = relationship("Call", back_populates="packets")

    __table_args__ = (
        UniqueConstraint("call_id", "sequence", name="uq_call_sequence"),
    )


class AIResult(Base):
    __tablename__ = "ai_results"

    id = Column(Integer, primary_key=True, index=True)
    call_id = Column(String, ForeignKey("calls.id"), unique=True)
    transcript = Column(String)
    sentiment = Column(String)
    status = Column(Enum(AIStatus), default=AIStatus.PENDING)
    retry_count = Column(Integer, default=0)

    call = relationship("Call", back_populates="ai_result")
