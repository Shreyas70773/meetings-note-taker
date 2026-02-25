"""
Pydantic schemas for API request/response validation.
"""

from datetime import datetime
from typing import Optional
from enum import Enum

from pydantic import BaseModel, Field


# --- Enums ---

class PlatformType(str, Enum):
    ZOOM = "zoom"
    GOOGLE_MEET = "google_meet"
    TEAMS = "teams"


class MeetingStatus(str, Enum):
    PENDING = "pending"
    JOINING = "joining"
    IN_PROGRESS = "in_progress"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    COMPLETED = "completed"
    FAILED = "failed"


# --- Meeting Schemas ---

class MeetingCreate(BaseModel):
    """Request body: submit a meeting link."""
    meeting_link: str = Field(..., description="Zoom, Google Meet, or Teams meeting link")
    title: Optional[str] = Field(None, description="Optional meeting title")

    model_config = {"json_schema_extra": {
        "examples": [{
            "meeting_link": "https://zoom.us/j/1234567890",
            "title": "Sprint Planning"
        }]
    }}


class MeetingResponse(BaseModel):
    """Response: meeting details."""
    id: str
    platform: PlatformType
    meeting_link: str
    title: Optional[str]
    status: MeetingStatus
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    duration_minutes: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class MeetingListResponse(BaseModel):
    """Response: list of meetings."""
    meetings: list[MeetingResponse]
    total: int


# --- Transcript Schemas ---

class TranscriptSegment(BaseModel):
    """A single timestamped segment of transcription."""
    start: float
    end: float
    text: str
    speaker: Optional[str] = None
    language: Optional[str] = None


class TranscriptResponse(BaseModel):
    """Response: full transcript for a meeting."""
    id: str
    meeting_id: str
    raw_text: str
    language: Optional[str]
    segments: Optional[list[TranscriptSegment]]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Notes Schemas ---

class ActionItem(BaseModel):
    """A single action item / TODO from the meeting."""
    task: str
    assignee: Optional[str] = None
    priority: Optional[str] = None  # high, medium, low
    due_date: Optional[str] = None


class MeetingNotesResponse(BaseModel):
    """Response: structured meeting notes."""
    id: str
    meeting_id: str
    summary: str
    action_items: Optional[list[ActionItem]]
    key_points: Optional[list[str]]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Attendee Schemas ---

class AttendeeCreate(BaseModel):
    """Request: add an attendee to a meeting."""
    name: str
    email: Optional[str] = None
    role: Optional[str] = None


class AttendeeResponse(BaseModel):
    """Response: attendee details."""
    id: str
    meeting_id: str
    name: str
    email: Optional[str]
    role: Optional[str]

    model_config = {"from_attributes": True}


# --- Email Schemas ---

class SendEmailsRequest(BaseModel):
    """Request: trigger email send for a meeting."""
    meeting_id: str
    subject_override: Optional[str] = None


class EmailLogResponse(BaseModel):
    """Response: email send log entry."""
    id: str
    meeting_id: str
    attendee_id: str
    status: str
    subject: Optional[str]
    sent_at: Optional[datetime]
    error_message: Optional[str]

    model_config = {"from_attributes": True}


# --- Bot Schemas ---

class BotJoinRequest(BaseModel):
    """Request: command bot to join a meeting."""
    meeting_id: str


class BotStatusResponse(BaseModel):
    """Response: bot status for a meeting."""
    meeting_id: str
    status: MeetingStatus
    platform: PlatformType
    connected_since: Optional[datetime] = None
    message: Optional[str] = None


# --- Generic ---

class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str
    version: str
