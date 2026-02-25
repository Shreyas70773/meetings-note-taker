"""
SQLAlchemy ORM models — maps to the data models in /docs/architecture.md.
"""

import uuid
import json
from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Column,
    String,
    Text,
    DateTime,
    Integer,
    ForeignKey,
    Enum,
    TypeDecorator,
    func,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


# --- Custom Types (SQLite-compatible) ---

class JSONType(TypeDecorator):
    """Platform-agnostic JSON column — stores as TEXT in SQLite, JSONB in Postgres."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            return json.dumps(value)
        return None

    def process_result_value(self, value, dialect):
        if value is not None:
            return json.loads(value)
        return None


# --- Enums ---

class PlatformType(str, PyEnum):
    ZOOM = "zoom"
    GOOGLE_MEET = "google_meet"
    TEAMS = "teams"


class MeetingStatus(str, PyEnum):
    PENDING = "pending"
    JOINING = "joining"
    IN_PROGRESS = "in_progress"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    COMPLETED = "completed"
    FAILED = "failed"


class EmailStatus(str, PyEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


# --- Models ---

class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    platform = Column(Enum(PlatformType), nullable=False)
    meeting_link = Column(String(2048), nullable=False)
    title = Column(String(500), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    status = Column(
        Enum(MeetingStatus),
        nullable=False,
        default=MeetingStatus.PENDING,
    )
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    transcript = relationship("Transcript", back_populates="meeting", uselist=False)
    notes = relationship("MeetingNotes", back_populates="meeting", uselist=False)
    attendees = relationship("Attendee", back_populates="meeting")
    email_logs = relationship("EmailLog", back_populates="meeting")

    def __repr__(self):
        return f"<Meeting {self.id} [{self.platform.value}] {self.status.value}>"


class Transcript(Base):
    __tablename__ = "transcripts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(
        String(36),
        ForeignKey("meetings.id"),
        nullable=False,
        unique=True,
    )
    raw_text = Column(Text, nullable=False)
    language = Column(String(50), nullable=True)
    segments = Column(JSONType, nullable=True)  # Timestamped segments
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    meeting = relationship("Meeting", back_populates="transcript")

    def __repr__(self):
        return f"<Transcript {self.id} for meeting {self.meeting_id}>"


class MeetingNotes(Base):
    __tablename__ = "meeting_notes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(
        String(36),
        ForeignKey("meetings.id"),
        nullable=False,
        unique=True,
    )
    summary = Column(Text, nullable=False)
    action_items = Column(JSONType, nullable=True)  # [{task, assignee, priority}]
    key_points = Column(JSONType, nullable=True)  # [string]
    screenshots = Column(JSONType, nullable=True)  # [{timestamp, path, description}]
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    meeting = relationship("Meeting", back_populates="notes")

    def __repr__(self):
        return f"<MeetingNotes {self.id} for meeting {self.meeting_id}>"


class Attendee(Base):
    __tablename__ = "attendees"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(
        String(36),
        ForeignKey("meetings.id"),
        nullable=False,
    )
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    role = Column(String(50), nullable=True)  # organizer, participant

    # Relationships
    meeting = relationship("Meeting", back_populates="attendees")
    email_logs = relationship("EmailLog", back_populates="attendee")

    def __repr__(self):
        return f"<Attendee {self.name} ({self.email})>"


class EmailLog(Base):
    __tablename__ = "email_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    meeting_id = Column(
        String(36),
        ForeignKey("meetings.id"),
        nullable=False,
    )
    attendee_id = Column(
        String(36),
        ForeignKey("attendees.id"),
        nullable=False,
    )
    status = Column(
        Enum(EmailStatus),
        nullable=False,
        default=EmailStatus.PENDING,
    )
    subject = Column(String(500), nullable=True)
    body_preview = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    meeting = relationship("Meeting", back_populates="email_logs")
    attendee = relationship("Attendee", back_populates="email_logs")

    def __repr__(self):
        return f"<EmailLog {self.id} [{self.status.value}]>"
